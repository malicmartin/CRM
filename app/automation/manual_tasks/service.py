from datetime import date, datetime
from ..communication import record_communication
from ..eligibility import is_eligible_for_manual_task
from ..outreach_state import advance_after_success
from . import repository as repo
from .constants import (
    COMMUNICATION_SOURCE,
    DELETABLE_STATUSES,
    DUE_AT_FORMAT,
    SOURCE_SEQUENCE,
    STATUS_PENDING,
    TASK_TYPE_TO_COMMUNICATION_TYPE,
)
from .validation import (
    normalize_complete,
    normalize_create,
    normalize_list_filters,
    normalize_update,
    parse_int,
)

# +---------------------------------------------------------+
# | CREATING THESE CUSTOM EXCEPTIONS ALLOWS US TO           |
# | DISTINGUISH BETWEEN DIFFERENT TYPES OF PROBLEMS         |
# +---------------------------------------------------------+

# Define a custom exception used when a requested task
# or another required database record cannot be found.
# Inheriting from ValueError allows this exception to
# also be treated as a type of value-related error.
class RecordNotFound(ValueError):
    pass

# Define a custom exception used when an operation cannot
# be performed because the task is in an incompatible state.
# For example, attempting to cancel a task that has already
# been completed.
# This also inherits from ValueError, but represents a
# different type of application error.
class TaskStateError(ValueError):
    pass

# Define a helper function that retrieves a task and
# ensures that it exists in the database.
# cursor is the database cursor used to execute queries.
# task_id identifies the requested manual task.
def _require_task(cursor, task_id):
    task_id = parse_int(task_id, "task_id")
    task = repo.get_task(cursor, task_id)
    if task is None:
        raise RecordNotFound(f"Task {task_id} not found.")
    return task

# Define a helper function that checks whether a task
# currently has pending status.
# task contains the retrieved task information.
# action describes the operation the application is
# attempting to perform, such as editing or cancelling.
def _require_pending(task, action):

    # Check whether the task's current status is different
    # from STATUS_PENDING.
    # Only tasks with pending status are allowed to proceed
    # with operations that require this condition.
    if task["status"] != STATUS_PENDING:
        # Raise a TaskStateError if the task is not pending.
        # Include the task ID, its current status, and the
        # attempted action in the error message.
        raise TaskStateError(
            f"Task {task['id']} is {task['status']}; "
            f"only pending tasks can be {action}."
        )

# Define a helper function that prevents certain operations
# from being performed on tasks originating from a campaign
# sequence.
# task contains the retrieved task information.
# action describes the operation being attempted.
def _forbid_sequence(task, action):

    # Check whether the task's source matches SOURCE_SEQUENCE.
    # This identifies tasks that were generated automatically
    # as part of a campaign sequence.
    if task["source"] == SOURCE_SEQUENCE:

        # Raise a TaskStateError if the task belongs to
        # a campaign sequence.
        # Campaign-generated tasks cannot be modified through
        # certain manual operations.
        # The error message also explains which alternatives
        # are available.
        raise TaskStateError(
            f"Task {task['id']} belongs to a campaign sequence and cannot be "
            f"{action}. Reschedule or complete it instead."
        )

# Define a helper function that retrieves a task and
# converts the returned database row into a standard
# Python dictionary.
# cursor is the database cursor.
# task_id identifies the requested task.
def _task_dict(cursor, task_id):
    # Retrieve the task using the repository function.
    # Convert the returned database row into a dictionary.
    # This provides a consistent dictionary representation
    # that can easily be returned by the service functions
    # and subsequently converted into a JSON API response.
    return dict(repo.get_task(cursor, task_id))

# Define a helper function responsible for advancing
# an outreach record to the next campaign sequence step.
# cursor provides access to the database.
# task contains the completed task information.
def _advance_sequence(cursor, task):

    # Retrieve the outreach record associated with the task.
    # The task's outreach_id identifies which outreach
    # record needs to be checked.
    outreach = repo.get_outreach_for_task(cursor, task["outreach_id"])

    # Check whether the outreach record exists.
    # Also check whether its current sequence step matches
    # the sequence step associated with the completed task.
    # If either condition is false, there is no need to
    # advance the campaign sequence.
    if (
        outreach is None
        or outreach["current_sequence_step_id"] != task["sequence_step_id"]
    ):
        # Exit the function without making any changes.
        return

    # Retrieve the campaign sequence step associated
    # with the completed task.
    step = repo.get_step(cursor, task["sequence_step_id"])
    # Check whether the corresponding sequence step exists.
    # If it cannot be found, stop the advancement process.
    if step is None:
        # Exit the function without advancing the sequence.
        return

    # Call the outreach state management function to
    # advance the outreach record after successful completion.
    # Pass the database cursor, outreach record, and
    # completed sequence step.
    advance_after_success(cursor, outreach, step)

# Define a function for retrieving a specific manual task.
# cursor provides access to the database.
# task_id identifies the task to retrieve.
def get_task(cursor, task_id):
    # Retrieve the task using _require_task().
    # This also validates the task ID and ensures that
    # the requested task exists.
    # Convert the returned database row into a regular
    # Python dictionary before returning it.
    return dict(_require_task(cursor, task_id))


# Define a function for retrieving a list of manual tasks.
# cursor provides access to the database.
# raw_filters contains the filters supplied by the caller.
# now optionally allows the caller to provide a specific
# date and time for evaluating task deadlines.
def list_tasks(cursor, raw_filters=None, now=None):

    # Validate and normalise the supplied filters.
    # If no filters were supplied, use an empty dictionary.
    # normalize_list_filters() is responsible for checking
    # the filter values and preparing them for the repository.
    filters = normalize_list_filters(raw_filters or {})

    # Check whether a specific reference time was supplied.
    # If not, generate the current date and time.
    # Format it according to the DUE_AT_FORMAT constant.
    # This timestamp can be used when determining which
    # tasks are due or overdue.
    if now is None:
        now = datetime.now().strftime(DUE_AT_FORMAT)

    # Retrieve the matching tasks from the database.
    # Pass the validated filters and reference timestamp
    # to the repository function.
    rows = repo.list_tasks(cursor, filters, now)

    # Return the retrieved tasks together with pagination
    # information and the total number of returned records.
    return {
        # Convert every database row into a regular dictionary.
        "tasks": [dict(row) for row in rows],

         # Count how many task records were returned.
        "count": len(rows),

        # Include the maximum number of records requested.
        "limit": filters["limit"],

        # Include the number of records skipped.
        "offset": filters["offset"],
    }

# Define a function for creating a new manual task.
# cursor provides access to the database.
# raw contains the data submitted by the caller.
def create_task(cursor, raw):

    # Validate and normalise the supplied task data.
    # normalize_create() checks the incoming values and
    # prepares them for the task creation process.
    data = normalize_create(raw)

    # Retrieve the outreach record associated with the task.
    # The outreach_id comes from the validated input data.
    # This record provides the information needed to
    # determine which lead the task belongs to.
    outreach = repo.get_outreach_for_task(cursor, data["outreach_id"])

    # Check whether the requested outreach record exists.
    if outreach is None:
        # Raise a RecordNotFound exception if the outreach
        # record cannot be found.
        raise RecordNotFound(
            f"Outreach record {data['outreach_id']} not found."
        )

    # Check whether the lead associated with this outreach
    # record is eligible for a manual task.
    # The eligibility function applies the application's
    # business rules to the outreach record.
    if not is_eligible_for_manual_task(outreach):
        # Reject the creation request if the lead is not eligible.
        # Include its current outreach status in the error message.
        raise ValueError(
            f"Cannot create a task: lead status is "
            f"'{outreach['status']}'."
        )

    # Insert the new manual task into the database.
    # Pass the relevant information from the validated data
    # and the associated outreach record.
    # The repository handles the actual SQL INSERT operation.
    # Store the newly created task's database ID.
    task_id = repo.insert_task(
        cursor,
        outreach_id=outreach["id"],
        lead_id=outreach["lead_id"],
        task_type=data["task_type"],
        due_at=data["due_at"],
        subject=data["subject"],
        message=data["message"],
    )

    # Retrieve the newly created task using its database ID.
    # Return it as a dictionary so the API can include the
    # complete task information in its JSON response.
    return _task_dict(cursor, task_id)


# Define a function for updating an existing manual task.
# cursor provides access to the database.
# task_id identifies the task that needs to be updated.
# raw contains the fields and values supplied by the caller.
def update_task(cursor, task_id, raw):

    # Retrieve the requested task and ensure that it exists.
    task = _require_task(cursor, task_id)

    # Check whether the task is currently pending.
    # Only pending tasks are allowed to be edited.
    _require_pending(task, "edited")

    # Validate and normalise the fields supplied for updating.
    # This ensures that only permitted fields and valid values
    # are passed to the repository.
    fields = normalize_update(raw)

    # Check whether the task belongs to a campaign sequence
    # and whether the caller is attempting to change its type.
    # Campaign-generated tasks cannot have their task type
    # manually changed.
    if task["source"] == SOURCE_SEQUENCE and "task_type" in fields:
        # Raise a TaskStateError if the requested update
        # attempts to change the type of a campaign task.
        raise TaskStateError(
            f"Task {task['id']} belongs to a campaign sequence; "
            "its type cannot be changed."
        )

    # Update the permitted task fields in the database.
    # The repository handles the actual SQL UPDATE operation.
    repo.update_task_fields(cursor, task["id"], fields)

    # Retrieve the updated task and return it as a dictionary.
    return _task_dict(cursor, task["id"])


# Define a function for cancelling an existing manual task.
# cursor provides access to the database.
# task_id identifies the task that should be cancelled.
def cancel_task(cursor, task_id):

    # Retrieve the requested task and ensure that it exists.
    task = _require_task(cursor, task_id)

    # Check whether the task is currently pending.
    # Only pending tasks can be cancelled.
    _require_pending(task, "cancelled")

    # Check whether the task belongs to a campaign sequence.
    # Campaign-generated tasks cannot be cancelled manually.
    _forbid_sequence(task, "cancelled")

    # Update the task's status to cancelled.
    # The repository handles the corresponding database update.
    repo.mark_cancelled(cursor, task["id"])

    # Retrieve the updated task and return it as a dictionary.
    return _task_dict(cursor, task["id"])


# Define a function for deleting an existing manual task.
# cursor provides access to the database.
# task_id identifies the task that should be deleted.
def delete_task(cursor, task_id):

    # Retrieve the requested task and ensure that it exists.
    task = _require_task(cursor, task_id)

    # Prevent deletion if the task belongs to a campaign sequence.
    # Campaign-generated tasks must be managed through their
    # designated campaign workflow.
    _forbid_sequence(task, "deleted")

    # Check whether the task's current status is included
    # in the list of statuses that allow deletion.
    # DELETABLE_STATUSES is imported from the constants module.
    if task["status"] not in DELETABLE_STATUSES:
        # Raise a TaskStateError if the task's current status
        # does not permit deletion.
        # The message also explains that completed tasks
        # are retained as historical records.
        raise TaskStateError(
            f"Task {task['id']} is {task['status']} and cannot be "
            "deleted. Completed tasks are kept as a record."
        )
    # Delete the task from the database.
    # The repository handles the actual SQL DELETE operation.
    repo.delete_task(cursor, task["id"])

    # Return a dictionary confirming which task was deleted.
    return {"deleted": task["id"]}


# Define a function for completing an existing manual task.
# cursor provides access to the database.
# task_id identifies the task being completed.
# raw contains optional completion information supplied
# by the caller.
# today optionally allows a specific date to be supplied
# when updating contact dates.
def complete_task(cursor, task_id, raw=None, today=None):

    # Retrieve the requested task and ensure that it exists.
    task = _require_task(cursor, task_id)

    # Check whether the task is currently pending.
    # Only pending tasks can be marked as completed.
    _require_pending(task, "completed")

    # Validate and normalise the completion options.
    # If no completion data was supplied, use an empty dictionary.
    # The normalisation function prepares the options that
    # determine what additional actions should happen
    # when the task is completed.
    options = normalize_complete(raw or {})

    # Initialise the communication ID as None.
    # This variable will hold the ID of the communication
    # record if a communication is created.
    # If no communication is logged, it remains None.
    communication_id = None

    # Check whether the completion options specify that
    # a communication record should be created.
    if options["log_communication"]:

        # Create a communication record associated with
        # the lead connected to the completed task.
        # Pass the database cursor and the relevant
        # communication information to the function.
        communication_id = record_communication(
            cursor=cursor,

            # No outbox record is associated with this
            # manually completed communication.
            outbox_id=None,

            # Identify the lead associated with the task.
            lead_id=task["lead_id"],

            # Convert the task type into the corresponding
            # communication type using the mapping defined
            # in the constants module.
            communication_type=TASK_TYPE_TO_COMMUNICATION_TYPE[
                task["task_type"]
            ],

            # Specify the direction of the communication,
            # such as inbound or outbound, according to
            # the validated completion options.
            direction=options["direction"],

            # Use the subject supplied during completion.
            # If no new subject was supplied, fall back
            # to the original task subject.
            subject=options["subject"] or task["subject"],

            # Include the communication content supplied
            # through the completion options.
            content=options["content"],

            # Identify the source of the communication
            # using the predefined constant.
            source=COMMUNICATION_SOURCE,
        )

    # Check whether the completion options specify that
    # the lead's contact dates should be updated.
    if options["update_contact_dates"]:
        # Check whether a specific date was supplied.
        # If not, use today's date.
        if today is None:
            today = date.today().isoformat()

        # Update the contact dates associated with the outreach.
        # This allows the CRM to record that contact was made
        # with the lead on the specified date.
        repo.touch_contact_dates(cursor, task["outreach_id"], today)

    # Mark the task as completed in the database.
    # Pass the communication ID as well, allowing the task
    # to be associated with the communication record created
    # earlier, if one was generated.
    repo.mark_completed(cursor, task["id"], communication_id)

    # Check whether the completed task originated from
    # a campaign sequence.
    if task["source"] == SOURCE_SEQUENCE:
         # If it belongs to a campaign sequence, attempt
        # to advance the outreach record to the next step.
        # The helper checks whether the completed task
        # corresponds to the currently active sequence step.
        _advance_sequence(cursor, task)

    # Retrieve the completed task and return it as a dictionary.
    return _task_dict(cursor, task["id"])

# Define a function for cancelling all pending tasks
# associated with a specific outreach record.
# cursor provides access to the database.
# outreach_id identifies the outreach record whose
# pending tasks should be cancelled.
def cancel_pending_tasks_for_outreach(cursor, outreach_id):
    # Delegate the cancellation operation to the repository.
    # The repository is responsible for finding and cancelling
    # all pending tasks associated with the supplied outreach ID.
    # Return the result provided by the repository.
    return repo.cancel_pending_for_outreach(cursor, outreach_id)
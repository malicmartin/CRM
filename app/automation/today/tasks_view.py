"""
Build the manual task section of the Today dashboard.

This module retrieves and processes manual tasks that are due
on or before the selected dashboard date.

Its responsibilities are:
    1. Retrieve pending manual tasks.
    2. Retrieve related outreach and lead information.
    3. Filter out tasks that are not eligible for display.
    4. Convert tasks into dashboard response items.
    5. Sort tasks by due date and time.
    6. Separate contact tasks from investigation tasks.
    7. Paginate both task lists independently.
    8. Calculate task counts and summary statistics.

The final result is returned as a dictionary that Flask can
convert into a JSON response.
"""

# Import eligibility rules for automated outreach and manual tasks.
from ..eligibility import is_eligible_for_contact, is_eligible_for_manual_task

# Import the manual task service.
#
# This service is responsible for retrieving manual task records
# from the database.
from ..manual_tasks import service as manual_tasks

# Import manual task constants.
#
# MAX_LIST_LIMIT:
#     Maximum number of tasks retrieved for this dashboard query.
#
# SOURCE_SEQUENCE:
#     Identifies tasks originating from campaign sequence actions.
from ..manual_tasks.constants import MAX_LIST_LIMIT, SOURCE_SEQUENCE

# Retrieve additional information about leads and outreach records.
from .context import fetch_lead_context

# Import pagination functionality and the default page size.
from .pagination import TODAY_PAGE_SIZE, paginate

# Convert manual task records into dashboard response items.
from .serializers import to_manual_task_item

# The task type used to identify investigation tasks.
#
# Tasks with this type are displayed in their own list.
# All other task types are treated as contact tasks.
INVESTIGATION_TASK_TYPE = "investigation"


def _sort_key(item):
    """
    Generate the sorting key for a dashboard task.

    Tasks are sorted using three values:

        1. Due date.
        2. Due time.
        3. Task ID.

    The tuple returned by this function is used by Python's sorted()
    function to determine the ordering.

    Earlier dates come first.
    On the same date, earlier times come first.
    If date and time are equal, the task ID determines the order.
    """

    return (item["due_date"], item.get("due_time") or "", item.get("task_id") or 0)



def _is_investigation(task_or_item):
    """
    Determine whether a task belongs to the investigation category.

    Parameters:
        task_or_item:
            A manual task record or serialized task item.

    Returns:
        True if task_type is "investigation".
        False otherwise.

    This helper allows investigation tasks to be separated
    from all other task types.
    """

    return task_or_item["task_type"] == INVESTIGATION_TASK_TYPE


def _is_visible(task, context_row):
    """
    Determine whether a manual task is allowed to appear.

    Parameters:
        task:
            The manual task record.

        context_row:
            Associated outreach information retrieved from the database.

    Returns:
        True if the task is eligible for display.
        False if the associated outreach status blocks visibility.

    Different eligibility rules are applied depending on the
    origin of the task.
    """

    # If no matching outreach context exists, create a minimal
    # dictionary with a None status.
    #
    # This allows the eligibility functions to evaluate the task
    # without failing because context_row is None.
    row = context_row or {"status": None}


    # Tasks originating from campaign sequence actions use the
    # automated contact eligibility rules.
    #
    # SOURCE_SEQUENCE identifies this type of task.
    if task["source"] == SOURCE_SEQUENCE:
        return is_eligible_for_contact(row)

    # All other task sources use the manual task eligibility rules.
    #
    # These rules are intentionally different from automated
    # contact eligibility rules.
    return is_eligible_for_manual_task(row)



def build_today_tasks(cursor, due_records, today,
                      contact_page=1, investigation_page=1,
                      page_size=TODAY_PAGE_SIZE):
    """
    Build the complete manual task section of the Today dashboard.

    Parameters:
        cursor:
            Active database cursor.

        due_records:
            Outreach records retrieved by get_due_outreach().
            This argument is currently not used in this function.

        today:
            Dashboard date in YYYY-MM-DD format.

        contact_page:
            Requested page for contact tasks.

        investigation_page:
            Requested page for investigation tasks.

        page_size:
            Maximum number of items per page.

    Returns:
        A dictionary containing:
            - contact_tasks
            - investigation_tasks
            - counts

    Contact tasks and investigation tasks are sorted and paginated
    independently.
    """

    # ----------------------------------------------
    # STEP 1: Retrieve pending manual tasks.
    # ----------------------------------------------
    # Request pending tasks that are due on or before the dashboard date.
    #
    # The task service receives three filters:
    #
    # status:
    #     Only pending tasks should be returned.
    #
    # due_on_or_before:
    #     Only tasks due on or before the selected date should be returned.
    #
    # limit:
    #     Do not retrieve more than MAX_LIST_LIMIT tasks.
    #
    # The manual task service returns a dictionary containing
    # a "tasks" collection, which we extract here.
    due_tasks = manual_tasks.list_tasks(
        cursor,
        {
            "status": "pending",
            "due_on_or_before": today,
            "limit": MAX_LIST_LIMIT,
        },
    )["tasks"]


    # ---------------------------------------------------------
    # STEP 2: Retrieve associated lead and outreach context.
    # ---------------------------------------------------------

    # Collect the outreach IDs associated with the retrieved tasks.
    #
    # A set removes duplicate IDs.
    #
    # sorted() makes the resulting list deterministic.
    #
    # Example:
    #   Task 1 -> outreach_id 101
    #   Task 2 -> outreach_id 101
    #   Task 3 -> outreach_id 102
    #
    # Result:
    #   [101, 102]
    #
    # fetch_lead_context() uses these IDs to retrieve lead details
    # and additional outreach information.
    context = fetch_lead_context(
        cursor,
        sorted({task["outreach_id"] for task in due_tasks}),
    )


    # ---------------------------------------------------------------
    # STEP 3: Filter tasks according to eligibility rules.
    # ---------------------------------------------------------------

    # Keep only tasks that are allowed to appear in the dashboard.
    #
    # For each task:
    #   1. Look up its associated outreach context.
    #   2. Pass the task and context to _is_visible().
    #   3. Keep the task only if the eligibility check returns True.
    #
    # Tasks that fail the eligibility check are suppressed.
    visible = [
        task
        for task in due_tasks
        if _is_visible(task, context.get(task["outreach_id"]))
    ]


    # ---------------------------------------------------------------
    # STEP 4: Serialize and sort the visible tasks.
    # ---------------------------------------------------------------

    # Convert each visible database task into the structure expected
    # by the Today dashboard API.
    #
    # context.get() retrieves the associated lead/outreach information.
    #
    # The result is a generator expression, which sorted() consumes
    # to produce a new list.
    #
    # _sort_key determines the order of the resulting items.
    items = sorted(
        (
            to_manual_task_item(task, context.get(task["outreach_id"]), today)
            for task in visible
        ),
        key=_sort_key,
    )


    # ---------------------------------------------------------------
    # STEP 5: Separate investigation tasks and contact tasks.
    # ---------------------------------------------------------------

    # Select only items whose task_type is "investigation".
    investigation_items = [i for i in items if _is_investigation(i)]

    # All remaining task types are grouped into contact tasks.
    contact_items = [i for i in items if not _is_investigation(i)]


    # ---------------------------------------------------------------
    # STEP 6: Paginate the two task lists independently.
    # ---------------------------------------------------------------

    # Paginate contact tasks using the requested contact page.
    contact_tasks = paginate(contact_items, contact_page, page_size)


    # Paginate investigation tasks using their own requested page.
    #
    # The two lists have separate page numbers and total page counts.
    investigation_tasks = paginate(investigation_items, investigation_page, page_size)


    # ---------------------------------------------------------------
    # STEP 7: Calculate task counts before and after filtering.
    # ---------------------------------------------------------------

    # Count investigation tasks in the original retrieved collection.
    #
    # This count is calculated before eligibility filtering.
    due_investigation = sum(1 for t in due_tasks if _is_investigation(t))

    # Everything that is not an investigation task is classified
    # as a contact task.
    #
    # This is also calculated before eligibility filtering.
    due_contact = len(due_tasks) - due_investigation

    # Count visible tasks originating from campaign sequences.
    #
    # These are identified by their source field rather than
    # by their task_type.
    sequence_count = sum(1 for t in visible if t["source"] == SOURCE_SEQUENCE)


    # ---------------------------------------------------------------
    # STEP 8: Build the final dashboard response.
    # ---------------------------------------------------------------
    return {
        # Paginated contact task collection.
        "contact_tasks": contact_tasks,

        # Paginated investigation task collection.
        "investigation_tasks": investigation_tasks,

        # Summary information for the dashboard.
        "counts": {

            # Total number of visible tasks across both categories.
            "total": len(items),

            # Total number of visible tasks whose due date is
            # earlier than the selected dashboard date.
            "overdue": sum(1 for i in items if i["is_overdue"]),

            # Number of overdue contact tasks.
            "contact_overdue": sum(1 for i in contact_items if i["is_overdue"]),

            # Number of overdue investigation tasks.
            "investigation_overdue": sum(
                1 for i in investigation_items if i["is_overdue"]
            ),

            # Number of tasks removed by eligibility filtering.
            #
            # This includes both contact and investigation tasks.
            "suppressed": len(due_tasks) - len(visible),

            # Number of suppressed contact tasks.
            #
            # Original contact count minus visible contact count.
            "suppressed_contact": due_contact - len(contact_items),

            # Number of suppressed investigation tasks.
            #
            # Original investigation count minus visible
            # investigation count.
            "suppressed_investigation": due_investigation - len(investigation_items),

            # Number of visible tasks originating from campaign sequences.
            "outreach": sequence_count,

            # Number of visible manual tasks that do not originate
            # from campaign sequences.
            "manual_tasks": len(visible) - sequence_count,

            # Indicates that the retrieval limit was reached.
            #
            # This is a warning that the returned collection may be
            # incomplete because the query reached MAX_LIST_LIMIT.
            #
            # It does not necessarily prove that additional tasks exist.
            "truncated": len(due_tasks) >= MAX_LIST_LIMIT,
        },
    }
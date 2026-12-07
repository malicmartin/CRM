from flask import Blueprint, current_app, jsonify, request
from ..automation.execution.db_sessions import transaction
from ..automation.manual_tasks import service

# Create a Flask Blueprint to group all manual task API routes.
# "manual_tasks" is the internal name used to identify
# this Blueprint within the Flask application.
# __name__ helps Flask determine the location of this module
# so it can locate associated resources if necessary.
# url_prefix defines the common URL prefix for all routes
# registered under this Blueprint.
# This means every route in this file will start with
# /api/manual-tasks.
manual_tasks_bp = Blueprint(
    "manual_tasks",
    __name__,
    url_prefix="/api/manual-tasks",
)

# Define a helper function for generating consistent JSON
# error responses throughout the manual tasks API.
# message contains the error description that will be
# returned to the client.
# status contains the HTTP status code associated
# with the error.
def _json_error(message, status):
    # Convert the error information into a JSON response.
    # success is set to False to indicate that the request
    # was not completed successfully.
    # message provides an explanation of what went wrong.
    # Return the JSON response together with the supplied
    # HTTP status code.
    return jsonify({"success": False, "message": message}), status

# Define a helper function for reading and validating
# the JSON body supplied with an incoming HTTP request.
# optional determines whether an empty or missing JSON body
# should be accepted.
# By default, a JSON body is required.
def _read_body(optional=False):
    # Attempt to retrieve the request body as JSON.
    # silent=True prevents Flask from automatically raising
    # an error if the request body is missing or contains
    # invalid JSON.
    # In those cases, get_json() returns None.
    data = request.get_json(silent=True)
    # If no valid JSON data was received and the body is
    # optional, return an empty dictionary instead.
    # This allows endpoints that do not require additional
    # information to continue processing the request.
    if data is None and optional:
        return {}
    # Verify that the received JSON data is a dictionary.
    # This ensures that the request body is a JSON object
    # rather than a list, string, number, boolean, or null.
    # If the received data is not a dictionary, raise a
    # ValueError that will be handled by the _handle function.
    if not isinstance(data, dict):
        raise ValueError("Request body must be a JSON object.")
    # Return the validated JSON data to the calling function.
    return data

# Define a central helper function responsible for executing
# manual task operations and handling their responses.
# work represents the operation that needs to be performed.
# It receives a database cursor and returns the result
# of the requested operation.
# commit determines whether the database transaction
# should be committed after the operation is completed.
# success_status defines the HTTP status code returned
# when the operation succeeds.
# The default success status is 200 (OK).
def _handle(work, commit=False, success_status=200):
    # Start a try block to handle potential errors that
    # may occur while executing the database operation.
    try:
        # Use the transaction() context manager to establish
        # a database connection and create a database cursor.
        # The context manager handles the database connection
        # lifecycle, including rollback when an exception
        # occurs and closing the connection when finished.
        #
        # conn represents the database connection and is used
        # to manage the database transaction.
        # cursor represents the database cursor and is used
        # to execute database operations.
        #
        # The "as (conn, cursor)" syntax unpacks the two
        # objects returned by the transaction() context manager
        # into their respective variables.
        with transaction() as (conn, cursor):

            # Execute the operation supplied to _handle().
            # work is a function that receives the database
            # cursor and performs the requested manual task
            # operation through the service layer.
            #
            # The result returned by that operation is stored
            # in result (variable) so it can later be included 
            # in the successful JSON response.
            result = work(cursor)
            # Check whether the calling route requested that
            # the database transaction should be committed.
            # commit is a Boolean argument supplied when
            # calling _handle().
            if commit:

                # Save the database changes made during the
                # current transaction.
                # This makes the changes permanent in the
                # database, assuming the commit succeeds.
                conn.commit()

    # Catch the RecordNotFound exception raised by the
    # service layer when the requested manual task cannot
    # be found in the database.
    except service.RecordNotFound as exc:
        # Convert the exception into a JSON error response.
        # str(exc) retrieves the error message contained
        # in the exception.
        # HTTP status code 404 indicates that the requested
        # resource could not be found.
        return _json_error(str(exc), 404)

    # Catch the TaskStateError exception raised by the
    # service layer when an operation cannot be performed
    # because the manual task is in an incompatible state.
    except service.TaskStateError as exc:
        # Return the exception message as a JSON error
        # response with HTTP status code 409.
        # HTTP 409 Conflict indicates that the request
        # conflicts with the current state of the resource.
        return _json_error(str(exc), 409)

    # Catch ValueError exceptions raised when the supplied
    # request data or another value used during processing
    # is invalid.
    except ValueError as exc:
        # Return the validation error message as a JSON
        # response with HTTP status code 400.
        # HTTP 400 Bad Request indicates that the request
        # contains invalid or unacceptable input.
        return _json_error(str(exc), 400)

    # Catch any other unexpected exceptions that were not
    # handled by the more specific exception handlers above.
    except Exception:
        # Write the exception details and traceback to the
        # application's configured server log.
        # exception() automatically includes information
        # about the exception that is currently being handled.
        # The message identifies the operation that failed.
        current_app.logger.exception("Manual task request failed")
        # Return a generic JSON error response with HTTP
        # status code 500.
        # The actual exception details are kept in the server
        # log rather than being exposed to the API client.
        return _json_error(
            "Manual task request failed. Check the server log.",
            500,
        )

    # If no exception occurred, create a successful JSON
    # response containing the result returned by the
    # requested service operation.
    #
    # success is set to True to indicate that the operation
    # completed successfully.
    # result contains the data returned by the service layer.
    # success_status determines the HTTP status code returned
    # to the client. By default, this is 200 (OK), but routes
    # can supply a different status code when necessary.
    return jsonify({"success": True, "result": result}), success_status


# Register a route on the manual_tasks_bp Blueprint.
# The empty URL string means that this endpoint uses
# the Blueprint's base URL: /api/manual-tasks.
# The GET method allows clients to retrieve a collection
# of manual tasks.
#
# For example:
# GET /api/manual-tasks?status=pending&limit=10&offset=0
@manual_tasks_bp.route("", methods=["GET"])

def list_tasks():
    # Retrieve the query parameters supplied in the URL.
    # Query parameters are additional pieces of information
    # that clients can include after the question mark
    # in a URL.
    #
    # For example:
    # /api/manual-tasks?status=pending&limit=10&offset=0
    #
    # request.args provides access to the query parameters
    # included in the incoming HTTP request.
    # to_dict() converts these parameters into a regular
    # Python dictionary so they can be passed to the service
    # layer for validation and processing.
    #
    # At this stage, these are raw filter values.
    # They have not yet been validated or normalized.
    filters = request.args.to_dict()

    # Pass a lambda function to _handle().
    # The lambda receives the database cursor created by
    # the transaction() context manager inside _handle().
    #
    # Pass the cursor and the raw filters to
    # service.list_tasks().
    #
    # The service layer is responsible for:
    # 1. Validating and normalizing the supplied filters.
    # 2. Generating a reference timestamp if one was not
    #    supplied.
    # 3. Calling the repository layer to retrieve the
    #    matching manual tasks.
    # 4. Formatting the retrieved records and returning
    #    pagination information.
    #
    # _handle() manages the database transaction, handles
    # any exceptions raised during the operation, and
    # converts the result into a JSON HTTP response.
    #
    # No commit is requested because this endpoint retrieves
    # information rather than intentionally modifying
    # database records.
    return _handle(lambda cursor: service.list_tasks(cursor, filters))


# Register an endpoint for creating a new manual task.
# An HTTP POST request to the Blueprint's base URL
# (/api/manual-tasks) will be handled by this function.
@manual_tasks_bp.route("", methods=["POST"])

def create_task():

    # Define the work that needs to be performed using
    # the database cursor provided by the transaction handler.
    def work(cursor):

        # Pass the database cursor and the request body
        # to the service-layer function responsible for
        # creating the new manual task.
        #
        # _read_body() retrieves the JSON data submitted
        # by the caller and provides it to the service.
        #
        # The service function then:
        # - Validates and normalises the submitted task data.
        # - Retrieves the associated outreach record.
        # - Checks whether the outreach record exists.
        # - Checks whether the lead is eligible for a manual task.
        # - Inserts the new task into the database.
        # - Retrieves the newly created task for the response.
        return service.create_task(cursor, _read_body())

    # Execute the work function through the shared request handler.
    #
    # commit=True tells the handler to commit the database
    # transaction if the operation completes successfully.
    # This is necessary because creating a task modifies the database.
    #
    # success_status=201 sets the HTTP response status to
    # 201 Created when the task is successfully created.
    #
    # _handle() also manages the database transaction and
    # handles any exceptions raised during the operation.
    return _handle(work, commit=True, success_status=201)


# Register an endpoint for retrieving a specific manual task.
# The <int:task_id> part of the URL is a variable that Flask
# captures from the URL and converts into an integer.
#
# For example, a GET request to /api/manual-tasks/12
# will call this function with task_id=12.
@manual_tasks_bp.route("/<int:task_id>", methods=["GET"])
def get_task(task_id):
    # Pass the database cursor and the requested task ID
    # to the service-layer function responsible for retrieving
    # the specified manual task.
    #
    # The service function uses _require_task() to retrieve
    # the task and ensure that it exists.
    # It then converts the database row into a regular
    # Python dictionary before returning it.
    #
    # _handle() supplies the database cursor, manages the
    # database transaction, and handles any exceptions.
    #
    # No commit is requested because this endpoint only
    # retrieves data and does not modify the database.
    return _handle(lambda cursor: service.get_task(cursor, task_id))



# Register an endpoint for updating an existing manual task.
# The <int:task_id> part of the URL identifies the task
# that the caller wants to update.
#
# For example, a PATCH request to /api/manual-tasks/12
# will call this function with task_id=12.
@manual_tasks_bp.route("/<int:task_id>", methods=["PATCH"])
def update_task(task_id):

    # Define the database operation that needs to be performed.
    # _handle() will provide the database cursor to this function.
    def work(cursor):
        # Pass the database cursor, task ID, and submitted JSON data
        # to the service-layer function responsible for updating the task.
        #
        # _read_body() retrieves the data submitted by the caller.
        #
        # The service function then:
        # - Retrieves the existing task and checks that it exists.
        # - Checks that the task is still pending and can be edited.
        # - Validates and normalises the submitted update fields.
        # - Prevents campaign-generated tasks from having their
        #   task type changed.
        # - Updates the permitted fields in the database.
        # - Retrieves the updated task for the response.
        return service.update_task(cursor, task_id, _read_body())

    # Execute the update operation through the shared request handler.
    #
    # commit=True tells the handler to commit the database
    # transaction if the update completes successfully.
    # This is necessary because the operation modifies
    # an existing database record.
    #
    # _handle() also manages the database transaction and
    # handles any exceptions raised during the operation.
    return _handle(work, commit=True)


# Register an endpoint for deleting an existing manual task.
# The <int:task_id> part of the URL identifies the task
# that the caller wants to delete.
#
# For example, a DELETE request to /api/manual-tasks/12
# will call this function with task_id=12.
@manual_tasks_bp.route("/<int:task_id>", methods=["DELETE"])
def delete_task(task_id):

    # Pass the database cursor and requested task ID
    # to the service-layer function responsible for deleting the task.
    #
    # The service function then:
    # - Retrieves the task and checks that it exists.
    # - Prevents deletion if the task belongs to a campaign sequence.
    # - Checks whether the task's current status allows deletion.
    # - Deletes the task from the database.
    # - Returns a dictionary confirming which task was deleted.
    #
    # _handle() supplies the database cursor, manages the
    # database transaction, and handles any exceptions.
    #
    # commit=True tells the handler to commit the transaction
    # if the deletion completes successfully.
    return _handle(
        lambda cursor: service.delete_task(cursor, task_id),
        commit=True,
    )


# Register an endpoint for cancelling an existing manual task.
# The <int:task_id> part of the URL identifies the task
# that the caller wants to cancel.
#
# For example, a POST request to
# /api/manual-tasks/12/cancel
# will call this function with task_id=12.
@manual_tasks_bp.route("/<int:task_id>/cancel", methods=["POST"])
def cancel_task(task_id):

    # Pass the database cursor and requested task ID
    # to the service-layer function responsible for cancelling the task.
    #
    # The service function then:
    # - Retrieves the task and checks that it exists.
    # - Checks that the task is currently pending.
    # - Prevents manual cancellation of campaign-generated tasks.
    # - Updates the task's status to "cancelled".
    # - Retrieves the updated task for the response.
    #
    # _handle() supplies the database cursor, manages the
    # database transaction, and handles any exceptions.
    #
    # commit=True tells the handler to commit the transaction
    # if the cancellation completes successfully.
    return _handle(
        lambda cursor: service.cancel_task(cursor, task_id),
        commit=True,
    )


# Register an endpoint for completing an existing manual task.
# The <int:task_id> part of the URL identifies the task
# that the caller wants to mark as completed.
#
# For example, a POST request to
# /api/manual-tasks/12/complete
# will call this function with task_id=12.
@manual_tasks_bp.route("/<int:task_id>/complete", methods=["POST"])
def complete_task(task_id):

    # Define the database operation that needs to be performed.
    # _handle() will provide the database cursor to this function.
    def work(cursor):

        # Pass the database cursor, requested task ID, and
        # optional completion data to the service-layer function.
        #
        # _read_body(optional=True) retrieves the JSON data
        # submitted by the caller, but does not require a
        # request body to be provided.
        #
        # The service function then:
        # - Retrieves the task and checks that it exists.
        # - Checks that the task is currently pending.
        # - Validates and normalises the completion options.
        # - Optionally creates a communication record.
        # - Optionally updates the lead's contact dates.
        # - Marks the task as completed.
        # - Advances the campaign sequence if applicable.
        # - Retrieves the completed task for the response.
        return service.complete_task(
            cursor,
            task_id,
            _read_body(optional=True),
        )

    # Execute the completion operation through the shared request handler.
    #
    # commit=True tells the handler to commit the database
    # transaction if the completion operation succeeds.
    #
    # This is necessary because completing a task can modify
    # several database records, including the task itself,
    # a communication record, contact dates, and campaign
    # sequence information.
    #
    # _handle() also manages the database transaction and
    # handles any exceptions raised during the operation.
    return _handle(work, commit=True)
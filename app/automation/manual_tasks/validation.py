from datetime import date, datetime
from .constants import (
    COMMUNICATION_DIRECTIONS,
    CONTENT_MAX_LENGTH,
    DEFAULT_COMMUNICATION_DIRECTION,
    DEFAULT_LIST_LIMIT,
    DUE_AT_FORMAT,
    EDITABLE_FIELDS,
    MAX_LIST_LIMIT,
    MESSAGE_MAX_LENGTH,
    STATUS_PENDING,
    SUBJECT_MAX_LENGTH,
    TASK_STATUSES,
    TASK_TYPES,
)

# Define a private helper function that checks whether
# the supplied data is a Python dictionary.
# raw represents the data received from the caller.
def _as_dict(raw):
    # Check whether the supplied value is a dictionary.
    # This ensures that the validation functions receive
    # data in the expected key-value format.
    if not isinstance(raw, dict):
        # Raise a ValueError if the supplied data is not
        # a dictionary.
        # This prevents the validation process from
        # continuing with an unsupported data structure.
        raise ValueError("Request body must be a JSON object.")
    # Return the original dictionary after validation.
    return raw

# Define a private helper function that checks whether
# the supplied dictionary contains any unexpected fields.
# data contains the supplied input values.
# allowed contains the names of the fields that are permitted.
def _reject_unknown(data, allowed):
    # Convert the dictionary keys into a set and subtract
    # the set of permitted field names.
    # The resulting set contains only fields that are
    # not included in the allowed collection.
    unknown = set(data) - set(allowed)
    # Check whether any unexpected fields were found.
    if unknown:
         # Raise a ValueError listing all unexpected fields.
        # sorted() arranges the field names alphabetically
        # to produce a consistent error message.
        # join() combines the field names into one string,
        # separating them with commas.
        raise ValueError(
            f"Unknown field(s): {', '.join(sorted(unknown))}"
        )

# Define a private helper function that determines
# whether a supplied value should be treated as empty.
# value represents the input being checked.
def _blank(value):
    # Return True if the value is None.
    # Also return True if the value is a string containing
    # only whitespace characters or is completely empty.
    # strip() removes whitespace from both ends of a string.
    # This means values such as "", "   ", and "\t" are
    # all treated as blank (empty strings are falsy in Python).
    return value is None or (isinstance(value, str) and not value.strip())

# Define a helper function that validates and converts
# a supplied value into a whole number.
# value is the input that needs to be validated.
# field identifies the name of the field being checked.
# minimum defines the smallest permitted integer.
# By default, the minimum allowed value is 1.
def parse_int(value, field, minimum=1):
    # Check whether the supplied value is a boolean.
    # In Python, bool is a subclass of int, meaning that
    # True and False can otherwise pass integer checks.
    # Explicitly reject them because they are not valid
    # integer values for these fields.
    if isinstance(value, bool):
        raise ValueError(f"{field} must be a whole number.")
    # Check whether the value is a string containing
    # only numerical digits.
    # If so, remove surrounding whitespace and convert
    # the string into an integer.
    # For example, " 15 " becomes 15.
    if isinstance(value, str) and value.strip().isdigit():
        value = int(value.strip())
    # Verify that the resulting value is an integer
    # and that it is not smaller than the permitted minimum.
    # Reject values that fail either condition.
    if not isinstance(value, int) or value < minimum:
        # Raise a ValueError explaining the expected
        # minimum value for the supplied field.
        raise ValueError(
            f"{field} must be a whole number of at least {minimum}."
        )
    # Return the validated integer.
    return value

# Define a helper function that validates and converts
# different representations of boolean values into
# Python's True or False values.
# value is the input being checked.
# field identifies the name of the field being validated.
# default defines the value to return when the input is None.
# By default, missing values are treated as False.
def parse_bool(value, field, default=False):

    # If no value was supplied, return the configured default.
    if value is None:
        return default

    # If the supplied value is already a boolean,
    # return it without performing any conversion.
    if isinstance(value, bool):
        return value

    # Check whether the supplied value is a string.
    # If so, remove surrounding whitespace and convert
    # all characters to lowercase.
    # This allows different capitalisations to be accepted.
    if isinstance(value, str):
        lowered = value.strip().lower()
        # Recognise common string representations of True.
        if lowered in ("true", "1", "yes"):
            return True
        # Recognise common string representations of False.
        # An empty string is also treated as False.
        if lowered in ("false", "0", "no", ""):
            return False
    # If the supplied value does not match any supported
    # boolean representation, reject it.
    raise ValueError(f"{field} must be true or false.")

# Define a helper function that validates text fields.
# value contains the supplied text.
# field identifies the field being validated.
# max_length specifies the maximum permitted number of characters.
# required determines whether an empty value is permitted.
def parse_text(value, field, max_length, required):

    # Check whether the supplied value is None or contains
    # only whitespace characters.
    if _blank(value):
        # If the field is required, reject the empty value.
        if required:
            raise ValueError(f"{field} is required.")
        # If the field is optional, return None.
        # This provides a consistent representation for
        # optional fields that were not supplied.
        return None
    
    # Ensure that the supplied value is a string.
    # Reject numbers, booleans, lists, and other data types.
    if not isinstance(value, str):
        raise ValueError(f"{field} must be text.")
    
    # Remove whitespace from the beginning and end
    # of the supplied string.
    value = value.strip()
    # Check whether the resulting text exceeds
    # the maximum permitted character length.
    if len(value) > max_length:
        # Raise a ValueError if the text is too long.
        raise ValueError(
            f"{field} must be at most {max_length} characters."
        )

    # Return the validated and trimmed text.
    return value


# Define a helper function that validates the supplied task type.
# value contains the task type submitted by the caller.
def parse_task_type(value):
    # Check whether the supplied task type exists
    # in the TASK_TYPES collection imported from constants.py.
    # Only task types explicitly defined in that collection
    # are accepted.
    if value not in TASK_TYPES:
        # Raise a ValueError listing all permitted task types.
        # join() combines the available task types into
        # a comma-separated string.
        raise ValueError(
            f"task_type must be one of: {', '.join(TASK_TYPES)}."
        )
    # Return the validated task type.
    return value

# Define a helper function that validates and normalises
# the due date and time supplied for a manual task.
# value contains the submitted date/time string.
def parse_due_at(value):

    # Ensure that the supplied value is a string.
    # The due date is required and must be provided
    # in a supported date/time format.
    if not isinstance(value, str):
        raise ValueError("due_at is required (YYYY-MM-DD HH:MM).")

    # Remove surrounding whitespace.
    # Replace the letter T with a space so that ISO-style
    # date/time values can also be accepted.
    # For example, "2026-11-30T14:30" becomes
    # "2026-11-30 14:30".
    text = value.strip().replace("T", " ")

    # Try parsing the supplied value using two supported formats:
    # 1. The standard format defined by DUE_AT_FORMAT.
    # 2. A format that also includes seconds.
    for fmt in (DUE_AT_FORMAT, "%Y-%m-%d %H:%M:%S"):

        # Attempt to convert the supplied string into
        # a Python datetime object using the current format.
        try:
            # Convert the parsed datetime back into the
            # standard format defined by DUE_AT_FORMAT.
            # This ensures that accepted inputs are stored
            # and returned using one consistent format.
            return datetime.strptime(text, fmt).strftime(DUE_AT_FORMAT)
        # If the current format does not match the supplied
        # value, try the next supported format.
        except ValueError:
            continue

    # If neither supported format matches, reject the value.
    # !r displays the original input using its representation,
    # which can make whitespace and other characters easier
    # to identify when debugging invalid input.
    raise ValueError(
        f"Invalid due_at {value!r}. Use YYYY-MM-DD HH:MM."
    )

# Define a function that validates and normalises all
# the data required to create a new manual task.
# raw contains the original data submitted by the caller.
def normalize_create(raw):

    # Ensure that the supplied data is a dictionary.
    # If it is not, _as_dict() raises a ValueError.
    data = _as_dict(raw)

    # Check that the request contains only fields
    # permitted when creating a manual task.
    # Any additional or unexpected fields are rejected.
    _reject_unknown(
        data,
        ("outreach_id", "task_type", "due_at", "subject", "message"),
    )

    # Validate each field individually and return
    # a new dictionary containing the normalised values.
    return {

        # Validate outreach_id as a whole number.
        # This identifies the outreach record associated
        # with the new manual task.
        "outreach_id": parse_int(data.get("outreach_id"), "outreach_id"),

        # Validate task_type against the allowed task types.
        "task_type": parse_task_type(data.get("task_type")),

        # Validate and normalise the due date and time.
        "due_at": parse_due_at(data.get("due_at")),

        # Validate the subject.
        # It is required and must not exceed SUBJECT_MAX_LENGTH.
        "subject": parse_text(
            data.get("subject"), "subject", SUBJECT_MAX_LENGTH, True
        ),

        # Validate the message.
        # It is optional and must not exceed MESSAGE_MAX_LENGTH.
        "message": parse_text(
            data.get("message"), "message", MESSAGE_MAX_LENGTH, False
        ),
    }

# Create a dictionary that associates each editable task
# field with the function responsible for validating it.
# The dictionary allows normalize_update() to select
# the appropriate validation function dynamically.
_UPDATE_PARSERS = {

    # Use parse_task_type() to validate task types.
    "task_type": parse_task_type,

    # Use parse_due_at() to validate due dates and times.
    "due_at": parse_due_at,

    # Use a lambda function to validate subjects.
    # The lambda receives a value and passes it to parse_text().
    # Subjects are required and must respect SUBJECT_MAX_LENGTH.
    "subject": lambda v: parse_text(
        v, "subject", SUBJECT_MAX_LENGTH, True
    ),

    # Use another lambda function to validate task messages.
    # Messages are optional and must respect MESSAGE_MAX_LENGTH.
    "message": lambda v: parse_text(
        v, "message", MESSAGE_MAX_LENGTH, False
    ),
}

# Define a function that validates and normalises
# the fields supplied when updating an existing task.
# raw contains the original update data.
def normalize_update(raw):

    # Ensure that the supplied data is a dictionary.
    data = _as_dict(raw)

    # Reject any fields that are not included in EDITABLE_FIELDS.
    # This ensures that users can only update fields explicitly
    # permitted by the application.
    _reject_unknown(data, EDITABLE_FIELDS)

    # Check whether the caller supplied an empty dictionary.
    # If there are no fields to update, reject the request.
    if not data:
        raise ValueError("Nothing to update.")

    # Create and return a dictionary containing the validated
    # values for all fields included in the update request.
    return {

        # For each editable field, retrieve its corresponding
        # validation function from _UPDATE_PARSERS.
        # Execute that function using the supplied field value.
        #
        # The dictionary comprehension only includes fields
        # that were actually provided in the original request.
        #
        # This allows partial updates instead of requiring
        # every editable field to be submitted.
        field: _UPDATE_PARSERS[field](data[field])

        # Iterate through the permitted editable fields.
        for field in EDITABLE_FIELDS
        # Include only fields present in the submitted data.
        if field in data
    }

# Define a function that validates and normalises the
# optional information supplied when completing a task.
# raw contains the original completion options.
def normalize_complete(raw):

    # Ensure that the supplied data is a dictionary.
    data = _as_dict(raw)

    # Reject any fields that are not supported during
    # the task completion process.
    _reject_unknown(
        data,
        (
            "log_communication",
            "update_contact_dates",
            "direction",
            "subject",
            "content",
        ),
    )

    # Validate the log_communication option.
    # If the value is missing, parse_bool() defaults to False.
    # This determines whether a communication record
    # should be created when the task is completed.
    log = parse_bool(data.get("log_communication"), "log_communication")

    # Validate the update_contact_dates option.
    # If the value is missing, it also defaults to False.
    # This determines whether the associated contact dates
    # should be updated after completing the task.
    update_dates = parse_bool(
        data.get("update_contact_dates"), "update_contact_dates"
    )

    # Create a dictionary containing the normalised
    # completion options.
    # The communication-related values are initially set
    # to None because they are only needed if communication
    # logging is enabled.
    options = {
        "log_communication": log,
        "update_contact_dates": update_dates,
        "direction": None,
        "subject": None,
        "content": None,
    }

    # Check whether any communication-related fields
    # were actually supplied with a non-blank value.
    # any() returns True if at least one of the supplied
    # expressions evaluates to True.
    comm_fields_given = any(
        not _blank(data.get(key))
        for key in ("direction", "subject", "content")
    )

    # Prevent communication details from being supplied
    # when communication logging has not been enabled.
    # This avoids accepting information that would otherwise
    # be ignored by the completion process.
    if comm_fields_given and not log:
        raise ValueError(
            "direction/subject/content were supplied but "
            "log_communication is not true."
        )

    # Only validate the communication-related fields
    # if the caller has enabled communication logging.
    if log:

        # Retrieve the requested communication direction.
        direction = data.get("direction")

        # If no direction was supplied, use the default
        # communication direction defined in constants.py.
        if _blank(direction):
            direction = DEFAULT_COMMUNICATION_DIRECTION

        # Verify that the direction is included in the
        # COMMUNICATION_DIRECTIONS collection.
        if direction not in COMMUNICATION_DIRECTIONS:
            # Reject any unsupported communication direction.
            raise ValueError(
                "direction must be one of: "
                f"{', '.join(COMMUNICATION_DIRECTIONS)}."
            )

        # Store the validated communication direction.
        options["direction"] = direction
        # Validate the optional communication subject.
        # It must be text and cannot exceed SUBJECT_MAX_LENGTH.
        # If it is missing or blank, store None.
        options["subject"] = parse_text(
            data.get("subject"), "subject", SUBJECT_MAX_LENGTH, False
        )
        # Validate the optional communication content.
        # It must be text and cannot exceed CONTENT_MAX_LENGTH.
        # If it is missing or blank, store None.
        options["content"] = parse_text(
            data.get("content"), "content", CONTENT_MAX_LENGTH, False
        )
    # Return the completed and normalised options dictionary.
    return options


# Define a function that validates and normalises
# the filters supplied when retrieving manual tasks.
# raw contains the original filter values.
def normalize_list_filters(raw):

    # Ensure that the supplied filters are represented
    # as a Python dictionary.
    data = _as_dict(raw)

    # Reject query parameters that are not recognised.
    # Only the listed filters are permitted when retrieving
    # a list of manual tasks.
    _reject_unknown(
        data,
        (
            "status",
            "outreach_id",
            "lead_id",
            "due_on_or_before",
            "overdue",
            "limit",
            "offset",
        ),
    )

    # Retrieve the requested task status.
    status = data.get("status")

    # Treat a missing or blank status as None.
    # None indicates that no status filter was requested.
    if _blank(status):
        status = None

    # If a status was supplied, verify that it is included
    # in the TASK_STATUSES collection.
    elif status not in TASK_STATUSES:
         # Reject unsupported task statuses.
        raise ValueError(
            f"status must be one of: {', '.join(TASK_STATUSES)}."
        )

    # Retrieve the outreach ID from the supplied filters.
    outreach_id = data.get("outreach_id")

    # If the outreach ID is missing or blank, use None.
    # Otherwise, validate it as a positive whole number.
    outreach_id = (
        None if _blank(outreach_id)
        else parse_int(outreach_id, "outreach_id")
    )

    # Retrieve the lead ID from the supplied filters.
    lead_id = data.get("lead_id")

    # If the lead ID is missing or blank, use None.
    # Otherwise, validate it as a positive whole number.
    lead_id = None if _blank(lead_id) else parse_int(lead_id, "lead_id")

    # Retrieve the optional due date filter.
    due_limit = data.get("due_on_or_before")

    # If the supplied value is missing or blank,
    # do not apply a due date filter.
    if _blank(due_limit):
        due_limit = None

    # Otherwise, validate and normalise the supplied date.
    else:
        # Convert the supplied value to a string and
        # remove any surrounding whitespace.
        text = str(due_limit).strip()

        # Check whether the supplied value contains
        # exactly 10 characters.
        # This is intended to identify date-only values
        # in YYYY-MM-DD format.
        if len(text) == 10:

            # Attempt to parse the value as an ISO date.
            try:
                # Convert the date into the standard
                # YYYY-MM-DD format and append 23:59.
                # This means the filter includes the entire
                # specified calendar day up to 23:59.
                due_limit = f"{date.fromisoformat(text).isoformat()} 23:59"

            # If the supplied date is invalid, reject it.
            except ValueError:
                # Raise a new validation error.
                # from None suppresses the original exception
                # context from being displayed.
                raise ValueError(
                    f"Invalid due_on_or_before {text!r}."
                ) from None

        # If the value is not a date-only string,
        # interpret it as a date and time.
        # parse_due_at() validates the supported formats
        # and converts the result into the standard format.
        else:
            due_limit = parse_due_at(text)

    # Validate the overdue filter.
    # If the value is missing, it defaults to False.
    overdue = parse_bool(data.get("overdue"), "overdue")

    # If the caller requested overdue tasks,
    # ensure that the status filter is either unspecified
    # or already set to pending.
    if overdue:

        # Overdue filtering only applies to pending tasks.
        # Reject requests that combine overdue=True with
        # another explicitly selected status.
        if status not in (None, STATUS_PENDING):
            raise ValueError("overdue only applies to pending tasks.")

        # Automatically set the status filter to pending.
        # This ensures that overdue results only include
        # pending tasks.
        status = STATUS_PENDING

    # Retrieve the requested maximum number of tasks.
    limit = data.get("limit")

    # If no limit was supplied, use DEFAULT_LIST_LIMIT.
    # Otherwise, validate the supplied value as a positive
    # whole number and compare it with MAX_LIST_LIMIT.
    # min() ensures that the requested limit never exceeds
    # the maximum permitted number of results.
    limit = (
        DEFAULT_LIST_LIMIT if _blank(limit)
        else min(parse_int(limit, "limit"), MAX_LIST_LIMIT)
    )

    # Retrieve the requested pagination offset.
    offset = data.get("offset")

    # If no offset was supplied, start from the first record.
    # Otherwise, validate it as a whole number.
    # The minimum is explicitly set to zero because
    # an offset of zero is valid.
    offset = 0 if _blank(offset) else parse_int(offset, "offset", 0)

    # Return all validated and normalised filters
    # in a single dictionary.
    # The repository can use this dictionary to construct
    # the appropriate database query.
    return {
        # The validated task status, or None if no
        # status filter was requested.
        "status": status,

        # The validated outreach ID, or None if unspecified.
        "outreach_id": outreach_id,

        # The validated lead ID, or None if unspecified.
        "lead_id": lead_id,

        # The normalised due date/time cutoff, or None
        # if no due date filter was requested.
        "due_on_or_before": due_limit,

        # Indicates whether the caller requested overdue tasks.
        "overdue": overdue,

        # The validated and capped maximum number of results.
        "limit": limit,

        # The validated number of records to skip.
        "offset": offset,
    }
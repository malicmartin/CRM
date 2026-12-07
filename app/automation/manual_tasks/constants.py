
TASK_TYPES = ("call", "email", "meeting", "investigation")

SOURCE_MANUAL = "manual"
SOURCE_SEQUENCE = "sequence"

HUMAN_ACTION_TO_TASK_TYPE = {
    "automated_phone_call": "call",
    "human_investigation": "investigation",
    "manual_call": "call",     # legacy
    "manual_email": "email",   # legacy
}

DEFAULT_SEQUENCE_TASK_TIME = "09:00"

TASK_TYPE_TO_COMMUNICATION_TYPE = {
    "call": "call",
    "email": "email",
    "meeting": "meeting",
    "investigation": "note",
}

STATUS_PENDING = "pending"
STATUS_COMPLETED = "completed"
STATUS_CANCELLED = "cancelled"
TASK_STATUSES = (STATUS_PENDING, STATUS_COMPLETED, STATUS_CANCELLED)

DELETABLE_STATUSES = (STATUS_PENDING, STATUS_CANCELLED)


DUE_AT_FORMAT = "%Y-%m-%d %H:%M"


BLOCKED_OUTREACH_STATUSES = frozenset({"unsubscribed"})


COMMUNICATION_SOURCE = "manual_task"


COMMUNICATION_DIRECTIONS = ("outbound", "inbound")
DEFAULT_COMMUNICATION_DIRECTION = "outbound"

SUBJECT_MAX_LENGTH = 200
MESSAGE_MAX_LENGTH = 5000
CONTENT_MAX_LENGTH = 20000

EDITABLE_FIELDS = ("task_type", "due_at", "subject", "message")

DEFAULT_LIST_LIMIT = 200
MAX_LIST_LIMIT = 1000
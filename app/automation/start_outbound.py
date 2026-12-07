
from .queue import build_daily_batch

from .unsubscribe_sync import sync_unsubscribes

from .executor import execute_record

# This defines the main entry point for the outbound automation.
# The optional today argument allows us to specify which date 
# should be used when building the daily batch.
# If no date is supplied, the queue-building function 
# handles its default behavior.
def start_outbound(today=None):

    # Before preparing or executing outbound communications, 
    # the automation synchronizes unsubscribe information.
    stopped = sync_unsubscribes()
    # The returned value is stored in stopped 
    # and printed for logging purposes.
    print(f"Unsubscribes applied: {stopped}")

    # This calls the queue-building function and 
    # retrieves the records scheduled for processing.
    batch = build_daily_batch(today=today)

    # The returned dictionary contains two separate groups:
    # -new_contacts: Contacts entering the outbound process for the first time.
    new_contacts = batch["new_contacts"]
    # -follow_ups: Existing contacts scheduled for another communication
    follow_ups = batch["follow_ups"]

    # Log batch information
    print(
        f"New contacts: {len(new_contacts)}"
    )
    print(
        f"Follow-ups: {len(follow_ups)}"
    )

    # Execute new contacts, This iterates through the new-contact records.
    # Each record is passed individually to execute_record(), 
    # which handles its execution
    for record in new_contacts:
        execute_record(record)
    # Execute follow-ups, This performs the same operation 
    # for the follow-up records.
    for record in follow_ups:
        execute_record(record)

    # Return execution statistics, once both groups have been processed, 
    # the function returns a summary.
    return {
        "new_contacts": len(new_contacts),
        "follow_ups": len(follow_ups),
        "total": len(new_contacts) + len(follow_ups),
    }

# Direct execution, this allows the module 
# to be executed directly as a Python script.
# (When imported by another module, this block is skipped)
if __name__ == "__main__":
    start_outbound()
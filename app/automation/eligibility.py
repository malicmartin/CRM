"""
These are statuses that should prevent a lead from being contacted through remarketing.
- not_interested: the lead has indicated they aren't interested.
- bounced: previous email delivery failed.
- unsubscribed: the lead has opted out.
"""
NEVER_CONTACT_STATUSES = {
    "not_interested",
    "bounced",
    "unsubscribed",
}

"""
These statuses prevent a record from entering 
the automated contact workflow.

Notice that this set includes customer and paused, 
which aren't in NEVER_CONTACT_STATUSES.

That distinction matters: a customer or paused lead is 
blocked from automated outreach, but isn't necessarily 
someone who must never receive any kind of contact.
"""
BLOCKED_AUTOMATED_CONTACT_STATUSES = {
    "not_interested",
    "bounced",
    "unsubscribed",
    "customer",
    "paused",
}

"""
This is a narrower restriction. 
It prevents manual tasks from being created 
for unsubscribed leads, but permits manual 
tasks for the other statuses.
"""
MANUAL_TASK_BLOCKED_STATUSES = {
    "unsubscribed",
}

# Returns True if the outreach status doesn't prohibit a manual task.
def is_eligible_for_manual_task(outreach) -> bool:

    return outreach["status"] not in MANUAL_TASK_BLOCKED_STATUSES


# Checks whether a record is allowed to enter the automated contact workflow.
# The function returns False for any status in 
# BLOCKED_AUTOMATED_CONTACT_STATUSES; otherwise, it returns True.
def is_eligible_for_contact(outreach) -> bool:
 
    status = outreach["status"]

    if status in BLOCKED_AUTOMATED_CONTACT_STATUSES:
        return False

    return True



"""
This applies a separate set of rules for remarketing. 
It excludes records already in the "outreach" status, 
records that must never be contacted, and paused records.

One thing worth noticing: is_eligible_for_remarketing() 
currently checks paused separately rather than including 
it in NEVER_CONTACT_STATUSES. That makes sense if paused leads 
are excluded from remarketing but aren't permanently excluded from contact.
"""
def is_eligible_for_remarketing(outreach) -> bool:

    status = outreach["status"]

 
    if status == "outreach":
        return False

    if status in NEVER_CONTACT_STATUSES:
        return False

    if status == "paused":
        return False

    return True
"""
Manual tasks: follow-ups (call / email / meeting) the user creates
themselves for an outreach record. Stored in the `human_tasks` table.

Not to be confused with automation/human_tasks.py, which handles
sequence-driven actions stored on the outreach record
(outreach.next_action).

    constants.py    vocabularies and limits
    validation.py   untrusted input -> clean dicts (ValueError on bad input)
    repository.py   raw SQL
    service.py      business rules; never commits
"""
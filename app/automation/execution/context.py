from dataclasses import dataclass
from typing import Any
from ..eligibility import is_eligible_for_contact
from ..outreach_data import get_outreach_and_lead
from ..sequence import (
    get_sequence_by_id,
    get_sequence_step_by_id,
)
AUTOMATED_ACTIONS = {
    "first_attempt",
    "automated_follow_up",
    "last_follow_up",
}
@dataclass(frozen=True)
class ExecutionContext:
    lead: Any
    outreach: Any
    step: Any
    sequence: Any
def load_context(cursor, lead_id):
    outreach, lead = get_outreach_and_lead(
        cursor,
        lead_id,
    )
    if not is_eligible_for_contact(outreach):
        return None
    step_id = outreach["current_sequence_step_id"]
    if step_id is None:
        raise ValueError(
            f"Outreach for lead {lead_id} "
            "has no current sequence step."
        )
    step = get_sequence_step_by_id(
        cursor,
        step_id,
    )
    if step is None:
        raise ValueError(
            f"No sequence step found for ID {step_id}."
        )
    action = step["action"]
    if action not in AUTOMATED_ACTIONS:
        return None
    if outreach["next_action"] != action:
        raise ValueError(
            f"Outreach for lead {lead_id} is inconsistent: "
            f"next_action is '{outreach['next_action']}', "
            f"but sequence step {step_id} has action '{action}'."
        )
    sequence = get_sequence_by_id(
        cursor,
        step["campaign_sequence_id"],
    )
    if sequence is None:
        raise ValueError(
            f"No campaign sequence found for "
            f"sequence ID {step['campaign_sequence_id']}."
        )
    return ExecutionContext(
        lead=lead,
        outreach=outreach,
        step=step,
        sequence=sequence,
    )
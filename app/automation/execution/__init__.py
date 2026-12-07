"""
Building blocks for executor.execute_record().

    db_session         transaction() context manager
    outbox_queries     SELECT helpers for communication_outbox
    context            phase 1: load + validate outreach state
    outbox_resolution  phase 2: find or create the durable outbox record
    finalize           communication history + outreach state transition
    send               phase 5: SMTP call + result normalization
    persist            phase 6: persist the SMTP result
"""
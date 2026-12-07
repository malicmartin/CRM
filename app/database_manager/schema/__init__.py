

from . import (
    leads,
    campaigns,
    outreach,
    communications,
    human_tasks,
)

MODULES = (
    leads,
    campaigns,
    outreach,
    communications,
    human_tasks,
)

TABLES = [table for module in MODULES for table in module.TABLES]

INDEXES = [index for module in MODULES for index in module.INDEXES]
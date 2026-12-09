
"""Public interface for the Today automation package.

This module exposes the main service functions so other parts
of the application can import them directly from the package.

For example:

    from app.automation.today import get_today

Instead of:

    from app.automation.today.service import get_today
"""


# Import the public functions from the internal service module.
#
# service.py contains the actual implementation.
# This module simply makes these functions available at package level.
from .service import (
    get_today,
    get_today_automation,
    get_today_tasks,
)


# __all__ explicitly defines which names are considered public
# when using wildcard imports:
#
#     from app.automation.today import *
#
# Only these three service functions are exported.
#
# It also documents the intended public interface of the package.
__all__ = [
    "get_today",
    "get_today_automation",
    "get_today_tasks",
]

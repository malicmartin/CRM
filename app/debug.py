
import functools
import logging
import time

logging.basicConfig(
    level=logging.DEBUG,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("crm")


def trace_function(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        name = func.__qualname__
        start = time.perf_counter()

        logger.debug("START %s", name)
        logger.debug(
            "INPUTS %s | positional types=%s | keyword types=%s",
            name,
            [type(arg).__name__ for arg in args],
            {key: type(value).__name__
             for key, value in kwargs.items()},
        )

        try:
            result = func(*args, **kwargs)

            logger.debug(
                "END %s | return_type=%s | duration=%.4fs",
                name,
                type(result).__name__,
                time.perf_counter() - start,
            )
            return result

        except Exception:
            logger.exception("FAILED %s", name)
            raise

    return wrapper

import math

# Maximum number of tasks shown on each page.
# Contact and investigation tasks are paginated separately.
TODAY_PAGE_SIZE = 30


def parse_page(raw, default=1):
    """
    Convert a URL page value into a positive integer.

    If the value is missing, invalid, zero, or negative,
    return the default page number.
    """
    try:
        # Convert the URL value to an integer.
        page = int(raw)
    except (TypeError, ValueError):
        # Use the default if conversion fails.
        return default

    # Page numbers must start at 1.
    return page if page >= 1 else default


def paginate(items, page, page_size=TODAY_PAGE_SIZE):
    """
    Return the requested page of an existing list,
    along with information about the available pages.
    """

    # Count all items in the list.
    total_items = len(items)

    # Calculate the number of pages, keeping at least one page.
    # ceil rounds the number up, while max return the larger of
    # the two numbers, with 1 being the floor
    total_pages = max(1, math.ceil(total_items / page_size))

    # Keep the requested page within the available page range.
    # This line makes sure, that the requested page is within
    # the available range max(page, 1) ensures it is at least 1.
    # min(..., total_pages) ensures that the number stays within
    # 1 and total_pages
    page = min(max(page, 1), total_pages)

    # Calculate the starting list index for this page.
    # Python uses zero-based indexing:
    # indices 0–29 are page 1, 30–59 are page 2, and so on.
    start = (page - 1) * page_size

    # Return a Python dictionary with two things:
    # a list after being sliced ("items")
    # "pagination" - a nested dictionary
    return {
        # Return only the items for the requested page.
        # The page_size variable is set through the
        # TODAY_PAGE_SIZE constant at the top
        "items": items[start:start + page_size],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total_items": total_items,
            "total_pages": total_pages,
            "has_previous": page > 1,
            "has_next": page < total_pages,
        },
    }

import math


def total_pages(total_items: int, page_size: int) -> int:
    """Returns the number of pages needed to display total_items at page_size per page."""
    if total_items <= 0 or page_size <= 0:
        return 0
    return math.ceil(total_items / page_size)

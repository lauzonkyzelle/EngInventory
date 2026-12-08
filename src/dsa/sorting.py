"""D8 Merge Sort (stable) - sorted report exports.

Complexity | time        | space
merge_sort | O(n log n)  | O(n)   (stable: equal keys keep input order)

How it works, in short: split the list in half, sort each half the
same way (recursively), then merge the two sorted halves by repeatedly
taking the smaller front element. A list of 0 or 1 items is already
sorted, which is where the splitting stops. Merge sort is "stable":
items with equal keys stay in their original order, which matters when
a report is sorted by one column and then by another.
"""
from typing import Any, Callable, List, Optional


def merge_sort(items: List[Any],
               key: Optional[Callable[[Any], Any]] = None,
               reverse: bool = False) -> List[Any]:
    """Return a new list sorted by key. O(n log n).

    The sort is stable, also when reverse=True. If no key function is
    given, the items themselves are compared. The input list is not
    changed.
    """
    get_key = key if key is not None else (lambda element: element)
    if len(items) <= 1:  # nothing to sort
        return list(items)

    # Split in half and sort each half.
    middle = len(items) // 2
    left = merge_sort(items[:middle], key, reverse)
    right = merge_sort(items[middle:], key, reverse)

    # Merge the two sorted halves into one sorted list.
    merged: List[Any] = []
    i = j = 0
    while i < len(left) and j < len(right):
        # Only take from the right when it is strictly "ahead" of the
        # left. On a tie we take from the left, which keeps equal
        # items in their original order (stability).
        if reverse:
            take_right = get_key(left[i]) < get_key(right[j])
        else:
            take_right = get_key(right[j]) < get_key(left[i])
        if take_right:
            merged.append(right[j])
            j += 1
        else:
            merged.append(left[i])
            i += 1
    # One side ran out; the rest of the other side is already sorted.
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged

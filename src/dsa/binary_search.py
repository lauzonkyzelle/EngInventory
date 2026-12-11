"""D9 Binary Search - fast lookup within a sorted array.

Complexity     | time
binary_search  | O(log n)   space O(1)
How it works, in short: look at the middle element. If it is the
target, we are done. If the target is bigger, it can only be in the
right half; if smaller, only in the left half. Each step throws away
half of what is left, so even 1,000,000 items need only about 20
checks. The array must already be sorted for this to work.
"""
from typing import Any, Callable, List, Optional


def binary_search(arr: List[Any], target: Any,
                  key: Optional[Callable[[Any], Any]] = None) -> int:
    """Return the index of the target, or -1 if it is absent. O(log n).

    The array must be sorted ascending by `key`. If no key function is
    given, the elements themselves are compared. For example, pass
    key=lambda item: item.item_id to search a list of objects by ID.
    """
    get_key = key if key is not None else (lambda element: element)
    low, high = 0, len(arr) - 1
    while low <= high:
        middle = (low + high) // 2
        middle_key = get_key(arr[middle])
        if middle_key == target:
            return middle
        if middle_key < target:
            low = middle + 1  # target can only be in the right half
        else:
            high = middle - 1  # target can only be in the left half
    return -1
00,000 items need only about 20
checks. The array must already be sorted for this to work.
"""
from typing import Any, Callable, List, Optional


def binary_search(arr: List[Any], target: Any,
                  key: Optional[Callable[[Any], Any]] = None) -> int:
    """Return the index of the target, or -1 if it is absent. O(log n).

    The array must be sorted ascending by `key`. If no key function is
    given, the elements themselves are compared. For example, pass
    key=lambda item: item.item_id to search a list of objects by ID.
    """
    get_key = key if key is not None else (lambda element: element)
    low, high = 0, len(arr) - 1
    while low <= high:
        middle = (low + high) // 2
        middle_key = get_key(arr[middle])
        if middle_key == target:
            return middle
        if middle_key < target:
            low = middle + 1  # target can only be in the right half
        else:
            high = middle - 1  # target can only be in the left half
    return -1

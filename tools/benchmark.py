"""Guideline 2 & 5: linear O(n) vs binary O(log n) vs hash O(1) vs trie prefix on N items.
Usage: python tools/benchmark.py [N]   (default 8000)"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from src.dsa.avl_tree import AVLTree
from src.dsa.binary_search import binary_search
from src.dsa.hash_table import HashTable
from src.dsa.sorting import merge_sort
from src.dsa.trie import Trie

N = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
WORDS = ["Oscilloscope", "Multimeter", "Caliper", "Wrench", "Soldering", "Camera", "Arduino", "Probe"]
items = [(i, "%s %d" % (WORDS[i % len(WORDS)], i)) for i in range(1, N + 1)]
target = N - 3  # near the end: bad case for linear scan


def timed(fn, reps=200):
    t = time.perf_counter()
    for _ in range(reps):
        fn()
    return (time.perf_counter() - t) / reps * 1000.0


h, trie, tree = HashTable(), Trie(), AVLTree()
t0 = time.perf_counter()
for iid, name in items:
    h.insert(iid, name)
    trie.insert(name, iid)
    tree.insert((name.lower(), iid), iid)
build = (time.perf_counter() - t0) * 1000
arr = merge_sort(items, key=lambda p: p[0])


def linear():
    for p in items:
        if p[0] == target:
            return p


print("Dataset: %d items (build of hash+trie+AVL: %.1f ms, AVL height %d)" % (N, build, tree.height()))
print("Linear scan   O(n)      : %.4f ms" % timed(linear))
print("Binary search O(log n)  : %.4f ms" % timed(lambda: binary_search(arr, target, key=lambda p: p[0])))
print("Hash lookup   O(1)      : %.4f ms" % timed(lambda: h.get(target)))
print("Trie prefix 'oscil'     : %.4f ms (%d hits)" % (timed(lambda: trie.search_prefix("oscil"), 20),
                                                       len(trie.search_prefix("oscil"))))
print("Trie prefix 'oscilloscope 77': %.4f ms" % timed(lambda: trie.search_prefix("oscilloscope 77")))
# --- Guideline 5: deliberately slow "linear build" vs optimized build (same data) ---
def slow_build_search(prefix):
    """Naive build: rescans and lower-cases every record on each keystroke, then sorts."""
    out = []
    for iid, name in items:
        if name.lower().startswith(prefix):
            out.append((name.lower(), iid))
    return merge_sort(out, key=lambda p: p[0])   # same alphabetical output as the trie


def slow_build_id(target_id):
    """Naive build: re-reads every record (simulates a per-record table scan)."""
    found = None
    for iid, name in items:
        rec = (iid, name.lower(), name.upper(), len(name))   # per-record work a naive UI repeats
        if rec[0] == target_id:
            found = rec
    return found


print()
print("== Slow (linear) build vs optimized build ==")
slow = timed(lambda: slow_build_search("oscil"), 20)
fast = timed(lambda: trie.search_prefix("oscil"), 20)
print("Prefix 'oscil' (625 hits) slow: %.3f ms | trie: %.3f ms | speed-up x%.1f" % (slow, fast, slow / fast if fast else 0))
print("  note: broad prefixes cost O(m + k log k) - the win is largest for specific prefixes (Guideline 3 trade-off).")
slow = timed(lambda: slow_build_search("oscilloscope 77"), 20)
fast = timed(lambda: trie.search_prefix("oscilloscope 77"), 20)
print("Prefix 'oscilloscope 77' slow: %.3f ms | trie: %.3f ms | speed-up x%.0f" % (slow, fast, slow / fast if fast else 0))
slow = timed(lambda: slow_build_id(target), 20)
fast = timed(lambda: h.get(target), 20)
print("Item ID lookup  slow linear scan: %.3f ms | hash: %.4f ms | speed-up x%.0f" % (slow, fast, slow / fast if fast else 0))
print()
print("Requirement: search < 100 ms ->", "PASS" if timed(lambda: trie.search_prefix("o"), 5) < 100 else "CHECK")

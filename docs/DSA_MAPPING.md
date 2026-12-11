# DSA mapping and complexity (Appendix B template)
| # | Structure | Used for | Operations (time) | Why chosen over alternatives |
|---|-----------|----------|-------------------|------------------------------|
| D1 | Hash table (chaining) | Item by ID, serial index, per-item waitlists | insert/get/delete/contains O(1) avg | Exact lookups; list/scan would be O(n) |
| D2 | AVL tree | A-Z browse, name range queries | insert/delete/search O(log n); in-order O(n); range O(log n + k) | Keeps order (hash cannot); guaranteed height vs plain BST |
| D3 | Trie | Prefix autocomplete / live search | insert/remove O(m); prefix O(m + subtree) | Cost depends on prefix length, not item count |
| D4 | Queue (linked) | FIFO waitlist per item | enqueue/dequeue/front O(1) | Fairness; not searchable (trade-off) |
| D5 | Stack | Undo last return | push/pop/peek O(1) | LIFO matches "undo most recent" |
| D6 | Min-heap | Overdue list, earliest due first | insert/extract O(log n); heapify O(n); peek O(1) | Most-urgent-first without full sort |
| D7 | Linked list | Active loans | insert O(1); remove/traverse O(n) | Frequent insert/remove of small set |
| D8 | Merge sort (stable) | Report exports, category browse | O(n log n), O(n) space | Stability keeps A-Z order inside categories |
| D9 | Binary search | Item-name lookup in sorted inventory during history export | O(log n) | Fast lookup in sorted array |
Persistence: every mutation is committed to SQLite immediately (write-through); structures are rebuilt from SQLite on start.

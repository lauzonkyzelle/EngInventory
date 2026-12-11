# Video Script (3:00–5:00) — General DSA Guidelines
Use `python tools/benchmark.py 5000` and your own `app.log` for on-screen numbers; record the live app search for the screen-recording requirement.
| Time | Guideline | Narration (summary) | On screen |
|---|---|---|---|
| 0:00–0:20 | Intro | Why choosing the right structure matters in an inventory app | Title + app |
| 0:20–1:10 | 1 Match structure to operation | ID lookup→hash, sorted list→AVL, prefix→trie, fairness→queue, undo→stack, urgency→heap | Diagram + app screens per feature |
| 1:10–2:00 | 2 Analyze complexity first | Linear O(n) vs binary O(log n) vs hash O(1) on the same 5,000 items; user-facing ops must be O(1)/O(log n) | Benchmark output |
| 2:00–2:50 | 3 Trade-offs | Hash is unordered → paired with AVL; show a rotation; queue not searchable; trie broad-prefix cost | Rotation animation, benchmark note |
| 2:50–3:35 | 4 Separate concerns | SQLite = durability, memory = speed, write-through; show a mutation reaching both | Architecture diagram, DB browser |
| 3:35–4:40 | 5 Validate with real data | Slow linear build vs optimized build; read timings from the status bar and `app.log` (`time_ms`) | Side-by-side recordings |
| 4:40–5:00 | Wrap-up | Summary of the five guidelines | Credits/attributions |

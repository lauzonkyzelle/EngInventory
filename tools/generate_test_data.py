"""Load N generated items into the app's database to demonstrate the
"search under 100 ms on 5,000+ items" requirement (Section 4.2).

Usage (close the app first):
    python tools/generate_test_data.py 5000

Items get serial numbers GEN-00000, GEN-00001, ... so running it twice does not
create duplicates. Remove them again with:
    python tools/generate_test_data.py --remove
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.app_paths import Paths  # noqa: E402
from src.db.db_manager import Database  # noqa: E402
from src.services.bootstrap import bootstrap  # noqa: E402

NAMES = ["Oscilloscope", "Multimeter", "Caliper", "Torque Wrench", "Soldering Iron",
         "Thermal Camera", "Arduino Kit", "Logic Probe", "Resistor Kit", "Breadboard",
         "Power Supply", "Signal Generator", "Micrometer", "Hex Key Set", "Heat Gun"]
CATEGORIES = ["Electronics", "Measuring", "Tools"]


def main() -> None:
    paths = Paths()
    bootstrap(paths)
    db = Database(paths.db)
    if len(sys.argv) > 1 and sys.argv[1] == "--remove":
        db.execute("DELETE FROM items WHERE serial_no LIKE 'GEN-%' "
                   "AND item_id NOT IN (SELECT item_id FROM loans)")
        sys.stdout.write("Generated items removed.\n")
        return
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    rows = []
    for i in range(n):
        rows.append(("%s %04d" % (NAMES[i % len(NAMES)], i), CATEGORIES[i % len(CATEGORIES)],
                     "Generated", "TEST-%d" % (i % 50), "GEN-%05d" % i, 1 + i % 5, 1 + i % 5,
                     "Good", "Store Room %d" % (1 + i % 9), "2024-01-01"))
    db.conn.executemany(
        "INSERT OR IGNORE INTO items(name,category,manufacturer,model,serial_no,quantity,"
        "available,condition,location,date_acquired) VALUES(?,?,?,?,?,?,?,?,?,?)", rows)
    db.conn.commit()
    total = db.query("SELECT COUNT(*) AS c FROM items")[0]["c"]
    sys.stdout.write("Done. The database now has %d items (%s).\n" % (total, paths.db))
    sys.stdout.write("Start the app and type in the search box: the time is shown under the table.\n")


if __name__ == "__main__":
    main()

"""First-run bootstrap: create folders, schema (via Database), seed sample data."""
import logging
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from src.app_paths import Paths
from src.db.db_manager import Database
from src.services.auth import AuthService
from src.services.inventory_service import InventoryService
from src.models.models import User

log = logging.getLogger("bootstrap")

SAMPLES = [
    ("Digital Oscilloscope", "Electronics", "Tektronix", "TBS1052B", "TEK-0001", 3, "Good", "Lab A - Shelf 1", (30, 90, 160)),
    ("Digital Multimeter", "Electronics", "Fluke", "117", "FLK-0002", 8, "Good", "Lab A - Shelf 2", (200, 150, 20)),
    ("Function Generator", "Electronics", "Rigol", "DG1022Z", "RIG-0003", 2, "Good", "Lab A - Shelf 1", (40, 130, 90)),
    ("Soldering Station", "Tools", "Hakko", "FX-888D", "HKO-0004", 5, "Good", "Lab B - Cabinet 3", (170, 50, 50)),
    ("Vernier Caliper", "Measuring", "Mitutoyo", "500-196-30", "MIT-0005", 10, "New", "Lab C - Drawer 1", (90, 90, 110)),
    ("Torque Wrench", "Tools", "Tekton", "24335", "TEK-0006", 2, "Fair", "Lab B - Cabinet 1", (120, 70, 150)),
    ("Arduino Mega Kit", "Electronics", "Arduino", "A000067", "ARD-0007", 6, "New", "Lab A - Bin 4", (0, 120, 140)),
    ("Thermal Camera", "Measuring", "FLIR", "C5", "FLR-0008", 1, "Good", "Lab C - Vault", (190, 90, 20)),
]


def _placeholder(color, label: str, path: Path) -> None:
    im = Image.new("RGB", (320, 240), color)
    d = ImageDraw.Draw(im)
    d.rectangle([10, 10, 309, 229], outline=(255, 255, 255), width=3)
    d.text((24, 110), label, fill=(255, 255, 255))
    im.save(path, "PNG")


def bootstrap(paths: Paths) -> bool:
    """Create the data folder, DB and sample data on first run. True if seeded."""
    first = not paths.db.exists()
    paths.ensure()
    db = Database(paths.db)
    seeded = False
    if first:
        auth = AuthService(db)
        auth.create_user("admin", "Admin@123", "System Administrator", "ADM-001", "Admin")
        auth.create_user("student1", "Student@123", "Juan Dela Cruz", "2024-0001", "Student")
        auth.create_user("faculty1", "Faculty@123", "Prof. Maria Santos", "FAC-100", "Faculty")
        svc = InventoryService(db, paths)
        admin = User(1, "admin", "System Administrator", "ADM-001", "Admin")
        with tempfile.TemporaryDirectory() as tmp:
            for n, cat, man, mod, sn, q, cond, loc, col in SAMPLES:
                img = Path(tmp) / (sn + ".png")
                _placeholder(col, n, img)
                svc.add_item(admin, n, cat, man, mod, sn, str(q), cond, loc, "2024-01-15", str(img))
        seeded = True
        log.info("FIRST_RUN seeded %d sample items", len(SAMPLES))
    db.close()
    return seeded

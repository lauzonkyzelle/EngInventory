"""First-run bootstrap for EngInventory.

Creates application folders, initializes the database,
and seeds sample users and inventory on the first run.
"""

import logging
import tempfile
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageDraw

from src.app_paths import Paths
from src.db.db_manager import Database
from src.models.models import User
from src.services.auth import AuthService
from src.services.inventory_service import InventoryService


log = logging.getLogger("bootstrap")


# Sample inventory records:
# (name, category, manufacturer, model, serial number,
#  quantity, condition, location, placeholder color)

SAMPLES: Tuple[tuple, ...] = (
    (
        "Digital Oscilloscope",
        "Electronics",
        "Tektronix",
        "TBS1052B",
        "TEK-0001",
        3,
        "Good",
        "Lab A - Shelf 1",
        (30, 90, 160),
    ),
    (
        "Digital Multimeter",
        "Electronics",
        "Fluke",
        "117",
        "FLK-0002",
        8,
        "Good",
        "Lab A - Shelf 2",
        (200, 150, 20),
    ),
    (
        "Function Generator",
        "Electronics",
        "Rigol",
        "DG1022Z",
        "RIG-0003",
        2,
        "Good",
        "Lab A - Shelf 1",
        (40, 130, 90),
    ),
    (
        "Soldering Station",
        "Tools",
        "Hakko",
        "FX-888D",
        "HKO-0004",
        5,
        "Good",
        "Lab B - Cabinet 3",
        (170, 50, 50),
    ),
    (
        "Vernier Caliper",
        "Measuring",
        "Mitutoyo",
        "500-196-30",
        "MIT-0005",
        10,
        "New",
        "Lab C - Drawer 1",
        (90, 90, 110),
    ),
    (
        "Torque Wrench",
        "Tools",
        "Tekton",
        "24335",
        "TEK-0006",
        2,
        "Fair",
        "Lab B - Cabinet 1",
        (120, 70, 150),
    ),
    (
        "Arduino Mega Kit",
        "Electronics",
        "Arduino",
        "A000067",
        "ARD-0007",
        6,
        "New",
        "Lab A - Bin 4",
        (0, 120, 140),
    ),
    (
        "Thermal Camera",
        "Measuring",
        "FLIR",
        "C5",
        "FLR-0008",
        1,
        "Good",
        "Lab C - Vault",
        (190, 90, 20),
    ),
)


def _placeholder(
    color: tuple,
    label: str,
    path: Path,
) -> None:
    """
    Generate a placeholder PNG image for sample equipment.

    Args:
        color: RGB background color.
        label: Equipment name displayed on the image.
        path: Destination path for the generated image.

    Complexity:
        O(1) for a fixed-size image.
    """
    image = Image.new("RGB", (320, 240), color)
    draw = ImageDraw.Draw(image)

    draw.rectangle(
        [10, 10, 309, 229],
        outline=(255, 255, 255),
        width=3,
    )

    draw.text(
        (24, 110),
        label,
        fill=(255, 255, 255),
    )

    image.save(path, "PNG")


def bootstrap(paths: Paths) -> bool:
    """
    Initialize the application and seed sample data on first run.

    Creates the required application directories and database.
    If the database does not exist, creates default accounts
    and inserts sample inventory records.

    Args:
        paths: Application storage paths.

    Returns:
        bool: True if sample data was seeded; otherwise False.

    Complexity:
        O(n), where n is the number of sample inventory records,
        excluding image processing and database I/O.
    """
    first_run = not paths.db.exists()

    paths.ensure()

    db = Database(paths.db)
    seeded = False

    try:
        if not first_run:
            return seeded

        auth = AuthService(db)

        # Create the default application accounts.
        auth.create_user(
            "admin",
            "Admin@123",
            "System Administrator",
            "ADM-001",
            "Admin",
        )

        auth.create_user(
            "student1",
            "Student@123",
            "Juan Dela Cruz",
            "2024-0001",
            "Student",
        )

        auth.create_user(
            "faculty1",
            "Faculty@123",
            "Prof. Maria Santos",
            "FAC-100",
            "Faculty",
        )

        # Initialize the inventory service.
        service = InventoryService(db, paths)

        admin = User(
            1,
            "admin",
            "System Administrator",
            "ADM-001",
            "Admin",
        )

        # Generate temporary placeholder images and seed items.
        with tempfile.TemporaryDirectory() as temp_dir:
            for (
                name,
                category,
                manufacturer,
                model,
                serial_no,
                quantity,
                condition,
                location,
                color,
            ) in SAMPLES:

                image_path = Path(temp_dir) / (
                    f"{serial_no}.png"
                )

                _placeholder(
                    color,
                    name,
                    image_path,
                )

                service.add_item(
                    admin,
                    name,
                    category,
                    manufacturer,
                    model,
                    serial_no,
                    str(quantity),
                    condition,
                    location,
                    "2024-01-15",
                    str(image_path),
                )

        seeded = True

        log.info(
            "FIRST_RUN seeded %d sample items",
            len(SAMPLES),
        )

    except Exception:
        log.exception("BOOTSTRAP_FAILED")
        raise

    finally:
        db.close()

    return seeded

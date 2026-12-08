"""Resolve every runtime path from the app data directory (never Program Files)."""
import os
from pathlib import Path
from typing import Optional


def data_dir() -> Path:
    """%LOCALAPPDATA%\\EngInventory (falls back to ~/.local/share on non-Windows)."""
    base = os.environ.get("LOCALAPPDATA") or os.path.join(Path.home(), ".local", "share")
    override = os.environ.get("ENGINVENTORY_HOME")
    return Path(override) if override else Path(base) / "EngInventory"


class Paths:
    """All runtime locations, derived from the app data directory."""

    def __init__(self, root: Optional[Path] = None) -> None:
        """Resolve every path from root (default: data_dir()). O(1)."""
        self.root = Path(root) if root else data_dir()
        self.db = self.root / "inventory.db"
        self.images = self.root / "images"
        self.thumbs = self.root / "thumbnails"
        self.backups = self.root / "backups"
        self.logs = self.root / "logs"
        self.log_file = self.logs / "app.log"

    def ensure(self) -> None:
        """Create the data folders if missing. O(1)."""
        for d in (self.root, self.images, self.thumbs, self.backups, self.logs):
            d.mkdir(parents=True, exist_ok=True)

"""Image validation, storage ({ItemID}_{random8}.{ext}) and thumbnails (Pillow)."""
import logging
import secrets
import shutil
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps

from src.app_paths import Paths
from src.models.models import ValidationError

log = logging.getLogger("images")
MAX_BYTES = 2 * 1024 * 1024
THUMB = (96, 96)


class ImageService:
    """Validates, stores and thumbnails item photos under the app data folder."""

    def __init__(self, paths: Paths) -> None:
        self.paths = paths

    @staticmethod
    def validate(src: str) -> None:
        """Raise ValidationError unless src is a JPG/PNG <= 2 MB. O(1) + header check."""
        p = Path(src)
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            raise ValidationError("Image must be a JPG or PNG file.")
        if not p.is_file():
            raise ValidationError("Image file not found.")
        if p.stat().st_size > MAX_BYTES:
            raise ValidationError("Image must be 2 MB or smaller.")
        try:
            with Image.open(p) as im:
                im.verify()
        except Exception:
            raise ValidationError("The selected file is not a valid image.")

    def store(self, item_id: int, src: str) -> str:
        """Copy into images/, make a thumbnail, return the stored filename. O(image size)."""
        self.validate(src)
        ext = Path(src).suffix.lower()
        name = "%d_%s%s" % (item_id, secrets.token_hex(4), ext)
        shutil.copyfile(src, self.paths.images / name)
        try:
            self._thumbnail(name)
        except Exception:
            self.delete(name)  # never leave an orphan file behind
            raise ValidationError("Could not create a thumbnail for this image.")
        log.info("IMAGE_STORED %s", name)
        return name

    def _thumbnail(self, name: str) -> None:
        """Write a 96x96 thumbnail for images/name. O(image size)."""
        with Image.open(self.paths.images / name) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")  # honour phone-photo rotation
            im.thumbnail(THUMB)
            im.save(self.paths.thumbs / name, "PNG" if name.endswith(".png") else "JPEG")

    def rebuild_thumbnails(self) -> None:
        """Regenerate every thumbnail from images/. O(n * image size)."""
        for f in self.paths.images.iterdir():
            if f.is_file():
                self._thumbnail(f.name)

    def delete(self, name: Optional[str]) -> None:
        """Remove an image and its thumbnail if present. O(1)."""
        if not name:
            return
        for d in (self.paths.images, self.paths.thumbs):
            try:
                (d / name).unlink()
            except FileNotFoundError:
                pass
        log.info("IMAGE_DELETED %s", name)

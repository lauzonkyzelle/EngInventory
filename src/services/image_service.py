"""Image validation, storage and thumbnail generation using Pillow."""

import logging
import secrets
import shutil
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps, UnidentifiedImageError

from src.app_paths import Paths
from src.models.models import ValidationError

log = logging.getLogger("images")

MAX_BYTES = 2 * 1024 * 1024
THUMB = (96, 96)

ALLOWED_EXTENSIONS = (".jpg", ".jpeg", ".png")
ALLOWED_FORMATS = ("JPEG", "PNG")


class ImageService:
    """Validates, stores and thumbnails item photos under the app data folder."""

    def __init__(self, paths: Paths) -> None:
        """Initialize the image service with application paths."""
        self.paths = paths

    @staticmethod
    def validate(src: str) -> None:
        """
        Validate an image file's extension, size, and actual format.

        Raises:
            ValidationError: If the image is invalid or unsupported.

        Complexity:
            O(1) for metadata checks, plus image verification time.
        """
        image_path = Path(src)

        if image_path.suffix.lower() not in ALLOWED_EXTENSIONS:
            raise ValidationError(
                "Image must be a JPG or PNG file."
            )

        if not image_path.is_file():
            raise ValidationError("Image file not found.")

        if image_path.stat().st_size > MAX_BYTES:
            raise ValidationError(
                "Image must be 2 MB or smaller."
            )

        try:
            with Image.open(image_path) as image:
                if image.format not in ALLOWED_FORMATS:
                    raise ValidationError(
                        "Image content must be JPEG or PNG."
                    )

                image.verify()

        except ValidationError:
            raise
        except (
            UnidentifiedImageError,
            OSError,
            SyntaxError,
            ValueError,
        ) as error:
            raise ValidationError(
                "The selected file is not a valid image."
            ) from error

    def store(self, item_id: int, src: str) -> str:
        """
        Copy an image into the local images folder and generate a thumbnail.

        Returns:
            str: The generated image filename.

        Raises:
            ValidationError: If validation or image storage fails.

        Complexity:
            O(s), where s is the image file size.
        """
        self.validate(src)

        extension = Path(src).suffix.lower()
        filename = (
            f"{item_id}_{secrets.token_hex(4)}{extension}"
        )

        image_path = self.paths.images / filename

        self.paths.images.mkdir(parents=True, exist_ok=True)
        self.paths.thumbs.mkdir(parents=True, exist_ok=True)

        try:
            shutil.copyfile(src, image_path)
            self._thumbnail(filename)

        except (OSError, ValueError) as error:
            self.delete(filename)

            raise ValidationError(
                "Could not store the selected image."
            ) from error

        log.info("IMAGE_STORED %s", filename)

        return filename

    def _thumbnail(self, name: str) -> None:
        """
        Generate a thumbnail while preserving the image orientation.

        Complexity:
            O(s), where s is the image processing workload.
        """
        source_path = self.paths.images / name
        thumbnail_path = self.paths.thumbs / name

        with Image.open(source_path) as image:
            image = ImageOps.exif_transpose(image)
            image = image.convert("RGB")
            image.thumbnail(THUMB)

            image_format = (
                "PNG"
                if Path(name).suffix.lower() == ".png"
                else "JPEG"
            )

            image.save(thumbnail_path, image_format)

    def rebuild_thumbnails(self) -> None:
        """
        Regenerate thumbnails for all stored images.

        Complexity:
            O(n * s), where n is the number of images and s is
            the average image processing workload.
        """
        self.paths.thumbs.mkdir(parents=True, exist_ok=True)

        for image_path in self.paths.images.iterdir():
            if image_path.is_file():
                self._thumbnail(image_path.name)

    def delete(self, name: Optional[str]) -> None:
        """
        Remove an image and its corresponding thumbnail.

        Args:
            name: The stored image filename.

        Complexity:
            O(1) filesystem operations, excluding storage overhead.
        """
        if not name:
            return

        filename = Path(name)

        if (
            filename.name != name
            or name in (".", "..")
        ):
            raise ValueError("Invalid image filename.")

        for directory in (
            self.paths.images,
            self.paths.thumbs,
        ):
            file_path = directory / name

            try:
                file_path.unlink()
            except FileNotFoundError:
                pass

        log.info("IMAGE_DELETED %s", name)
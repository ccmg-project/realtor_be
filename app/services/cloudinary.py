"""Cloudinary service integration for uploading images."""
from __future__ import annotations

import cloudinary
import cloudinary.uploader
from fastapi import Depends, UploadFile

from app.core.config import settings
from app.core.logger import logger


class CloudinaryService:
    """Service to interact with Cloudinary API."""

    def __init__(self) -> None:
        cloudinary.config(
            cloud_name=settings.cloudinary_cloud_name,
            api_key=settings.cloudinary_api_key,
            api_secret=settings.cloudinary_api_secret,
            secure=True,
        )

    def upload_image(self, file: UploadFile, folder: str = "listings") -> str:
        """Uploads a single image file to Cloudinary and returns the secure URL."""
        logger.info(
            "[CloudinaryService] Uploading file %s to folder '%s'",
            file.filename,
            folder,
        )
        # file.file is the file-like object (SpooledTemporaryFile) that Cloudinary uploader accepts
        result = cloudinary.uploader.upload(file.file, folder=folder)
        secure_url = result.get("secure_url")
        if not secure_url:
            raise ValueError("Failed to retrieve secure URL from Cloudinary upload response")
        logger.info(
            "[CloudinaryService] Upload completed. Secure URL: %s", secure_url
        )
        return secure_url

    def upload_images(self, files: list[UploadFile], folder: str = "listings") -> list[str]:
        """Uploads multiple images to Cloudinary and returns list of secure URLs."""
        urls: list[str] = []
        for file in files:
            # Skip empty files
            if not file or not file.filename:
                continue
            url = self.upload_image(file, folder=folder)
            urls.append(url)
        return urls


def get_cloudinary_service() -> CloudinaryService:
    """FastAPI dependency provider for CloudinaryService."""
    return CloudinaryService()

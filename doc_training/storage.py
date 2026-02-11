from __future__ import annotations

"""
Azure Blob Storage helpers for uploading training data and generating SAS URLs.

These functions are written to be reusable across projects. All configuration
is provided via `StorageConfig`, so there is no dependency on global
environment variables.
"""

import datetime
import os
from pathlib import Path

from azure.storage.blob import (
    BlobServiceClient,
    ContentSettings,
    ContainerSasPermissions,
    generate_container_sas,
)
from loguru import logger

from .config import StorageConfig

SUPPORTED_EXTENSIONS = (
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".bmp",
    ".ocr.json",
)

CONTENT_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".tif": "image/tiff",
    ".tiff": "image/tiff",
    ".bmp": "image/bmp",
    ".ocr.json": "application/json",
}


def _content_type_for_file(file_path: str) -> str:
    ext = os.path.splitext(file_path)[1].lower()
    return CONTENT_TYPES.get(ext, "application/octet-stream")


def upload_training_data(
    storage_config: StorageConfig,
    local_data_folder: str | Path,
    create_container: bool = True,
) -> None:
    """
    Upload files from `local_data_folder` to Azure Blob Storage.

    - Preserves subfolder structure in blob names.
    - Only uploads files with supported extensions.
    """
    local_data_folder = Path(local_data_folder)
    logger.info(
        "Uploading training data from folder: {} to container: {}",
        local_data_folder,
        storage_config.container_name,
    )
    if not local_data_folder.exists():
        logger.error("Local folder does not exist: {}", local_data_folder)
        raise FileNotFoundError(f"Local folder does not exist: {local_data_folder}")

    blob_service_client = BlobServiceClient.from_connection_string(
        storage_config.connection_string
    )
    container_client = blob_service_client.get_container_client(
        storage_config.container_name
    )

    if create_container:
        try:
            container_client.create_container()
            logger.info("Created container: {}", storage_config.container_name)
        except Exception as exc:  # noqa: BLE001
            if "ContainerAlreadyExists" in str(exc):
                logger.debug("Container already exists: {}", storage_config.container_name)
            else:
                logger.exception("Failed to create container: {}", storage_config.container_name)
                raise

    for root, _dirs, files in os.walk(local_data_folder):
        for file in files:
            if not file.lower().endswith(SUPPORTED_EXTENSIONS):
                continue

            file_path = Path(root) / file
            rel_path = file_path.relative_to(local_data_folder)
            blob_name = rel_path.as_posix()

            content_type = _content_type_for_file(file)
            logger.info("Uploading blob: {}", blob_name)
            with open(file_path, "rb") as data:
                container_client.upload_blob(
                    name=blob_name,
                    data=data,
                    overwrite=True,
                    content_settings=ContentSettings(content_type=content_type),
                )


def get_container_sas_url(
    storage_config: StorageConfig,
    expiry_hours: int = 24,
) -> str:
    """
    Generate a container-level SAS URL for the configured container.

    The URL can be passed directly to Azure Document Intelligence as the
    training data source.
    """
    logger.info(
        "Generating SAS URL for container: {} (expiry_hours={})",
        storage_config.container_name,
        expiry_hours,
    )
    blob_service_client = BlobServiceClient.from_connection_string(
        storage_config.connection_string
    )
    container_client = blob_service_client.get_container_client(
        storage_config.container_name
    )

    account_key = blob_service_client.credential.account_key
    sas_token = generate_container_sas(
        account_name=container_client.account_name,
        container_name=container_client.container_name,
        account_key=account_key,
        permission=ContainerSasPermissions(read=True, list=True),
        expiry=datetime.datetime.utcnow() + datetime.timedelta(hours=expiry_hours),
    )

    # Truncate token in logs to avoid leaking secrets.
    logger.debug(
        "SAS token generated (first 10 chars): {}...",
        str(sas_token)[:10],
    )

    return f"{container_client.url}?{sas_token}"


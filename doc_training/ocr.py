from __future__ import annotations

"""
Helpers for generating sidecar OCR JSON files using Azure Document Intelligence.

For each supported document in a local folder, this module creates
`<filename>.ocr.json` next to the original file, containing the raw response
from the `prebuilt-layout` model.
"""

import os
from pathlib import Path

from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential
from loguru import logger

from .config import DocumentIntelligenceConfig

SUPPORTED_EXTENSIONS = (
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".bmp",
)


def _save_raw_layout_response(ocr_path: Path, raw_response) -> None:
    body_bytes = raw_response.http_response.body()
    with open(ocr_path, "wb") as handle:
        handle.write(body_bytes)


def generate_ocr_json_files(
    di_config: DocumentIntelligenceConfig,
    local_data_folder: str | Path,
) -> None:
    """
    Generate `<filename>.ocr.json` next to each supported file in `local_data_folder`.

    - Uses the `prebuilt-layout` model.
    - Skips files that already have a corresponding `.ocr.json`.
    """
    local_data_folder = Path(local_data_folder)
    logger.info("Starting OCR JSON generation in folder: {}", local_data_folder)
    if not local_data_folder.exists():
        logger.error("Local folder does not exist: {}", local_data_folder)
        raise FileNotFoundError(f"Local folder does not exist: {local_data_folder}")

    client = DocumentIntelligenceClient(
        endpoint=di_config.endpoint,
        credential=AzureKeyCredential(di_config.api_key),
    )

    for root, _dirs, files in os.walk(local_data_folder):
        for file in files:
            if not file.lower().endswith(SUPPORTED_EXTENSIONS):
                continue

            file_path = Path(root) / file
            ocr_path = file_path.with_suffix(file_path.suffix + ".ocr.json")

            if ocr_path.exists():
                logger.debug("Skip existing OCR JSON: {}", ocr_path)
                continue

            logger.info("Generating OCR JSON for file: {}", file_path)
            try:
                with open(file_path, "rb") as handle:
                    poller = client.begin_analyze_document(
                        "prebuilt-layout",
                        handle,
                        content_type="application/octet-stream",
                        cls=lambda raw_response, *_: _save_raw_layout_response(
                            ocr_path, raw_response
                        ),
                    )
                    poller.result()
                logger.info("Created OCR JSON: {}", ocr_path)
            except Exception as exc:  # noqa: BLE001
                logger.exception(
                    "Failed to generate OCR JSON for file: {}", file_path
                )
                raise


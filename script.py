from __future__ import annotations

"""
Entry script: prepare training data (OCR + upload) and build a custom
Azure Document Intelligence classifier.

Config is loaded via environment variables / .env file, and the local data
folder / classifier id / dotenv path can be overridden via CLI args.
"""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from loguru import logger

from doc_training import (
    TrainingConfig,
    build_classifier,
    generate_ocr_json_files,
    upload_training_data,
)


def main() -> int:
    # Load default .env (if present). All settings can be overridden via process env.
    load_dotenv()

    default_data_folder = Path(os.getenv("TRAINING_DATA_FOLDER", "data"))
    default_classifier_id = os.getenv("CLASSIFIER_ID") or None

    parser = argparse.ArgumentParser(
        description=(
            "Generate OCR JSON sidecar files, upload training data to Azure Blob "
            "Storage, and build an Azure Document Intelligence custom classifier."
        )
    )
    parser.add_argument(
        "data_folder",
        type=Path,
        nargs="?",
        default=default_data_folder,
        help="Local folder with subfolders per document type (default: env TRAINING_DATA_FOLDER or 'data')",
    )
    parser.add_argument(
        "--classifier-id",
        type=str,
        default=default_classifier_id,
        help="Classifier ID (default: env CLASSIFIER_ID or auto-generated)",
    )
    args = parser.parse_args()

    try:
        logger.info("Loading training configuration from environment")
        cfg = TrainingConfig.from_env(data_folder=args.data_folder)
    except ValueError as exc:
        logger.error("Config error: {}", exc)
        return 1

    logger.info("Using local data folder: {}", cfg.local_data_folder)

    # Step 1: generate OCR sidecar JSON files (prebuilt-layout) locally
    logger.info("Step 1/3: Generating OCR JSON sidecar files")
    try:
        generate_ocr_json_files(cfg.document_intelligence, cfg.local_data_folder)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to generate OCR JSON files: {}", exc)
        return 1

    # Step 2: upload training data (including OCR JSON) to Blob Storage
    logger.info("Step 2/3: Uploading training data to Blob Storage")
    try:
        upload_training_data(cfg.storage, cfg.local_data_folder)
    except Exception as exc:  # noqa: BLE001
        logger.exception("Failed to upload training data: {}", exc)
        return 1

    # Step 3: build classifier from blobs + OCR JSON
    logger.info("Step 3/3: Building classifier in Azure Document Intelligence")
    try:
        classifier_id = build_classifier(
            cfg,
            classifier_id=args.classifier_id,
        )
        logger.success("Classifier built successfully. id={}", classifier_id)
        return 0
    except (FileNotFoundError, ValueError) as exc:
        logger.error("{}", exc)
        return 1
    except Exception as exc:  # noqa: BLE001
        logger.exception("Build failed: {}", exc)
        return 1


def _run() -> None:
    sys.exit(main())


if __name__ == "__main__":
    _run()
 
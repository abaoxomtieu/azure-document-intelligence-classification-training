from __future__ import annotations

"""
High-level helpers for building Azure Document Intelligence classifiers.

These functions operate on explicit configuration objects instead of reading
global environment variables, making them easier to reuse and test.
"""

import datetime
from pathlib import Path
from typing import Optional

from azure.ai.documentintelligence import (
    DocumentIntelligenceAdministrationClient,
)
from azure.ai.documentintelligence.models import (
    AzureBlobContentSource,
    BuildDocumentClassifierRequest,
    ClassifierDocumentTypeDetails,
)
from azure.core.credentials import AzureKeyCredential
from loguru import logger

from .config import DocumentIntelligenceConfig, TrainingConfig
from .storage import get_container_sas_url


def _build_admin_client(di_config: DocumentIntelligenceConfig) -> DocumentIntelligenceAdministrationClient:
    return DocumentIntelligenceAdministrationClient(
        endpoint=di_config.endpoint,
        credential=AzureKeyCredential(di_config.api_key),
    )


def discover_document_types(local_data_folder: Path) -> list[str]:
    """
    Discover document types from immediate subdirectories of `local_data_folder`.

    Only non-hidden subdirectories are considered (names not starting with '.').
    """
    logger.info("Discovering document types in folder: {}", local_data_folder)
    if not local_data_folder.exists():
        logger.error("Training folder not found: {}", local_data_folder)
        raise FileNotFoundError(f"Folder not found: {local_data_folder}")

    doc_types = [
        entry.name
        for entry in local_data_folder.iterdir()
        if entry.is_dir() and not entry.name.startswith(".")
    ]
    logger.info("Found document types: {}", doc_types)
    return doc_types


def build_classifier(
    config: TrainingConfig,
    classifier_id: Optional[str] = None,
    description: str = "Classifier built via Python SDK",
    allow_overwrite: bool = True,
) -> str:
    """
    Build an Azure Document Intelligence classifier.

    - Discovers document types from subfolders in `config.local_data_folder`.
    - Uses the configured storage container + SAS as the data source.
    - Returns the created classifier ID.
    """
    local_data_folder = config.local_data_folder
    doc_types = discover_document_types(local_data_folder)

    if len(doc_types) < 2:
        logger.error(
            "Classifier requires at least 2 document types; found {} in {}",
            len(doc_types),
            local_data_folder,
        )
        raise ValueError(
            f"Classifier requires at least 2 document types; found {len(doc_types)} in {local_data_folder}"
        )

    if classifier_id is None:
        classifier_id = f"custom-classifier-{datetime.datetime.now().strftime('%Y%m%d%H%M%S')}"

    logger.info("Starting classifier build. id={}, doc_types={}", classifier_id, doc_types)
    admin_client = _build_admin_client(config.document_intelligence)

    container_sas_url = get_container_sas_url(config.storage)

    doc_type_details: dict[str, ClassifierDocumentTypeDetails] = {}
    for dtype in doc_types:
        doc_type_details[dtype] = ClassifierDocumentTypeDetails(
            azure_blob_source=AzureBlobContentSource(
                container_url=container_sas_url,
                prefix=f"{dtype}/",
            )
        )

    request = BuildDocumentClassifierRequest(
        classifier_id=classifier_id,
        doc_types=doc_type_details,
        description=description,
        allow_overwrite=allow_overwrite,
    )

    logger.debug("BuildDocumentClassifierRequest created: {}", request)
    poller = admin_client.begin_build_classifier(request)
    result = poller.result()
    logger.info("Classifier built successfully. id={}", result.classifier_id)
    return result.classifier_id


"""
doc_training: helpers for preparing training data and building
Azure Document Intelligence custom classifiers.

Typical usage in another project:

    from doc_training import (
        TrainingConfig,
        generate_ocr_json_files,
        upload_training_data,
        build_classifier,
    )

    cfg = TrainingConfig.from_env()
    generate_ocr_json_files(cfg.document_intelligence, cfg.local_data_folder)
    upload_training_data(cfg.storage, cfg.local_data_folder)
    classifier_id = build_classifier(cfg)
"""

from .config import (
    DocumentIntelligenceConfig,
    StorageConfig,
    TrainingConfig,
)
from .ocr import generate_ocr_json_files
from .storage import upload_training_data, get_container_sas_url
from .classifier import build_classifier, discover_document_types

__all__ = [
    "DocumentIntelligenceConfig",
    "StorageConfig",
    "TrainingConfig",
    "generate_ocr_json_files",
    "upload_training_data",
    "get_container_sas_url",
    "build_classifier",
    "discover_document_types",
]


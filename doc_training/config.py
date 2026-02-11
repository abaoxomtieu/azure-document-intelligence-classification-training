from __future__ import annotations

"""
Configuration objects for Azure Document Intelligence training utilities.

This module is independent from environment variables at import time and can be
reused from other projects. Use the `from_env` helpers in production or
construct the dataclasses directly in tests.
"""

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

try:
    # Optional dependency; callers can omit python-dotenv if they don't need it.
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - fallback when dotenv is not installed
    def load_dotenv(*args, **kwargs):  # type: ignore[override]
        return False


@dataclass(frozen=True)
class DocumentIntelligenceConfig:
    """Credentials and settings for Azure Document Intelligence."""

    endpoint: str
    api_key: str

    @classmethod
    def from_env(
        cls,
        endpoint_var: str = "DOCUMENT_INTELLIGENCE_ENDPOINT",
        api_key_var: str = "DOCUMENT_INTELLIGENCE_API_KEY",
        dotenv_path: Optional[str | Path] = None,
    ) -> "DocumentIntelligenceConfig":
        """
        Load configuration from environment variables.

        Optionally load from a `.env` file if `dotenv_path` is provided or if
        python-dotenv is installed and no explicit path is given.
        """
        if dotenv_path is not None:
            load_dotenv(dotenv_path)
        else:
            load_dotenv()

        endpoint = os.getenv(endpoint_var)
        api_key = os.getenv(api_key_var)
        if not endpoint or not api_key:
            raise ValueError(
                f"Missing env vars: set {endpoint_var} and {api_key_var}"
            )
        return cls(endpoint=endpoint.strip(), api_key=api_key.strip())


@dataclass(frozen=True)
class StorageConfig:
    """Credentials and settings for Azure Blob Storage (training data)."""

    connection_string: str
    container_name: str = "training-data"

    @classmethod
    def from_env(
        cls,
        conn_var: str = "STORAGE_CONNECTION_STRING",
        container_var: str = "STORAGE_CONTAINER_NAME",
        default_container: str = "training-data",
        dotenv_path: Optional[str | Path] = None,
    ) -> "StorageConfig":
        """
        Load configuration from environment variables.

        - `STORAGE_CONNECTION_STRING` is required.
        - `STORAGE_CONTAINER_NAME` is optional (defaults to "training-data").
        """
        if dotenv_path is not None:
            load_dotenv(dotenv_path)
        else:
            load_dotenv()

        conn = os.getenv(conn_var)
        if not conn:
            raise ValueError(f"Missing env var: {conn_var}")

        container = os.getenv(container_var, default_container)
        return cls(
            connection_string=conn.strip(),
            container_name=container.strip(),
        )


@dataclass(frozen=True)
class TrainingConfig:
    """
    Aggregated configuration for a training job, including:

    - Document Intelligence credentials
    - Storage credentials
    - Local training data folder
    """

    document_intelligence: DocumentIntelligenceConfig
    storage: StorageConfig
    local_data_folder: Path

    @classmethod
    def from_env(
        cls,
        data_folder: str | Path = "data",
        dotenv_path: Optional[str | Path] = None,
    ) -> "TrainingConfig":
        """Convenience helper that loads all configuration from environment."""
        di_cfg = DocumentIntelligenceConfig.from_env(dotenv_path=dotenv_path)
        storage_cfg = StorageConfig.from_env(dotenv_path=dotenv_path)
        return cls(
            document_intelligence=di_cfg,
            storage=storage_cfg,
            local_data_folder=Path(data_folder),
        )


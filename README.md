# Azure AI Document Intelligence – Training Helper (`test` package)

This folder contains a small, reusable helper package and CLI for training an **Azure AI Document Intelligence custom classifier** from local data.  
It handles:

- Generating OCR sidecar JSON files (using `prebuilt-layout`).
- Uploading training data to Azure Blob Storage.
- Building a custom classifier that uses your blob container as the training source.

All configuration is done via a `.env` file, so the same code can be reused across projects.

## Prerequisites

1. **Python 3.8+**
2. **Azure resources**:
   - Azure AI Document Intelligence resource (Standard tier recommended for custom models).
   - Azure Storage Account (General Purpose v2).
3. **Network / access**:
   - Ensure the Storage Account allows access from your environment (public network or correctly configured private/VNet).

## Installation

From this `test` folder:

```bash
pip install -r requirements.txt
```

## Environment configuration (`.env`)

Create a `.env` file next to this README based on `.env.example`:

```env
DOCUMENT_INTELLIGENCE_ENDPOINT="https://<your-resource>.cognitiveservices.azure.com"
DOCUMENT_INTELLIGENCE_API_KEY="<your-doc-intel-key>"

STORAGE_CONNECTION_STRING="<your-storage-connection-string>"
STORAGE_CONTAINER_NAME="training-data"

# Optional – defaults shown
TRAINING_DATA_FOLDER="data"
CLASSIFIER_ID="your-classifier-id-optional"
```

Notes:

- `TRAINING_DATA_FOLDER` defaults to `data` if not set.
- `CLASSIFIER_ID` is optional; if omitted, the script will auto-generate an ID.
- `.env` is **ignored by git** (see `.gitignore`) and should not be committed.

## Data layout

Organize your training documents under `TRAINING_DATA_FOLDER` (default: `data/`).  
Each subfolder name is treated as a document type / class:

```text
data/
├── contract/       # labeled as "contract"
│   ├── contract_1.pdf
│   └── contract_2.pdf
├── invoice/        # labeled as "invoice"
│   ├── invoice_1.pdf
│   └── ...
└── <other-type>/   # add more document types as needed
```

Azure Document Intelligence generally requires at least **2 document types** and **a few samples per type** for a classifier to be useful.

## CLI usage (`script.py`)

The main entry point is `script.py`:

```bash
python script.py [data_folder] [--classifier-id CLASSIFIER_ID]
```

- `data_folder` (positional, optional):
  - Defaults to the value from `TRAINING_DATA_FOLDER` in `.env`, or `"data"` if not set.
- `--classifier-id` (optional):
  - Overrides `CLASSIFIER_ID` from `.env`.
  - If neither CLI arg nor env var is provided, an ID is auto-generated.

The script executes three steps:

1. Generate OCR JSON sidecar files (`*.ocr.json`) for each supported document.
2. Upload all training files (including OCR JSON) to the configured blob container.
3. Build a custom classifier in Azure AI Document Intelligence and log the resulting classifier ID.

Logging is handled via **loguru**, so you will see detailed progress and error messages in the console.

## Python package (`doc_training`)

The reusable code lives in the `doc_training` package:

- `doc_training.config`:
  - `DocumentIntelligenceConfig`, `StorageConfig`, `TrainingConfig` (with `from_env`).
- `doc_training.ocr`:
  - `generate_ocr_json_files(di_config, local_data_folder)`.
- `doc_training.storage`:
  - `upload_training_data(storage_config, local_data_folder, create_container=True)`.
  - `get_container_sas_url(storage_config, expiry_hours=24)`.
- `doc_training.classifier`:
  - `discover_document_types(local_data_folder)`.
  - `build_classifier(training_config, classifier_id=None, ...)`.

You can import these helpers from other projects to integrate training into your own pipelines without copying the CLI script.

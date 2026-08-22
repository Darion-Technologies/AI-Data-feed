# Universal Lossless PDF to Excel/CSV & AI-Ready Dataset Converter

A high-performance Python engine designed to extract **100% of data** from any PDF document (native digital, scanned/image, complex multi-line tables, forms, key-values, and unstructured text) into **Excel (.xlsx)**, **CSV**, **Parquet**, and **AI-Ready Datasets** (**RAG JSONL**, **Instruction Tuning JSONL**, **Knowledge Graph JSON**).

---

## Key Features

1. **Zero Data Loss Guarantee**:
   - **Dual-Engine Precision**: Combines `pdfplumber` (Lattice & Stream table strategies) and `PyMuPDF` (layout hierarchy, fonts, bounding boxes) with `pytesseract` OCR fallback for scanned pages.
   - **Full Content Capture**: Tables, headings, paragraphs, lists, forms, and key-value entities are mapped without dropping unformatted content.
   - **Multi-Page Table Stitching**: Automatically detects continuous tables across page breaks with matching column schemas.

2. **Tabular Exports**:
   - **Multi-sheet Excel (`.xlsx`)**: Summary sheet with document metadata, separate sheets per table with styled headers and auto-adjusted columns, key-values catalog, and full text blocks sheet.
   - **CSV Files (`.csv`)**: Individual CSV per table, consolidated key-values CSV, and document text CSV.
   - **Parquet (`.parquet`)**: High-performance columnar storage for fast ingestion into Polars, Pandas, BigQuery, and ML pipelines.

3. **AI-Ready Dataset Pipeline**:
   - **RAG & Vector Search (`dataset_rag_chunks.jsonl`)**: Atomic semantic chunks with GitHub Flavored Markdown table formatting, bounding boxes, page indices, token count estimates, and metadata for vector databases (Chroma, Pinecone, Qdrant, Weaviate).
   - **LLM Fine-Tuning (`dataset_instruction_tuning.jsonl`)**: Auto-generated QA pairs in both Alpaca (`instruction`, `input`, `output`) and OpenAI ChatML (`messages`) formats.
   - **Knowledge Graph (`dataset_knowledge_graph.json`)**: Graph representation connecting documents, pages, tables, and entity attributes.
   - **Tabular AI Summary (`dataset_tables_ai_summary.json`)**: Schema definitions, inferred data types, and records.

---

## Installation

```bash
# 1. Clone or navigate to the directory
cd "ai data feed"

# 2. Set up virtual environment and install dependencies
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

---

## Quick Start (Web UI & CLI)

### 1. Launch the Interactive Web UI
```bash
./run_ui.sh
# Or directly:
.venv/bin/streamlit run app.py
```
Open your browser at `http://localhost:8501` to drag-and-drop PDFs, explore extracted tables interactively, inspect AI RAG chunks & LLM fine-tuning datasets, and download complete bundles.

### 2. Convert via CLI
```bash
python main.py sample_financial_report.pdf --output-dir ./output --format all
```

### 3. Convert a Folder of PDFs
```bash
python main.py /path/to/pdf_folder --output-dir ./output --format all
```

### 3. CLI Options
```text
usage: main.py [-h] [--output-dir OUTPUT_DIR] [--format {excel,csv,parquet,ai,all}]
               [--no-ocr] [--no-stitch] [--no-borderless]
               pdf_input

positional arguments:
  pdf_input             Path to input PDF file or folder containing PDFs

options:
  -h, --help            show this help message and exit
  --output-dir, -o      Directory to save exported files (default: ./output)
  --format, -f          Export format: excel | csv | parquet | ai | all (default: all)
  --no-ocr              Disable OCR fallback for scanned pages
  --no-stitch           Disable stitching of multi-page continuation tables
  --no-borderless       Disable borderless/stream table detection
```

---

## Python API Usage

You can seamlessly import and use the converter inside your existing Python applications:

```python
from main import convert_pdf

results = convert_pdf(
    pdf_path="document.pdf",
    output_dir="./converted_output",
    export_format="all",
    enable_ocr=True,
    stitch_tables=True
)

print(f"Pages: {results['num_pages']}")
print(f"Tables Found: {results['tables_count']}")
print(f"Excel File: {results['exported_files']['excel']}")
print(f"RAG JSONL: {results['exported_files']['ai_datasets']['rag_jsonl']}")
```

---

## How AI Utilizes the Generated Datasets

### 1. Ingesting into RAG / Vector Databases (LangChain, LlamaIndex, Haystack)
```python
import json

with open("output/sample/ai_dataset/dataset_rag_chunks.jsonl", "r") as f:
    chunks = [json.loads(line) for line in f]

for chunk in chunks:
    content = chunk["content"]
    metadata = chunk["metadata"]
    # Add to vector store (e.g. Pinecone, ChromaDB)
    # vector_db.add(documents=[content], metadatas=[metadata], ids=[chunk["chunk_id"]])
```

### 2. Fine-Tuning LLMs (Unsloth, Axolotl, OpenAI Fine-Tuning)
The `dataset_instruction_tuning.jsonl` file is pre-formatted with `messages` compatible directly with OpenAI fine-tuning and standard OSS LLM training frameworks:
```json
{
  "messages": [
    {"role": "system", "content": "You are an expert tabular data reasoning AI."},
    {"role": "user", "content": "Provide the contents and schema of table_p1_1 from page 1."},
    {"role": "assistant", "content": "| Quarter | Cloud AI Revenue | ..."}
  ]
}
```

### 3. Direct Analytics in Pandas / Polars / BigQuery
```python
import polars as pl

# Load high-speed Parquet tables
df = pl.read_parquet("output/sample/parquet/table_p1_1.parquet")
print(df.head())
```

---

## Testing & Verification

Run the automated test suite to verify table extraction, format conversion, and zero loss integrity:

```bash
python tests/test_pipeline.py
```

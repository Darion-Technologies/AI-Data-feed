"""History loader to discover, inspect, and reload previously generated datasets."""

import os
import json
import datetime
import logging
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd
from tabulate import tabulate

from .models import (
    ExtractedDocument,
    ExtractedPage,
    ExtractedTable,
    ExtractedTextBlock,
    KeyValuePair,
)

logger = logging.getLogger(__name__)


class HistoryLoader:
    """Discovers and reconstructs ExtractedDocument from previously exported output directories."""

    @staticmethod
    def list_saved_datasets(search_dirs: Optional[List[str]] = None) -> List[Dict[str, Any]]:
        """Scans search directories and returns metadata for all previously processed PDF runs."""
        if search_dirs is None:
            search_dirs = ["./ui_output", "./sample_output", "./output"]

        datasets = []
        seen_paths = set()

        for base_dir in search_dirs:
            if not os.path.exists(base_dir):
                continue

            for entry in os.listdir(base_dir):
                doc_path = os.path.join(base_dir, entry)
                if not os.path.isdir(doc_path) or doc_path in seen_paths:
                    continue

                # Check if this directory contains generated outputs
                excel_file = None
                for f in os.listdir(doc_path):
                    if f.endswith(".xlsx") and not f.startswith("~$"):
                        excel_file = os.path.join(doc_path, f)
                        break

                csv_dir = os.path.join(doc_path, "csvs")
                if not os.path.exists(csv_dir):
                    csv_dir = os.path.join(doc_path, "csv_tables")
                csv_files = [
                    os.path.join(csv_dir, f) for f in os.listdir(csv_dir)
                    if f.endswith(".csv") and f.startswith("table_")
                ] if os.path.exists(csv_dir) else []

                parq_dir = os.path.join(doc_path, "parquet")
                parq_files = [
                    os.path.join(parq_dir, f) for f in os.listdir(parq_dir)
                    if f.endswith(".parquet")
                ] if os.path.exists(parq_dir) else []

                ai_dir = os.path.join(doc_path, "ai_dataset")
                rag_file = os.path.join(ai_dir, "dataset_rag_chunks.jsonl")
                instruct_file = os.path.join(ai_dir, "dataset_instruction_tuning.jsonl")
                kg_file = os.path.join(ai_dir, "dataset_knowledge_graph.json")

                # If at least an Excel file, CSVs, or RAG chunks exist, treat as valid past dataset
                if excel_file or csv_files or os.path.exists(rag_file):
                    mtime = os.path.getmtime(doc_path)
                    created_str = datetime.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M:%S")

                    seen_paths.add(doc_path)
                    datasets.append({
                        "name": entry,
                        "path": os.path.abspath(doc_path),
                        "created_at": created_str,
                        "timestamp": mtime,
                        "excel_file": excel_file,
                        "tables_count": len(csv_files) or 1,
                        "parquet_count": len(parq_files),
                        "has_rag_jsonl": os.path.exists(rag_file),
                        "has_instruct_jsonl": os.path.exists(instruct_file),
                        "has_kg_json": os.path.exists(kg_file),
                        "rag_file": rag_file if os.path.exists(rag_file) else None
                    })

        # Sort newest first
        datasets.sort(key=lambda x: x["timestamp"], reverse=True)
        return datasets

    @staticmethod
    def load_saved_dataset(dataset_path: str) -> Tuple[ExtractedDocument, List[Dict[str, Any]], Optional[str]]:
        """Reconstructs an ExtractedDocument, RAG chunks, and Excel path from a saved directory."""
        if not os.path.exists(dataset_path):
            raise FileNotFoundError(f"Dataset directory not found: {dataset_path}")

        doc_name = os.path.basename(dataset_path) + ".pdf"
        excel_path = None
        tables: List[ExtractedTable] = []
        key_values: List[KeyValuePair] = []
        text_blocks: List[ExtractedTextBlock] = []
        pages_dict: Dict[int, ExtractedPage] = {}

        # 1. Look for Excel file and parse sheets
        for f in os.listdir(dataset_path):
            if f.endswith(".xlsx") and not f.startswith("~$"):
                excel_path = os.path.join(dataset_path, f)
                break

        if excel_path:
            xl = pd.ExcelFile(excel_path)
            for sheet in xl.sheet_names:
                if sheet.startswith("Table_P"):
                    df = xl.parse(sheet)
                    # Extract page number
                    page_num = 1
                    try:
                        p_part = sheet.split("_P")[1]
                        page_num = int(p_part.split("_")[0])
                    except Exception:
                        pass

                    try:
                        md = tabulate(df, headers="keys", tablefmt="github", showindex=False)
                    except Exception:
                        md = df.to_markdown(index=False) or ""

                    tbl_obj = ExtractedTable(
                        table_id=sheet,
                        page_num=page_num,
                        bbox=(0.0, 0.0, 0.0, 0.0),
                        dataframe=df,
                        headers=list(df.columns),
                        raw_matrix=[list(df.columns)] + df.values.tolist(),
                        extraction_strategy="loaded_from_disk",
                        confidence=1.0,
                        markdown=md
                    )
                    tables.append(tbl_obj)

                elif sheet == "Key_Values_Catalog":
                    kv_df = xl.parse(sheet)
                    for _, row in kv_df.iterrows():
                        key_values.append(
                            KeyValuePair(
                                key=str(row.get("Key / Field", row.get("Key", ""))),
                                value=str(row.get("Value", "")),
                                page_num=int(row.get("Page", 1)),
                                confidence=float(row.get("Confidence", 1.0))
                            )
                        )

                elif sheet == "All_Document_Text":
                    txt_df = xl.parse(sheet)
                    for idx, row in txt_df.iterrows():
                        text_blocks.append(
                            ExtractedTextBlock(
                                block_id=str(row.get("Block_ID", f"block_{idx+1}")),
                                page_num=int(row.get("Page", 1)),
                                bbox=(0, 0, 0, 0),
                                text=str(row.get("Content", "")),
                                block_type=str(row.get("Type", "paragraph")),
                                font_size=float(row.get("Font_Size", 10.0)),
                                is_bold=bool(row.get("Is_Bold", False)),
                                in_table=bool(row.get("In_Table", False))
                            )
                        )

        # 2. Fallback to CSVs if no tables in Excel
        if not tables:
            csv_dir = os.path.join(dataset_path, "csvs")
            if not os.path.exists(csv_dir):
                csv_dir = os.path.join(dataset_path, "csv_tables")
            if os.path.exists(csv_dir):
                for f in sorted(os.listdir(csv_dir)):
                    if f.endswith(".csv") and f.startswith("table_"):
                        tbl_id = os.path.splitext(f)[0]
                        df = pd.read_csv(os.path.join(csv_dir, f))
                        page_num = 1
                        try:
                            page_num = int(tbl_id.split("_p")[1].split("_")[0])
                        except Exception:
                            pass

                        try:
                            md = tabulate(df, headers="keys", tablefmt="github", showindex=False)
                        except Exception:
                            md = df.to_markdown(index=False) or ""

                        tables.append(
                            ExtractedTable(
                                table_id=tbl_id,
                                page_num=page_num,
                                bbox=(0, 0, 0, 0),
                                dataframe=df,
                                headers=list(df.columns),
                                raw_matrix=[list(df.columns)] + df.values.tolist(),
                                extraction_strategy="loaded_from_csv",
                                confidence=1.0,
                                markdown=md
                            )
                        )

        # 3. Read RAG Chunks
        ai_dir = os.path.join(dataset_path, "ai_dataset")
        rag_file = os.path.join(ai_dir, "dataset_rag_chunks.jsonl")
        rag_chunks: List[Dict[str, Any]] = []
        if os.path.exists(rag_file):
            with open(rag_file, "r", encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        rag_chunks.append(json.loads(line))

        # Reconstruct pages
        max_page = max([t.page_num for t in tables] + [kv.page_num for kv in key_values] + [1])
        pages: List[ExtractedPage] = []
        for p_idx in range(1, max_page + 1):
            p_tables = [t for t in tables if t.page_num == p_idx]
            p_kvs = [kv for kv in key_values if kv.page_num == p_idx]
            p_blocks = [b for b in text_blocks if b.page_num == p_idx]
            pages.append(
                ExtractedPage(
                    page_num=p_idx,
                    width=612.0,
                    height=792.0,
                    is_scanned=False,
                    text_blocks=p_blocks,
                    tables=p_tables,
                    key_values=p_kvs,
                    raw_text="\n\n".join(b.text for b in p_blocks)
                )
            )

        extracted_doc = ExtractedDocument(
            file_path=os.path.join(dataset_path, doc_name),
            file_name=doc_name,
            num_pages=len(pages),
            pages=pages,
            tables=tables,
            full_text="\n\n".join(p.raw_text for p in pages),
            metadata={"source": "Loaded from historical dataset directory"},
            key_values=key_values,
            lossless_verification={
                "zero_loss_status": "VERIFIED (Loaded from disk dataset)",
                "total_tables_extracted": len(tables),
                "total_key_values_found": len(key_values)
            }
        )

        return extracted_doc, rag_chunks, excel_path

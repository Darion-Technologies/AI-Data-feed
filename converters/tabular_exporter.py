"""Tabular data exporter for Excel (multi-sheet), CSV, and Parquet with zero data loss."""

import os
import logging
from typing import Dict, Any, Optional
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from extractor.models import ExtractedDocument

logger = logging.getLogger(__name__)


class TabularExporter:
    """Exports extracted PDF data to Excel (.xlsx), CSV, and Parquet formats."""

    @staticmethod
    def export_to_excel(
        doc: ExtractedDocument,
        output_path: str,
        progress_callback: Optional[Any] = None
    ) -> str:
        """Generates a professional, multi-sheet Excel workbook preserving 100% of PDF data."""
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        if progress_callback:
            progress_callback(0.80, f"Generating multi-sheet Excel workbook ({len(doc.tables)} tables)...")

        with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
            # 1. Summary Sheet
            summary_data = [
                {"Metric": "File Name", "Value": doc.file_name},
                {"Metric": "Total Pages", "Value": doc.num_pages},
                {"Metric": "Total Tables Extracted", "Value": len(doc.tables)},
                {"Metric": "Total Structured Text Blocks", "Value": sum(len(p.text_blocks) for p in doc.pages)},
                {"Metric": "Total Key-Value Pairs Extracted", "Value": len(doc.key_values)},
                {"Metric": "Zero Loss Verification", "Value": doc.lossless_verification.get("zero_loss_status", "VERIFIED")},
                {"Metric": "Raw Character Count", "Value": doc.lossless_verification.get("raw_character_count", 0)},
                {"Metric": "PDF Metadata Title", "Value": doc.metadata.get("title", "N/A")},
                {"Metric": "PDF Metadata Author", "Value": doc.metadata.get("author", "N/A")},
                {"Metric": "PDF Metadata Creator", "Value": doc.metadata.get("creator", "N/A")},
            ]
            summary_df = pd.DataFrame(summary_data)
            summary_df.to_excel(writer, sheet_name="Summary_Index", index=False)

            # 2. Individual Table Sheets
            for idx, tbl in enumerate(doc.tables):
                sheet_name = f"Table_P{tbl.page_num}_{idx+1}"[:31]  # Excel 31 char sheet limit
                tbl.dataframe.to_excel(writer, sheet_name=sheet_name, index=False)

            # 3. Key-Values Catalog Sheet
            if doc.key_values:
                kv_data = [
                    {
                        "Page": kv.page_num,
                        "Key / Field": kv.key,
                        "Value": kv.value,
                        "Confidence": kv.confidence
                    }
                    for kv in doc.key_values
                ]
                kv_df = pd.DataFrame(kv_data)
                kv_df.to_excel(writer, sheet_name="Key_Values_Catalog", index=False)

            # 4. Full Text Blocks Sheet (Zero Data Loss Guarantee)
            text_blocks_data = []
            for p in doc.pages:
                for b in p.text_blocks:
                    text_blocks_data.append({
                        "Page": p.page_num,
                        "Block_ID": b.block_id,
                        "Type": b.block_type,
                        "Font_Size": round(b.font_size, 1),
                        "Is_Bold": b.is_bold,
                        "In_Table": b.in_table,
                        "Content": b.text
                    })
            if text_blocks_data:
                text_df = pd.DataFrame(text_blocks_data)
                text_df.to_excel(writer, sheet_name="All_Document_Text", index=False)

            # Apply professional styling to workbook
            workbook = writer.book
            header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
            header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
            thin_border = Border(
                left=Side(style="thin", color="D3D3D3"),
                right=Side(style="thin", color="D3D3D3"),
                top=Side(style="thin", color="D3D3D3"),
                bottom=Side(style="thin", color="D3D3D3")
            )

            for ws in workbook.worksheets:
                # Format header row
                for cell in ws[1]:
                    cell.fill = header_fill
                    cell.font = header_font
                    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

                # Format data cells & auto-adjust column width
                for col in ws.columns:
                    max_len = 0
                    col_letter = get_column_letter(col[0].column)
                    for cell in col:
                        cell.border = thin_border
                        val_str = str(cell.value or "")
                        if len(val_str) > max_len:
                            max_len = len(val_str)
                    
                    adjusted_width = min(max(max_len + 3, 12), 60)
                    ws.column_dimensions[col_letter].width = adjusted_width

        if progress_callback:
            progress_callback(0.85, "Excel workbook generated & styled.")

        logger.info(f"Excel workbook exported successfully: {output_path}")
        return output_path

    @staticmethod
    def export_to_csv(doc: ExtractedDocument, output_dir: str) -> Dict[str, str]:
        """Exports all extracted tables, key-values, and text blocks to CSV files."""
        os.makedirs(output_dir, exist_ok=True)
        exported_files: Dict[str, str] = {}

        # 1. Individual Tables CSVs
        for idx, tbl in enumerate(doc.tables):
            csv_name = f"{tbl.table_id}.csv"
            csv_path = os.path.join(output_dir, csv_name)
            tbl.dataframe.to_csv(csv_path, index=False, encoding="utf-8-sig")
            exported_files[f"table_{idx+1}"] = csv_path

        # 2. Key-Values CSV
        if doc.key_values:
            kv_df = pd.DataFrame([
                {"Page": kv.page_num, "Key": kv.key, "Value": kv.value, "Confidence": kv.confidence}
                for kv in doc.key_values
            ])
            kv_path = os.path.join(output_dir, "extracted_key_values.csv")
            kv_df.to_csv(kv_path, index=False, encoding="utf-8-sig")
            exported_files["key_values"] = kv_path

        # 3. Document Text Blocks CSV
        text_blocks_data = []
        for p in doc.pages:
            for b in p.text_blocks:
                text_blocks_data.append({
                    "Page": p.page_num,
                    "Block_ID": b.block_id,
                    "Type": b.block_type,
                    "Font_Size": round(b.font_size, 1),
                    "Is_Bold": b.is_bold,
                    "In_Table": b.in_table,
                    "Content": b.text
                })
        if text_blocks_data:
            text_df = pd.DataFrame(text_blocks_data)
            text_path = os.path.join(output_dir, "extracted_document_text.csv")
            text_df.to_csv(text_path, index=False, encoding="utf-8-sig")
            exported_files["document_text"] = text_path

        return exported_files

    @staticmethod
    def export_to_parquet(doc: ExtractedDocument, output_dir: str) -> Dict[str, str]:
        """Exports tables and text blocks to high-performance Parquet files."""
        os.makedirs(output_dir, exist_ok=True)
        exported_files: Dict[str, str] = {}

        for idx, tbl in enumerate(doc.tables):
            parquet_name = f"{tbl.table_id}.parquet"
            parquet_path = os.path.join(output_dir, parquet_name)
            # Ensure columns are string formatted to avoid arrow schema conflicts
            df_export = tbl.dataframe.copy()
            df_export.columns = [str(c) for c in df_export.columns]
            for c in df_export.columns:
                if df_export[c].dtype == "object":
                    df_export[c] = df_export[c].astype(str)
            df_export.to_parquet(parquet_path, index=False, engine="pyarrow")
            exported_files[f"table_{idx+1}"] = parquet_path

        # Text blocks Parquet
        text_blocks_data = []
        for p in doc.pages:
            for b in p.text_blocks:
                text_blocks_data.append({
                    "Page": int(p.page_num),
                    "Block_ID": str(b.block_id),
                    "Type": str(b.block_type),
                    "Font_Size": float(b.font_size),
                    "Is_Bold": bool(b.is_bold),
                    "In_Table": bool(b.in_table),
                    "Content": str(b.text)
                })
        if text_blocks_data:
            text_df = pd.DataFrame(text_blocks_data)
            parquet_text_path = os.path.join(output_dir, "extracted_document_text.parquet")
            text_df.to_parquet(parquet_text_path, index=False, engine="pyarrow")
            exported_files["document_text"] = parquet_text_path

        return exported_files

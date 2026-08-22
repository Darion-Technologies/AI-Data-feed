"""Universal Lossless PDF to Excel/CSV and AI Dataset Converter CLI and API."""

import os
import sys
import argparse
import logging
from typing import Dict, Any, Optional

from extractor.pdf_parser import PDFParser
from converters.tabular_exporter import TabularExporter
from converters.ai_dataset_builder import AIDatasetBuilder

# Configure clean logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger("pdf_to_ai")


def convert_pdf(
    pdf_path: str,
    output_dir: str = "./output",
    export_format: str = "all",
    enable_ocr: bool = True,
    stitch_tables: bool = True,
    detect_borderless: bool = True
) -> Dict[str, Any]:
    """
    Converts any PDF file into Excel, CSV, Parquet, and AI-Ready Datasets with 100% data preservation.

    Args:
        pdf_path: Path to the input PDF file.
        output_dir: Base directory where output artifacts will be saved.
        export_format: 'excel', 'csv', 'parquet', 'ai', or 'all'.
        enable_ocr: Whether to apply OCR fallback for scanned/image pages.
        stitch_tables: Whether to stitch multi-page continuation tables.
        detect_borderless: Whether to detect borderless/stream tables.

    Returns:
        Dictionary containing extraction statistics and generated file paths.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"Input PDF not found: {pdf_path}")

    base_name = os.path.splitext(os.path.basename(pdf_path))[0]
    doc_output_dir = os.path.join(output_dir, base_name)
    os.makedirs(doc_output_dir, exist_ok=True)

    logger.info(f"===> Parsing PDF: {pdf_path} (Zero Data Loss Mode)")
    parser = PDFParser(
        enable_ocr=enable_ocr,
        stitch_tables=stitch_tables,
        detect_borderless_tables=detect_borderless
    )
    extracted_doc = parser.parse(pdf_path)

    results = {
        "file_name": extracted_doc.file_name,
        "num_pages": extracted_doc.num_pages,
        "tables_count": len(extracted_doc.tables),
        "key_values_count": len(extracted_doc.key_values),
        "text_blocks_count": sum(len(p.text_blocks) for p in extracted_doc.pages),
        "lossless_verification": extracted_doc.lossless_verification,
        "exported_files": {}
    }

    # 1. Export Excel (.xlsx)
    if export_format in ("excel", "all"):
        excel_path = os.path.join(doc_output_dir, f"{base_name}_complete.xlsx")
        TabularExporter.export_to_excel(extracted_doc, excel_path)
        results["exported_files"]["excel"] = excel_path

    # 2. Export CSV (.csv)
    if export_format in ("csv", "all"):
        csv_dir = os.path.join(doc_output_dir, "csv_tables")
        csv_files = TabularExporter.export_to_csv(extracted_doc, csv_dir)
        results["exported_files"]["csv_files"] = csv_files

    # 3. Export Parquet (.parquet)
    if export_format in ("parquet", "all"):
        parquet_dir = os.path.join(doc_output_dir, "parquet")
        parquet_files = TabularExporter.export_to_parquet(extracted_doc, parquet_dir)
        results["exported_files"]["parquet_files"] = parquet_files

    # 4. Export AI Datasets (RAG JSONL, Fine-Tuning JSONL, Knowledge Graph JSON)
    if export_format in ("ai", "all"):
        ai_dir = os.path.join(doc_output_dir, "ai_dataset")
        ai_builder = AIDatasetBuilder()
        ai_files = ai_builder.build_all(extracted_doc, ai_dir)
        results["exported_files"]["ai_datasets"] = ai_files

    return results


def main():
    parser = argparse.ArgumentParser(
        description="Universal Lossless PDF to Excel/CSV and AI Dataset Converter."
    )
    parser.add_argument("pdf_input", nargs="?", default=None, help="Path to input PDF file or folder containing PDFs")
    parser.add_argument(
        "--output-dir", "-o", default="./output", help="Directory to save exported files (default: ./output)"
    )
    parser.add_argument(
        "--format", "-f", choices=["excel", "csv", "parquet", "ai", "all"], default="all",
        help="Export format (default: all)"
    )
    parser.add_argument(
        "--no-ocr", action="store_true", help="Disable OCR fallback for scanned pages"
    )
    parser.add_argument(
        "--no-stitch", action="store_true", help="Disable stitching of multi-page continuation tables"
    )
    parser.add_argument(
        "--no-borderless", action="store_true", help="Disable borderless/stream table detection"
    )
    parser.add_argument(
        "--predict", "-p", type=int, default=None, help="Predict AP MBBS/BDS admission for a given NEET All India Rank"
    )
    parser.add_argument(
        "--category", "-c", default="OC", help="Category for prediction (OC, BC-A, BC-B, BC-C, BC-D, BC-E, SC G-I, SC G-II, SC G-III, ST)"
    )
    parser.add_argument(
        "--area", "-a", default="AU", help="Local Area (AU, SVU, APNL)"
    )

    args = parser.parse_args()

    if args.predict is not None:
        from medical_predictor.data_loader import load_merit_dataset
        from medical_predictor.prediction_engine import run_full_prediction
        df_merit = load_merit_dataset()
        pred = run_full_prediction(
            neet_rank=args.predict,
            neet_score=600,
            category=args.category,
            area=args.area,
            gender="Male",
            ews="No",
            minority="Non-Minority",
            df_merit=df_merit
        )
        print(f"\n=======================================================")
        print(f"  AP NEET UG MBBS & BDS Admission Predictor")
        print(f"  Rank: #{args.predict} | Category: {args.category} | Area: {args.area}")
        print(f"=======================================================")
        print(f"  • State Merit Rank: #{pred['standing']['state_merit_rank']}")
        print(f"  • Category Rank: #{pred['standing']['state_category_rank']}")
        print(f"  • Verdict: {pred['verdict_title']}")
        print(f"  • Message: {pred['verdict_message']}")
        print(f"  • Confirmed Govt Colleges: {pred['confirmed_govt_count']}")
        print(f"  • Confirmed Private Cat-A Colleges: {pred['confirmed_pvt_a_count']}\n")
        return

    if not args.pdf_input:
        parser.print_help()
        sys.exit(1)

    input_path = os.path.abspath(args.pdf_input)
    if not os.path.exists(input_path):
        print(f"Error: Path '{input_path}' does not exist.", file=sys.stderr)
        sys.exit(1)

    pdf_files = []
    if os.path.isdir(input_path):
        for root, _, files in os.walk(input_path):
            for file in files:
                if file.lower().endswith(".pdf"):
                    pdf_files.append(os.path.join(root, file))
    else:
        pdf_files = [input_path]

    if not pdf_files:
        print(f"Error: No PDF files found in '{input_path}'.", file=sys.stderr)
        sys.exit(1)

    print(f"\n=======================================================")
    print(f"  Universal Lossless PDF to Excel/CSV & AI Dataset")
    print(f"  Target: {len(pdf_files)} PDF file(s)")
    print(f"  Output Directory: {args.output_dir}")
    print(f"  Format: {args.format.upper()}")
    print(f"=======================================================\n")

    for pdf in pdf_files:
        res = convert_pdf(
            pdf_path=pdf,
            output_dir=args.output_dir,
            export_format=args.format,
            enable_ocr=not args.no_ocr,
            stitch_tables=not args.no_stitch,
            detect_borderless=not args.no_borderless
        )

        print(f"\n[DONE] Successfully processed: {res['file_name']}")
        print(f"  • Total Pages: {res['num_pages']}")
        print(f"  • Structured Tables Extracted: {res['tables_count']}")
        print(f"  • Structured Text Blocks: {res['text_blocks_count']}")
        print(f"  • Key-Value Entities: {res['key_values_count']}")
        print(f"  • Zero Loss Status: {res['lossless_verification']['zero_loss_status']}")
        print(f"  • Exported Outputs:")
        for k, v in res["exported_files"].items():
            if isinstance(v, dict):
                print(f"     - {k}: {len(v)} files generated")
            else:
                print(f"     - {k}: {v}")

    print("\nAll tasks completed successfully.\n")


if __name__ == "__main__":
    main()

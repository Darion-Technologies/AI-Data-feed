"""Comprehensive test suite for PDF to Excel/CSV and AI Dataset Pipeline."""

import os
import sys
import json
import unittest
import pandas as pd

# Add project root to sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from create_sample_pdf import generate_test_pdf
from extractor.pdf_parser import PDFParser
from converters.tabular_exporter import TabularExporter
from converters.ai_dataset_builder import AIDatasetBuilder
from main import convert_pdf


class TestPDFPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.test_dir = "./test_output"
        os.makedirs(cls.test_dir, exist_ok=True)
        cls.sample_pdf_path = os.path.join(cls.test_dir, "test_sample.pdf")
        generate_test_pdf(cls.sample_pdf_path)

    def test_01_pdf_parser_extraction(self):
        """Tests that the parser extracts tables, pages, text blocks, and key-values without loss."""
        parser = PDFParser(enable_ocr=True, stitch_tables=True)
        doc = parser.parse(self.sample_pdf_path)

        self.assertEqual(doc.num_pages, 2)
        self.assertGreaterEqual(len(doc.tables), 2)
        self.assertGreater(len(doc.key_values), 0)
        self.assertIn("VERIFIED", doc.lossless_verification["zero_loss_status"])

        # Check table 1 columns and contents
        t1 = doc.tables[0]
        self.assertIn("Quarter", t1.headers)
        self.assertEqual(len(t1.dataframe), 5)  # Q1, Q2, Q3, Q4, Full Year

        # Check table 2 columns
        t2 = doc.tables[1]
        self.assertIn("SKU Code", t2.headers)
        self.assertIn("Product Description", t2.headers)

    def test_02_excel_export(self):
        """Tests multi-sheet Excel generation with proper sheets and columns."""
        parser = PDFParser()
        doc = parser.parse(self.sample_pdf_path)

        excel_path = os.path.join(self.test_dir, "test_workbook.xlsx")
        TabularExporter.export_to_excel(doc, excel_path)

        self.assertTrue(os.path.exists(excel_path))
        # Read with pandas ExcelFile
        xl = pd.ExcelFile(excel_path)
        self.assertIn("Summary_Index", xl.sheet_names)
        self.assertIn("All_Document_Text", xl.sheet_names)
        self.assertIn("Key_Values_Catalog", xl.sheet_names)
        self.assertTrue(any(s.startswith("Table_P1") for s in xl.sheet_names))

        # Check data integrity in first table sheet
        df_sheet1 = xl.parse("Table_P1_1")
        self.assertEqual(len(df_sheet1), 5)

    def test_03_csv_and_parquet_export(self):
        """Tests CSV and Parquet table exports."""
        parser = PDFParser()
        doc = parser.parse(self.sample_pdf_path)

        csv_dir = os.path.join(self.test_dir, "csvs")
        csv_files = TabularExporter.export_to_csv(doc, csv_dir)
        self.assertTrue(os.path.exists(csv_files["table_1"]))
        self.assertTrue(os.path.exists(csv_files["key_values"]))

        parquet_dir = os.path.join(self.test_dir, "parquet")
        parquet_files = TabularExporter.export_to_parquet(doc, parquet_dir)
        self.assertTrue(os.path.exists(parquet_files["table_1"]))

        # Verify reading parquet
        df_parquet = pd.read_parquet(parquet_files["table_1"])
        self.assertEqual(len(df_parquet), 5)

    def test_04_ai_dataset_builder(self):
        """Tests generation of RAG JSONL, Instruction Tuning JSONL, and Knowledge Graph JSON."""
        parser = PDFParser()
        doc = parser.parse(self.sample_pdf_path)

        ai_dir = os.path.join(self.test_dir, "ai_dataset")
        ai_builder = AIDatasetBuilder()
        files = ai_builder.build_all(doc, ai_dir)

        # 1. Check RAG JSONL
        rag_path = files["rag_jsonl"]
        self.assertTrue(os.path.exists(rag_path))
        with open(rag_path, "r", encoding="utf-8") as f:
            rag_lines = [json.loads(line) for line in f]
        self.assertGreater(len(rag_lines), 0)
        # Check that table chunks have markdown and metadata
        table_chunks = [c for c in rag_lines if c["chunk_type"] == "tabular_data"]
        self.assertGreater(len(table_chunks), 0)
        self.assertTrue("Quarter" in table_chunks[0]["content"])

        # 2. Check Instruction JSONL
        instruct_path = files["instruction_jsonl"]
        self.assertTrue(os.path.exists(instruct_path))
        with open(instruct_path, "r", encoding="utf-8") as f:
            instruct_lines = [json.loads(line) for line in f]
        self.assertGreater(len(instruct_lines), 0)
        self.assertIn("messages", instruct_lines[0])
        self.assertIn("instruction", instruct_lines[0])

        # 3. Check Knowledge Graph JSON
        kg_path = files["knowledge_graph_json"]
        self.assertTrue(os.path.exists(kg_path))
        with open(kg_path, "r", encoding="utf-8") as f:
            kg_data = json.load(f)
        self.assertIn("nodes", kg_data)
        self.assertIn("edges", kg_data)

    def test_05_convert_pdf_high_level_api(self):
        """Tests the end-to-end convert_pdf function."""
        results = convert_pdf(
            pdf_path=self.sample_pdf_path,
            output_dir=os.path.join(self.test_dir, "e2e_output"),
            export_format="all"
        )
        self.assertEqual(results["num_pages"], 2)
        self.assertIn("excel", results["exported_files"])
        self.assertIn("csv_files", results["exported_files"])
        self.assertIn("parquet_files", results["exported_files"])
        self.assertIn("ai_datasets", results["exported_files"])


if __name__ == "__main__":
    unittest.main()

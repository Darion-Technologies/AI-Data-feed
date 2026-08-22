"""AI dataset builder converting extracted PDF data into RAG, Fine-Tuning, and Knowledge Graph formats."""

import os
import json
import logging
from typing import List, Dict, Any, Optional
import pandas as pd

from extractor.models import ExtractedDocument, ExtractedTable, ExtractedTextBlock

logger = logging.getLogger(__name__)


class AIDatasetBuilder:
    """Builds ready-to-use AI datasets (RAG JSONL, LLM Instruction JSONL, and Entity JSON)."""

    def __init__(self, token_char_ratio: float = 4.0):
        self.token_char_ratio = token_char_ratio

    def build_all(
        self,
        doc: ExtractedDocument,
        output_dir: str,
        progress_callback: Optional[Any] = None
    ) -> Dict[str, str]:
        """Builds all AI dataset formats and saves them in the output directory."""
        os.makedirs(output_dir, exist_ok=True)
        created_files: Dict[str, str] = {}

        # 1. RAG Chunks Dataset
        if progress_callback:
            progress_callback(0.88, "Building RAG semantic markdown chunks with token estimates...")
        rag_path = os.path.join(output_dir, "dataset_rag_chunks.jsonl")
        rag_chunks = self.build_rag_chunks(doc)
        with open(rag_path, "w", encoding="utf-8") as f:
            for chunk in rag_chunks:
                f.write(json.dumps(chunk, ensure_ascii=False) + "\n")
        created_files["rag_jsonl"] = rag_path

        # 2. Instruction / Fine-Tuning Dataset (Alpaca + ChatML)
        if progress_callback:
            progress_callback(0.92, "Synthesizing LLM Fine-Tuning QA pairs (Alpaca + ChatML)...")
        instruct_path = os.path.join(output_dir, "dataset_instruction_tuning.jsonl")
        instruct_samples = self.build_instruction_dataset(doc)
        with open(instruct_path, "w", encoding="utf-8") as f:
            for sample in instruct_samples:
                f.write(json.dumps(sample, ensure_ascii=False) + "\n")
        created_files["instruction_jsonl"] = instruct_path

        # 3. Knowledge Graph / Entity JSON
        if progress_callback:
            progress_callback(0.96, "Generating Knowledge Graph nodes and entity relations...")
        kg_path = os.path.join(output_dir, "dataset_knowledge_graph.json")
        kg_data = self.build_knowledge_graph(doc)
        with open(kg_path, "w", encoding="utf-8") as f:
            json.dump(kg_data, f, indent=2, ensure_ascii=False)
        created_files["knowledge_graph_json"] = kg_path

        # 4. Tabular AI Summary JSON
        tabular_ai_path = os.path.join(output_dir, "dataset_tables_ai_summary.json")
        tables_summary = self.build_tabular_ai_summary(doc)
        with open(tabular_ai_path, "w", encoding="utf-8") as f:
            json.dump(tables_summary, f, indent=2, ensure_ascii=False)
        created_files["tables_ai_json"] = tabular_ai_path

        if progress_callback:
            progress_callback(1.0, "All AI datasets successfully assembled!")

        logger.info(f"AI datasets successfully generated in: {output_dir}")
        return created_files

    def build_rag_chunks(self, doc: ExtractedDocument) -> List[Dict[str, Any]]:
        """Creates semantic, table-aware chunks enriched with metadata for RAG and Vector DBs."""
        chunks: List[Dict[str, Any]] = []
        chunk_idx = 1

        for page in doc.pages:
            current_section = f"Page {page.page_num}"
            accumulated_text: List[str] = []
            text_bbox = None

            # First, add Key-Values on the page as a structured chunk if present
            if page.key_values:
                kv_content_lines = [f"- **{kv.key}**: {kv.value}" for kv in page.key_values]
                kv_text = f"### Key Attributes (Page {page.page_num})\n" + "\n".join(kv_content_lines)
                chunks.append({
                    "doc_name": doc.file_name,
                    "chunk_id": f"chunk_{doc.file_name}_p{page.page_num}_kv",
                    "chunk_index": chunk_idx,
                    "page_number": page.page_num,
                    "chunk_type": "key_value_group",
                    "section_header": current_section,
                    "content": kv_text,
                    "token_estimate": int(len(kv_text) / self.token_char_ratio),
                    "metadata": {
                        "source": doc.file_name,
                        "page": page.page_num,
                        "num_attributes": len(page.key_values),
                        "attributes": {kv.key: kv.value for kv in page.key_values}
                    }
                })
                chunk_idx += 1

            # Process text blocks and create semantic paragraphs
            for block in page.text_blocks:
                if block.in_table:
                    continue

                if block.block_type in ("heading_1", "heading_2"):
                    # Flush accumulated text before starting new section
                    if accumulated_text:
                        combined_text = "\n\n".join(accumulated_text)
                        chunks.append(self._create_text_chunk(
                            doc.file_name, chunk_idx, page.page_num, current_section, combined_text, text_bbox
                        ))
                        chunk_idx += 1
                        accumulated_text = []

                    current_section = block.text

                accumulated_text.append(block.text)
                text_bbox = block.bbox

                # If accumulated text exceeds typical chunk size (~1200 chars), flush
                if sum(len(t) for t in accumulated_text) >= 1200:
                    combined_text = "\n\n".join(accumulated_text)
                    chunks.append(self._create_text_chunk(
                        doc.file_name, chunk_idx, page.page_num, current_section, combined_text, text_bbox
                    ))
                    chunk_idx += 1
                    accumulated_text = []

            # Flush remaining text on the page
            if accumulated_text:
                combined_text = "\n\n".join(accumulated_text)
                chunks.append(self._create_text_chunk(
                    doc.file_name, chunk_idx, page.page_num, current_section, combined_text, text_bbox
                ))
                chunk_idx += 1

            # Add each table as an atomic structured markdown chunk (preserves table context)
            for tbl in page.tables:
                table_title = tbl.caption or f"Table on Page {tbl.page_num} ({tbl.table_id})"
                table_content = f"### {table_title}\n\n{tbl.markdown}\n\n**Schema Columns:** {', '.join(tbl.headers)}"
                
                chunks.append({
                    "doc_name": doc.file_name,
                    "chunk_id": f"chunk_{doc.file_name}_{tbl.table_id}",
                    "chunk_index": chunk_idx,
                    "page_number": tbl.page_num,
                    "chunk_type": "tabular_data",
                    "section_header": current_section,
                    "content": table_content,
                    "token_estimate": int(len(table_content) / self.token_char_ratio),
                    "table_metadata": {
                        "table_id": tbl.table_id,
                        "columns": tbl.headers,
                        "row_count": len(tbl.dataframe),
                        "extraction_strategy": tbl.extraction_strategy,
                        "confidence": tbl.confidence,
                        "bbox": tbl.bbox,
                    },
                    "metadata": {
                        "source": doc.file_name,
                        "page": tbl.page_num,
                        "is_tabular": True
                    }
                })
                chunk_idx += 1

        return chunks

    def _create_text_chunk(
        self,
        doc_name: str,
        chunk_idx: int,
        page_num: int,
        section_header: str,
        text: str,
        bbox: Optional[Any]
    ) -> Dict[str, Any]:
        """Helper to create a standard text chunk dict."""
        return {
            "doc_name": doc_name,
            "chunk_id": f"chunk_{doc_name}_p{page_num}_{chunk_idx}",
            "chunk_index": chunk_idx,
            "page_number": page_num,
            "chunk_type": "text_section",
            "section_header": section_header,
            "content": text,
            "token_estimate": int(len(text) / self.token_char_ratio),
            "metadata": {
                "source": doc_name,
                "page": page_num,
                "bbox": bbox,
                "is_tabular": False
            }
        }

    def build_instruction_dataset(self, doc: ExtractedDocument) -> List[Dict[str, Any]]:
        """Generates instruction-tuning QA pairs (Alpaca + ChatML format) from document content."""
        samples: List[Dict[str, Any]] = []

        # 1. Document Overview QA
        samples.append({
            "id": f"{doc.file_name}_overview_qa",
            "instruction": f"Summarize the document '{doc.file_name}' and list its primary structural components.",
            "input": f"Document with {doc.num_pages} pages, {len(doc.tables)} tables, and metadata: {json.dumps(doc.metadata)}.",
            "output": f"The document '{doc.file_name}' contains {doc.num_pages} page(s) with {len(doc.tables)} structured table(s) and {len(doc.key_values)} key attributes. Metadata includes: {json.dumps(doc.metadata)}.",
            "messages": [
                {"role": "system", "content": "You are a professional document analysis AI assistant."},
                {"role": "user", "content": f"Summarize the document '{doc.file_name}'."},
                {"role": "assistant", "content": f"The document '{doc.file_name}' consists of {doc.num_pages} page(s) containing {len(doc.tables)} tables and {len(doc.key_values)} key extracted attributes."}
            ]
        })

        # 2. Key-Value Extraction QA
        if doc.key_values:
            kv_dict = {kv.key: kv.value for kv in doc.key_values}
            samples.append({
                "id": f"{doc.file_name}_key_values_qa",
                "instruction": "Extract all key-value entity pairs and metadata fields from the document.",
                "input": f"Document: {doc.file_name}",
                "output": json.dumps(kv_dict, indent=2),
                "messages": [
                    {"role": "system", "content": "You are an entity extraction AI assistant."},
                    {"role": "user", "content": "Extract all structured key-value attributes from the document."},
                    {"role": "assistant", "content": f"Extracted Attributes:\n```json\n{json.dumps(kv_dict, indent=2)}\n```"}
                ]
            })

        # 3. Table Specific QAs (Deep tabular comprehension)
        for tbl in doc.tables:
            if tbl.dataframe.empty:
                continue

            # Table Markdown QA
            samples.append({
                "id": f"{doc.file_name}_{tbl.table_id}_qa",
                "instruction": f"Retrieve and explain the tabular data in {tbl.table_id} located on page {tbl.page_num}.",
                "input": f"Table schema columns: {', '.join(tbl.headers)}",
                "output": f"Here is the markdown representation of {tbl.table_id}:\n\n{tbl.markdown}\n\nTotal records: {len(tbl.dataframe)}.",
                "messages": [
                    {"role": "system", "content": "You are an expert tabular data reasoning AI."},
                    {"role": "user", "content": f"Provide the contents and schema of {tbl.table_id} from page {tbl.page_num}."},
                    {"role": "assistant", "content": f"Here is {tbl.table_id} with {len(tbl.dataframe)} rows:\n\n{tbl.markdown}"}
                ]
            })

            # Sample row lookup QA (e.g. first row query)
            if len(tbl.dataframe) > 0:
                first_row = tbl.dataframe.iloc[0].to_dict()
                first_col = tbl.headers[0]
                first_val = first_row.get(first_col, "")
                samples.append({
                    "id": f"{doc.file_name}_{tbl.table_id}_row1_qa",
                    "instruction": f"In {tbl.table_id}, what are the recorded details for '{first_col}' = '{first_val}'?",
                    "input": tbl.markdown,
                    "output": f"For {first_col} = '{first_val}', the recorded attributes are:\n" + "\n".join(f"- {k}: {v}" for k, v in first_row.items()),
                    "messages": [
                        {"role": "system", "content": "You are an accurate data retrieval assistant."},
                        {"role": "user", "content": f"In {tbl.table_id}, find details where {first_col} is '{first_val}'."},
                        {"role": "assistant", "content": f"Details for {first_val}:\n" + "\n".join(f"- {k}: {v}" for k, v in first_row.items())}
                    ]
                })

        return samples

    def build_knowledge_graph(self, doc: ExtractedDocument) -> Dict[str, Any]:
        """Generates a hierarchical Knowledge Graph representation of document entities and relations."""
        nodes: List[Dict[str, Any]] = [
            {"id": "doc_root", "type": "document", "name": doc.file_name, "num_pages": doc.num_pages}
        ]
        edges: List[Dict[str, Any]] = []

        # Add pages
        for p in doc.pages:
            page_node_id = f"page_{p.page_num}"
            nodes.append({"id": page_node_id, "type": "page", "page_number": p.page_num})
            edges.append({"source": "doc_root", "target": page_node_id, "relation": "contains_page"})

            # Add tables
            for tbl in p.tables:
                tbl_node_id = f"node_{tbl.table_id}"
                nodes.append({
                    "id": tbl_node_id,
                    "type": "table",
                    "table_id": tbl.table_id,
                    "columns": tbl.headers,
                    "row_count": len(tbl.dataframe)
                })
                edges.append({"source": page_node_id, "target": tbl_node_id, "relation": "contains_table"})

            # Add key-values
            for kv_idx, kv in enumerate(p.key_values):
                kv_node_id = f"kv_p{p.page_num}_{kv_idx+1}"
                nodes.append({
                    "id": kv_node_id,
                    "type": "entity",
                    "key": kv.key,
                    "value": kv.value
                })
                edges.append({"source": page_node_id, "target": kv_node_id, "relation": "has_attribute"})

        return {
            "document": doc.file_name,
            "graph_summary": {
                "total_nodes": len(nodes),
                "total_edges": len(edges)
            },
            "nodes": nodes,
            "edges": edges
        }

    def build_tabular_ai_summary(self, doc: ExtractedDocument) -> Dict[str, Any]:
        """Builds a structured dictionary containing all tables and column types for ML/Polars/Pandas."""
        tables_payload = []
        for tbl in doc.tables:
            column_types = {col: str(dtype) for col, dtype in tbl.dataframe.dtypes.items()}
            tables_payload.append({
                "table_id": tbl.table_id,
                "page_num": tbl.page_num,
                "shape": list(tbl.dataframe.shape),
                "columns": tbl.headers,
                "column_types": column_types,
                "records": tbl.dataframe.to_dict(orient="records")
            })

        return {
            "file_name": doc.file_name,
            "total_tables": len(doc.tables),
            "tables": tables_payload
        }

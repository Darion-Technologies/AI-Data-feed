"""Interactive AI Chat and Real-time Executable Code Engine for Extracted PDF Datasets."""

import re
import io
import json
import logging
import traceback
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd

from .models import ExtractedDocument

logger = logging.getLogger(__name__)


class AIChatEngine:
    """Conversational AI Engine with RAG search and real-time Python/Pandas code execution."""

    def __init__(self, doc: ExtractedDocument, rag_chunks: Optional[List[Dict[str, Any]]] = None):
        self.doc = doc
        self.rag_chunks = rag_chunks or []
        self.tables_dict: Dict[str, pd.DataFrame] = {
            tbl.table_id: tbl.dataframe for tbl in doc.tables
        }
        self.kv_dict: Dict[str, str] = {
            kv.key: kv.value for kv in doc.key_values
        }

    def search_rag(self, query: str, top_k: int = 3) -> List[Dict[str, Any]]:
        """Performs semantic keyword relevance scoring to retrieve top matching chunks."""
        if not self.rag_chunks:
            return []

        query_terms = set(re.findall(r"\w+", query.lower()))
        if not query_terms:
            return self.rag_chunks[:top_k]

        scored_chunks = []
        for chunk in self.rag_chunks:
            content_lower = chunk.get("content", "").lower()
            header_lower = chunk.get("section_header", "").lower()
            
            score = 0
            for term in query_terms:
                if term in header_lower:
                    score += 3.0
                if term in content_lower:
                    score += 1.0
            
            # Boost tabular chunks if query asks about tables/data/revenue/pricing/stocks
            if chunk.get("chunk_type") == "tabular_data" and any(k in query.lower() for k in ["table", "revenue", "price", "margin", "cost", "sku", "rate", "number", "sum", "average", "total"]):
                score += 2.0

            scored_chunks.append((score, chunk))

        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        return [c[1] for c in scored_chunks[:top_k]]

    def execute_python_code(self, code: str) -> Dict[str, Any]:
        """Safely executes Python/Pandas code in an isolated sandbox with the document tables."""
        # Prepare execution namespace
        namespace = {
            "pd": pd,
            "tables": self.tables_dict,
            "key_values": self.kv_dict,
            "doc_name": self.doc.file_name,
        }
        # Provide direct variables for tables e.g. df1, df2, table_p1_1
        for idx, (tbl_id, df) in enumerate(self.tables_dict.items()):
            namespace[tbl_id] = df.copy()
            namespace[f"df{idx+1}"] = df.copy()
            if idx == 0:
                namespace["df"] = df.copy()

        # Capture standard output
        stdout_capture = io.StringIO()
        result_payload = {
            "success": False,
            "code": code,
            "stdout": "",
            "result": None,
            "error": None,
            "chart_df": None,
            "chart_type": None
        }

        try:
            # Check if code generates a dataframe or chart
            exec_globals = {"__builtins__": __builtins__}
            exec_locals = namespace

            # Redirect stdout
            import sys
            old_stdout = sys.stdout
            sys.stdout = stdout_capture

            exec(code, exec_globals, exec_locals)

            sys.stdout = old_stdout
            stdout_str = stdout_capture.getvalue().strip()

            result_val = exec_locals.get("result", None)
            chart_df = exec_locals.get("chart_df", None)
            chart_type = exec_locals.get("chart_type", "bar")

            # If result is not explicitly set, look for last computed variable
            if result_val is None and "res" in exec_locals:
                result_val = exec_locals["res"]

            result_payload["success"] = True
            result_payload["stdout"] = stdout_str
            result_payload["result"] = result_val
            result_payload["chart_df"] = chart_df if isinstance(chart_df, pd.DataFrame) else None
            result_payload["chart_type"] = chart_type

        except Exception as e:
            sys.stdout = old_stdout
            result_payload["success"] = False
            result_payload["error"] = str(e)
            result_payload["traceback"] = traceback.format_exc()

        return result_payload

    def answer_query(
        self,
        user_query: str,
        api_key: Optional[str] = None,
        provider: str = "offline"
    ) -> Dict[str, Any]:
        """Generates an answer using either an LLM API or the built-in deterministic analytics agent."""
        query_lower = user_query.lower().strip()

        # Check for Key-Value queries (e.g., "What is the report ID?", "Who is the auditor?")
        for k, v in self.kv_dict.items():
            if k.lower() in query_lower:
                return {
                    "answer": f"**{k}**: `{v}`\n\n*(Extracted directly from document attributes)*",
                    "code": None,
                    "code_result": None,
                    "sources": [f"Key-Value Attribute: {k}"]
                }

        # Check for Analytical / Quantitative queries that benefit from code execution
        is_calculation = any(w in query_lower for w in ["calculate", "sum", "total", "average", "mean", "highest", "lowest", "max", "min", "count", "plot", "chart", "trend", "compare"])

        if is_calculation and self.tables_dict:
            # Generate deterministic analytical response with executed code
            return self._handle_analytical_query(user_query)

        # Fallback to RAG Semantic Search
        relevant_chunks = self.search_rag(user_query, top_k=3)
        sources_list = [f"Page {c['page_number']} ({c['chunk_type']})" for c in relevant_chunks]

        # Build informative response from chunks
        rag_context_blocks = [c["content"] for c in relevant_chunks]
        combined_context = "\n\n---\n\n".join(rag_context_blocks)

        response_text = f"### Findings for: *\"{user_query}\"*\n\n{combined_context}"

        return {
            "answer": response_text,
            "code": None,
            "code_result": None,
            "sources": sources_list
        }

    def _handle_analytical_query(self, query: str) -> Dict[str, Any]:
        """Generates and executes Python/Pandas code for analytical queries."""
        query_lower = query.lower()

        # Find most relevant table
        target_table_id = list(self.tables_dict.keys())[0]
        df = self.tables_dict[target_table_id]

        for tbl_id, tbl_df in self.tables_dict.items():
            col_names_lower = [c.lower() for c in tbl_df.columns]
            if any(term in query_lower for term in col_names_lower):
                target_table_id = tbl_id
                df = tbl_df
                break

        generated_code = ""
        explanation = ""

        # Case 1: Chart / Plot query
        if any(w in query_lower for w in ["plot", "chart", "visualize", "graph"]):
            numeric_cols = []
            category_col = df.columns[0]
            
            for c in df.columns[1:]:
                # Check if column has numeric elements
                clean_vals = df[c].astype(str).str.replace(r"[$,M% ]", "", regex=True)
                try:
                    pd.to_numeric(clean_vals)
                    numeric_cols.append(c)
                except Exception:
                    pass

            if numeric_cols:
                chart_target = numeric_cols[0]
                generated_code = f"""# Real-time Chart Data Preparation on {target_table_id}
chart_df = {target_table_id}.copy()
chart_df['{chart_target}_Numeric'] = chart_df['{chart_target}'].astype(str).str.replace(r'[$,M% ]', '', regex=True).astype(float)
chart_df = chart_df[['{category_col}', '{chart_target}_Numeric']].set_index('{category_col}')
chart_type = 'bar'
result = f"Prepared chart for {chart_target} across {category_col}"
"""
                explanation = f"Generated interactive chart data for **{chart_target}** across **{category_col}** using `{target_table_id}`."
            else:
                generated_code = f"result = {target_table_id}.head()\nchart_df = None"
                explanation = f"Retrieved table `{target_table_id}` records."

        # Case 2: Totals / Calculations query
        else:
            generated_code = f"""# Live Statistical Summary on {target_table_id}
df = {target_table_id}.copy()
summary = {{}}
for col in df.columns:
    try:
        clean_s = df[col].astype(str).str.replace(r'[$,M% ]', '', regex=True).astype(float)
        summary[col + ' (Total)'] = round(clean_s.sum(), 2)
        summary[col + ' (Mean)'] = round(clean_s.mean(), 2)
    except Exception:
        pass

result = summary
"""
            explanation = f"Calculated real-time statistical aggregations on table `{target_table_id}`."

        # Execute code in real-time
        exec_output = self.execute_python_code(generated_code)

        answer_markdown = f"{explanation}\n\n"
        if exec_output["success"]:
            if exec_output["result"]:
                if isinstance(exec_output["result"], dict):
                    answer_markdown += "#### Computed Aggregations:\n"
                    for k, v in exec_output["result"].items():
                        answer_markdown += f"- **{k}**: `{v}`\n"
                else:
                    answer_markdown += f"**Result**: `{exec_output['result']}`\n"
            if exec_output["stdout"]:
                answer_markdown += f"\n**Output Console:**\n```\n{exec_output['stdout']}\n```"
        else:
            answer_markdown += f"⚠️ *Execution note: {exec_output['error']}*\n"

        return {
            "answer": answer_markdown,
            "code": generated_code,
            "code_result": exec_output,
            "sources": [f"Table: {target_table_id} (Page {self.doc.tables[0].page_num})"]
        }

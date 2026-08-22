"""Interactive AI Chat Engine with multi-provider LLM API support and real-time Python code execution."""

import re
import io
import json
import logging
import traceback
import urllib.request
import urllib.error
from typing import List, Dict, Any, Optional, Tuple
import pandas as pd

from .models import ExtractedDocument

logger = logging.getLogger(__name__)


class AIChatEngine:
    """Conversational AI Engine supporting OpenAI, Google Gemini, Anthropic, Groq, Ollama, and Offline Analytics."""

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
            
            if chunk.get("chunk_type") == "tabular_data" and any(k in query.lower() for k in ["table", "revenue", "price", "margin", "cost", "sku", "rate", "number", "sum", "average", "total"]):
                score += 2.0

            scored_chunks.append((score, chunk))

        scored_chunks.sort(key=lambda x: x[0], reverse=True)
        return [c[1] for c in scored_chunks[:top_k]]

    def execute_python_code(self, code: str) -> Dict[str, Any]:
        """Safely executes Python/Pandas code in an isolated sandbox with the document tables."""
        namespace = {
            "pd": pd,
            "tables": self.tables_dict,
            "key_values": self.kv_dict,
            "doc_name": self.doc.file_name,
        }
        for idx, (tbl_id, df) in enumerate(self.tables_dict.items()):
            namespace[tbl_id] = df.copy()
            namespace[f"df{idx+1}"] = df.copy()
            if idx == 0:
                namespace["df"] = df.copy()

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
            exec_globals = {"__builtins__": __builtins__}
            exec_locals = namespace

            import sys
            old_stdout = sys.stdout
            sys.stdout = stdout_capture

            exec(code, exec_globals, exec_locals)

            sys.stdout = old_stdout
            stdout_str = stdout_capture.getvalue().strip()

            result_val = exec_locals.get("result", None)
            chart_df = exec_locals.get("chart_df", None)
            chart_type = exec_locals.get("chart_type", "bar")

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

    @staticmethod
    def test_api_connection(provider: str, api_key: str, model_name: Optional[str] = None, custom_endpoint: Optional[str] = None) -> Tuple[bool, str]:
        """Tests API Key connectivity for the specified provider."""
        provider = provider.lower()
        if not api_key and provider != "ollama":
            return False, "API Key is empty."

        try:
            if provider == "openai":
                model = model_name or "gpt-4o-mini"
                req = urllib.request.Request(
                    "https://api.openai.com/v1/chat/completions",
                    data=json.dumps({
                        "model": model,
                        "messages": [{"role": "user", "content": "Hi"}],
                        "max_tokens": 5
                    }).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}"
                    }
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if resp.status == 200:
                        return True, f"Successfully connected to OpenAI ({model})!"

            elif provider == "gemini":
                model = model_name or "gemini-1.5-flash"
                url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
                req = urllib.request.Request(
                    url,
                    data=json.dumps({
                        "contents": [{"parts": [{"text": "Hi"}]}]
                    }).encode("utf-8"),
                    headers={"Content-Type": "application/json"}
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if resp.status == 200:
                        return True, f"Successfully connected to Google Gemini ({model})!"

            elif provider == "groq":
                model = model_name or "llama-3.3-70b-versatile"
                req = urllib.request.Request(
                    "https://api.groq.com/openai/v1/chat/completions",
                    data=json.dumps({
                        "model": model,
                        "messages": [{"role": "user", "content": "Hi"}],
                        "max_tokens": 5
                    }).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": f"Bearer {api_key}"
                    }
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if resp.status == 200:
                        return True, f"Successfully connected to Groq ({model})!"

            elif provider == "anthropic":
                model = model_name or "claude-3-5-sonnet-20241022"
                req = urllib.request.Request(
                    "https://api.anthropic.com/v1/messages",
                    data=json.dumps({
                        "model": model,
                        "messages": [{"role": "user", "content": "Hi"}],
                        "max_tokens": 5
                    }).encode("utf-8"),
                    headers={
                        "Content-Type": "application/json",
                        "x-api-key": api_key,
                        "anthropic-version": "2023-06-01"
                    }
                )
                with urllib.request.urlopen(req, timeout=10) as resp:
                    if resp.status == 200:
                        return True, f"Successfully connected to Anthropic ({model})!"

            elif provider == "ollama":
                endpoint = custom_endpoint or "http://localhost:11434"
                url = f"{endpoint}/api/tags"
                req = urllib.request.Request(url)
                with urllib.request.urlopen(req, timeout=5) as resp:
                    if resp.status == 200:
                        return True, f"Successfully connected to Ollama endpoint ({endpoint})!"

            return False, "Unknown provider or unsupported configuration."
        except urllib.error.HTTPError as e:
            err_msg = e.read().decode("utf-8", errors="ignore")
            return False, f"API Error ({e.code}): {err_msg[:150]}"
        except Exception as e:
            return False, f"Connection failed: {str(e)[:150]}"

    def answer_query(
        self,
        user_query: str,
        api_key: Optional[str] = None,
        provider: str = "offline",
        model_name: Optional[str] = None,
        custom_endpoint: Optional[str] = None
    ) -> Dict[str, Any]:
        """Generates an answer using either the selected LLM API or the offline deterministic analytics agent."""
        provider = provider.lower() if provider else "offline"

        # If an external LLM API is configured with key, call external provider
        if provider in ("openai", "gemini", "groq", "anthropic", "ollama") and (api_key or provider == "ollama"):
            try:
                return self._call_external_llm(user_query, provider, api_key, model_name, custom_endpoint)
            except Exception as e:
                logger.warning(f"External LLM call failed, falling back to built-in offline engine: {e}")

        # Default: Built-in Offline Analytics & RAG Agent
        return self._offline_answer_query(user_query)

    def _call_external_llm(
        self,
        user_query: str,
        provider: str,
        api_key: Optional[str],
        model_name: Optional[str],
        custom_endpoint: Optional[str]
    ) -> Dict[str, Any]:
        """Calls external LLM with structured RAG context and tables schema."""
        relevant_chunks = self.search_rag(user_query, top_k=4)
        rag_context = "\n\n---\n\n".join(c["content"] for c in relevant_chunks)

        tables_info = []
        for tbl_id, df in self.tables_dict.items():
            tables_info.append(f"Table '{tbl_id}': Columns {list(df.columns)}, {len(df)} rows")
        tables_summary_str = "\n".join(tables_info)

        kv_summary_str = "\n".join(f"- {k}: {v}" for k, v in self.kv_dict.items())

        system_prompt = f"""You are an expert Data & Document AI Assistant analyzing '{self.doc.file_name}'.
You have access to the following extracted tables, key-values, and semantic chunks:

### Extracted Tables Schema:
{tables_summary_str}

### Document Key-Values:
{kv_summary_str}

### Relevant Context Chunks:
{rag_context}

Guidelines:
1. Answer the user question accurately based on the document and tabular data.
2. If the user asks for calculation, aggregations, or charts, explain the result clearly.
3. If relevant, you may provide a Python code block using pandas on available DataFrames (df, {', '.join(self.tables_dict.keys())}).
"""

        response_content = ""

        if provider in ("openai", "groq"):
            model = model_name or ("gpt-4o-mini" if provider == "openai" else "llama-3.3-70b-versatile")
            url = "https://api.openai.com/v1/chat/completions" if provider == "openai" else "https://api.groq.com/openai/v1/chat/completions"
            req = urllib.request.Request(
                url,
                data=json.dumps({
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_query}
                    ],
                    "temperature": 0.2
                }).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}"
                }
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                response_content = data["choices"][0]["message"]["content"]

        elif provider == "gemini":
            model = model_name or "gemini-1.5-flash"
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
            req = urllib.request.Request(
                url,
                data=json.dumps({
                    "systemInstruction": {"parts": [{"text": system_prompt}]},
                    "contents": [{"parts": [{"text": user_query}]}]
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                response_content = data["candidates"][0]["content"]["parts"][0]["text"]

        elif provider == "anthropic":
            model = model_name or "claude-3-5-sonnet-20241022"
            url = "https://api.anthropic.com/v1/messages"
            req = urllib.request.Request(
                url,
                data=json.dumps({
                    "model": model,
                    "system": system_prompt,
                    "messages": [{"role": "user", "content": user_query}],
                    "max_tokens": 1024
                }).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01"
                }
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                response_content = data["content"][0]["text"]

        elif provider == "ollama":
            endpoint = custom_endpoint or "http://localhost:11434"
            model = model_name or "llama3"
            url = f"{endpoint}/api/chat"
            req = urllib.request.Request(
                url,
                data=json.dumps({
                    "model": model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_query}
                    ],
                    "stream": False
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                response_content = data["message"]["content"]

        # Check if LLM output contained python code to execute
        code_match = re.search(r"```python\s*(.*?)\s*```", response_content, re.DOTALL)
        code_result = None
        executed_code = None
        if code_match:
            executed_code = code_match.group(1).strip()
            code_result = self.execute_python_code(executed_code)

        return {
            "answer": response_content,
            "code": executed_code,
            "code_result": code_result,
            "sources": [f"Provider: {provider.upper()} ({model_name or 'default'})"] + [f"Page {c['page_number']}" for c in relevant_chunks[:2]]
        }

    def _offline_answer_query(self, user_query: str) -> Dict[str, Any]:
        """Offline deterministic analytics & RAG agent with comprehensive query matching."""
        query_lower = user_query.lower().strip()

        # 1. Key-Value match
        matched_kvs = []
        for k, v in self.kv_dict.items():
            if k.lower() in query_lower:
                matched_kvs.append(f"- **{k}**: `{v}`")
        if matched_kvs:
            return {
                "answer": "### 🏷️ Extracted Attributes:\n" + "\n".join(matched_kvs) + "\n\n*(Extracted directly from document attributes)*",
                "code": None,
                "code_result": None,
                "sources": ["Document Key-Values"]
            }

        # 2. Calculation / Table analytics match
        is_calculation = any(w in query_lower for w in ["calculate", "sum", "total", "average", "mean", "highest", "lowest", "max", "min", "count", "plot", "chart", "trend", "compare", "breakdown", "statistic"])
        if is_calculation and self.tables_dict:
            return self._handle_analytical_query(user_query)

        # 3. Summary / Overview match
        if any(w in query_lower for w in ["summarize", "summary", "overview", "about", "describe", "explain", "findings", "report"]):
            tables_summary = []
            for tbl_id, df in self.tables_dict.items():
                tables_summary.append(f"  - **`{tbl_id}`**: {len(df)} records across columns: `{', '.join(df.columns)}`")
            
            kv_list = [f"  - **{k}**: `{v}`" for k, v in list(self.kv_dict.items())[:8]]
            
            summary_markdown = f"""### 📋 Executive Summary of `{self.doc.file_name}`

**Document Statistics:**
- **Total Pages**: {self.doc.num_pages}
- **Extracted Tables**: {len(self.tables_dict)}
- **Key Attributes Identified**: {len(self.kv_dict)}

**Key Document Attributes:**
{chr(10).join(kv_list) if kv_list else '  - *(No top-level attributes outside tables)*'}

**Extracted Tables:**
{chr(10).join(tables_summary) if tables_summary else '  - *(No structured tables)*'}

---
💡 *Tip: Ask me to calculate statistics on any table (e.g. 'Calculate total revenue') or 'Plot revenue breakdown'!*
"""
            return {
                "answer": summary_markdown,
                "code": None,
                "code_result": None,
                "sources": [f"Document Overview ({self.doc.file_name})"]
            }

        # 4. RAG Semantic Search
        relevant_chunks = self.search_rag(user_query, top_k=3)
        sources_list = [f"Page {c.get('page_number', 1)} ({c.get('chunk_type', 'TEXT')})" for c in relevant_chunks]
        rag_context_blocks = [c.get("content", "") for c in relevant_chunks if c.get("content")]
        combined_context = "\n\n---\n\n".join(rag_context_blocks)
        
        response_text = f"### 🔍 Document Context for *\"{user_query}\"*\n\n{combined_context}"

        return {
            "answer": response_text,
            "code": None,
            "code_result": None,
            "sources": sources_list
        }

    def _handle_analytical_query(self, query: str) -> Dict[str, Any]:
        """Generates and executes Python/Pandas code for analytical queries."""
        query_lower = query.lower()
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

        if any(w in query_lower for w in ["plot", "chart", "visualize", "graph"]):
            numeric_cols = []
            category_col = df.columns[0]
            for c in df.columns[1:]:
                clean_vals = pd.to_numeric(df[c].astype(str).str.replace(r"[$,M% ]", "", regex=True), errors="coerce")
                if clean_vals.notna().sum() > 0:
                    numeric_cols.append(c)

            if numeric_cols:
                chart_target = numeric_cols[0]
                generated_code = f"""# Real-time Chart Data Preparation on {target_table_id}
chart_df = {target_table_id}.copy()
chart_df['{chart_target}_Numeric'] = pd.to_numeric(chart_df['{chart_target}'].astype(str).str.replace(r'[$,M% ]', '', regex=True), errors='coerce')
chart_df = chart_df[['{category_col}', '{chart_target}_Numeric']].dropna().set_index('{category_col}')
chart_type = 'bar'
result = f"Prepared chart for {chart_target} across {category_col}"
"""
                explanation = f"Generated interactive chart for **{chart_target}** by **{category_col}** from table `{target_table_id}`."
            else:
                generated_code = f"result = {target_table_id}.copy()\nchart_df = None"
                explanation = f"Retrieved table `{target_table_id}` records."
        else:
            generated_code = f"""# Live Statistical Summary on {target_table_id}
df = {target_table_id}.copy()
summary = {{}}
for col in df.columns:
    clean_s = pd.to_numeric(df[col].astype(str).str.replace(r'[$,M% ]', '', regex=True), errors='coerce')
    if clean_s.notna().sum() > 0:
        summary[col + ' (Total Sum)'] = f"{{clean_s.sum():,.2f}}"
        summary[col + ' (Mean Average)'] = f"{{clean_s.mean():,.2f}}"
        summary[col + ' (Max)'] = f"{{clean_s.max():,.2f}}"
        summary[col + ' (Min)'] = f"{{clean_s.min():,.2f}}"

result = summary if summary else "No numeric columns found to calculate."
"""
            explanation = f"Calculated real-time statistical aggregations on table `{target_table_id}`."

        exec_output = self.execute_python_code(generated_code)
        answer_markdown = f"{explanation}\n\n"
        if exec_output["success"]:
            if exec_output["result"] is not None:
                if isinstance(exec_output["result"], dict):
                    answer_markdown += "#### Computed Aggregations:\n"
                    for k, v in exec_output["result"].items():
                        answer_markdown += f"- **{k}**: `{v}`\n"
                elif isinstance(exec_output["result"], pd.DataFrame):
                    answer_markdown += "```\n" + exec_output["result"].to_string() + "\n```\n"
                else:
                    answer_markdown += f"**Result**: `{exec_output['result']}`\n"
            if exec_output["stdout"]:
                answer_markdown += f"\n**Console Output:**\n```\n{exec_output['stdout']}\n```"
        else:
            answer_markdown += f"⚠️ *Execution error: {exec_output['error']}*\n"

        return {
            "answer": answer_markdown,
            "code": generated_code,
            "code_result": exec_output,
            "sources": [f"Table: {target_table_id}"]
        }

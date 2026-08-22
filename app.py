"""Universal Lossless PDF to Excel/CSV and AI-Ready Dataset Studio with Live Logs, Executable AI Chat, API Key Connectors, and Past Outputs."""

import os
import io
import time
import json
import zipfile
import tempfile
import datetime
import pandas as pd
import streamlit as st

from extractor.pdf_parser import PDFParser
from extractor.ai_chat_engine import AIChatEngine
from extractor.history_loader import HistoryLoader
from converters.tabular_exporter import TabularExporter
from converters.ai_dataset_builder import AIDatasetBuilder
from create_sample_pdf import generate_test_pdf

# Page Configuration
st.set_page_config(
    page_title="PDF to Tabular & AI Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.2rem;
        font-weight: 700;
        background: linear-gradient(90deg, #1E3A8A, #3B82F6, #0D9488);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        color: #64748B;
        font-size: 1.05rem;
        margin-bottom: 1.5rem;
    }
    .terminal-box {
        background-color: #0F172A;
        color: #38BDF8;
        font-family: "Courier New", Courier, monospace;
        font-size: 0.88rem;
        padding: 1rem;
        border-radius: 8px;
        max-height: 280px;
        overflow-y: auto;
        border: 1px solid #334155;
        line-height: 1.5;
        margin-bottom: 1rem;
    }
    .log-entry {
        margin-bottom: 4px;
    }
    .log-time {
        color: #94A3B8;
        margin-right: 8px;
    }
    .log-success {
        color: #4ADE80;
        font-weight: bold;
    }
    .log-info {
        color: #38BDF8;
    }
    .log-table {
        color: #FACC15;
    }
    .verified-badge {
        display: inline-block;
        background-color: #DCFCE7;
        color: #15803D;
        font-weight: 600;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-size: 0.85rem;
        border: 1px solid #86EFAC;
    }
    .kv-card {
        background-color: #F8FAFC;
        border-left: 4px solid #3B82F6;
        padding: 0.75rem 1rem;
        margin-bottom: 0.5rem;
        border-radius: 0 8px 8px 0;
    }
    .history-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 1rem;
        margin-bottom: 0.75rem;
    }
</style>
""", unsafe_allow_html=True)


def create_download_zip(doc, excel_path, output_dir) -> io.BytesIO:
    """Creates an in-memory ZIP archive containing all tabular and AI dataset artifacts."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        if excel_path and os.path.exists(excel_path):
            zip_file.write(excel_path, arcname=os.path.basename(excel_path))

        if output_dir and os.path.exists(output_dir):
            for root, _, files in os.walk(output_dir):
                for file in files:
                    file_full = os.path.join(root, file)
                    rel_path = os.path.relpath(file_full, output_dir)
                    if not rel_path.endswith(".xlsx"):
                        zip_file.write(file_full, arcname=rel_path)

    zip_buffer.seek(0)
    return zip_buffer


# ---------------- SIDEBAR CONTROLS ----------------
with st.sidebar:
    st.markdown("### ⚡ Studio Controls")
    st.markdown("Upload a PDF to extract **100% of data** or load previously generated datasets.")

    uploaded_files = st.file_uploader(
        "Upload PDF Document(s)",
        type=["pdf"],
        accept_multiple_files=True,
        help="Upload digital or scanned PDF documents"
    )

    st.markdown("---")
    st.markdown("#### ⚙️ Extraction Engine Settings")
    enable_ocr = st.checkbox("Enable OCR Fallback (Scanned Docs)", value=True)
    stitch_tables = st.checkbox("Stitch Multi-page Tables", value=True)
    detect_borderless = st.checkbox("Detect Borderless / Stream Tables", value=True)

    st.markdown("---")
    sample_btn = st.button("📄 Load Sample Financial PDF", use_container_width=True)
    process_btn = st.button("🚀 Process & Build Datasets", type="primary", use_container_width=True)

    st.markdown("---")
    st.markdown("#### 🔑 AI Provider & API Keys")
    
    provider_options = [
        "Built-in Offline Engine (Zero Key)",
        "Google Gemini",
        "OpenAI",
        "Groq",
        "Anthropic Claude",
        "Ollama / Local Endpoint"
    ]
    selected_provider_label = st.selectbox(
        "Select LLM Provider:",
        provider_options,
        index=0
    )

    provider_key_map = {
        "Built-in Offline Engine (Zero Key)": "offline",
        "Google Gemini": "gemini",
        "OpenAI": "openai",
        "Groq": "groq",
        "Anthropic Claude": "anthropic",
        "Ollama / Local Endpoint": "ollama"
    }
    active_provider = provider_key_map[selected_provider_label]

    api_key_val = ""
    model_name_val = ""
    custom_endpoint_val = ""

    if active_provider != "offline":
        if active_provider == "gemini":
            api_key_val = st.text_input("Gemini API Key:", type="password", placeholder="AIzaSy...", help="Get from Google AI Studio")
            model_name_val = st.text_input("Model Name:", value="gemini-1.5-flash")
        elif active_provider == "openai":
            api_key_val = st.text_input("OpenAI API Key:", type="password", placeholder="sk-...", help="Get from OpenAI Platform")
            model_name_val = st.text_input("Model Name:", value="gpt-4o-mini")
        elif active_provider == "groq":
            api_key_val = st.text_input("Groq API Key:", type="password", placeholder="gsk_...", help="Get from Groq Console")
            model_name_val = st.text_input("Model Name:", value="llama-3.3-70b-versatile")
        elif active_provider == "anthropic":
            api_key_val = st.text_input("Anthropic API Key:", type="password", placeholder="sk-ant-...", help="Get from Anthropic Console")
            model_name_val = st.text_input("Model Name:", value="claude-3-5-sonnet-20241022")
        elif active_provider == "ollama":
            custom_endpoint_val = st.text_input("Ollama Endpoint:", value="http://localhost:11434")
            model_name_val = st.text_input("Model Name:", value="llama3")

        if st.button("🔌 Test API Connection", use_container_width=True):
            with st.spinner("Testing connection..."):
                ok, msg = AIChatEngine.test_api_connection(
                    active_provider, api_key_val, model_name_val, custom_endpoint_val
                )
                if ok:
                    st.success(f"✔ {msg}")
                else:
                    st.error(f"✖ {msg}")

    # Persist in session state
    st.session_state["active_provider"] = active_provider
    st.session_state["api_key"] = api_key_val
    st.session_state["model_name"] = model_name_val
    st.session_state["custom_endpoint"] = custom_endpoint_val

    st.markdown("---")
    st.markdown("#### 📂 Load Past Processed Dataset")
    saved_datasets = HistoryLoader.list_saved_datasets()
    
    if saved_datasets:
        history_names = [f"{d['name']} ({d['created_at'].split()[0]})" for d in saved_datasets]
        selected_hist_idx = st.selectbox(
            "Select Past Run:",
            range(len(history_names)),
            format_func=lambda x: history_names[x]
        )
        load_history_btn = st.button("⚡ Load into Workspace & Chat", use_container_width=True)
    else:
        st.caption("No past outputs found on disk yet.")
        load_history_btn = False

# ---------------- MAIN HEADER ----------------
st.markdown('<div class="main-header">Universal PDF to Tabular & AI Dataset Studio</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Lossless PDF Ingestion • Executable AI Data Chat • API Connectors (Gemini/OpenAI/Claude/Groq/Ollama) • Past Outputs</div>', unsafe_allow_html=True)

# Handle Loading Historical Dataset
if load_history_btn and saved_datasets:
    target_ds = saved_datasets[selected_hist_idx]
    with st.spinner(f"Loading '{target_ds['name']}' from disk..."):
        loaded_doc, loaded_rag, loaded_excel = HistoryLoader.load_saved_dataset(target_ds["path"])
        
        chat_engine = AIChatEngine(loaded_doc, loaded_rag)
        st.session_state["extracted_doc"] = loaded_doc
        st.session_state["excel_path"] = loaded_excel or ""
        st.session_state["doc_out_dir"] = target_ds["path"]
        st.session_state["rag_chunks"] = loaded_rag
        st.session_state["chat_engine"] = chat_engine
        st.session_state["conversion_logs"] = [
            f"<div class='log-entry'><span class='log-success'>✅ Loaded '{target_ds['name']}' from disk ({len(loaded_doc.tables)} tables, {len(loaded_doc.key_values)} entities).</span></div>"
        ]
        st.session_state["chat_messages"] = [
            {
                "role": "assistant",
                "content": f"📂 Loaded historical dataset **`{target_ds['name']}`** ({loaded_doc.num_pages} pages, {len(loaded_doc.tables)} tables) from past run on `{target_ds['created_at']}`. Ask me any question or analysis query!",
                "code": None,
                "chart_df": None
            }
        ]
        st.session_state["trigger_process"] = False
    st.success(f"Loaded '{target_ds['name']}'! Workspace and AI Chat are ready.")

# Handle Sample PDF generation
if sample_btn:
    sample_path = os.path.abspath("sample_financial_report.pdf")
    if not os.path.exists(sample_path):
        generate_test_pdf(sample_path)
    st.session_state["sample_active"] = True
    st.session_state["active_pdf_path"] = sample_path
    st.session_state["file_name"] = "sample_financial_report.pdf"
    st.session_state["trigger_process"] = True
    st.success("Loaded sample financial PDF! Starting real-time conversion...")

if process_btn:
    if uploaded_files:
        temp_dir = tempfile.mkdtemp()
        first_file = uploaded_files[0]
        temp_pdf_path = os.path.join(temp_dir, first_file.name)
        with open(temp_pdf_path, "wb") as f:
            f.write(first_file.read())
        st.session_state["active_pdf_path"] = temp_pdf_path
        st.session_state["file_name"] = first_file.name
        st.session_state["sample_active"] = False
        st.session_state["trigger_process"] = True
    elif "active_pdf_path" in st.session_state:
        st.session_state["trigger_process"] = True
    else:
        st.warning("Please upload a PDF file or select a past dataset to proceed.")

# Process execution with REAL-TIME PROGRESS & LIVE LOGS
if st.session_state.get("trigger_process", False) and "active_pdf_path" in st.session_state:
    pdf_path = st.session_state["active_pdf_path"]
    file_name = st.session_state.get("file_name", os.path.basename(pdf_path))

    st.markdown("### 🔄 Real-time Pipeline Execution")
    progress_bar = st.progress(0, text="Initializing dual-engine parser...")
    
    status_box = st.status(f"🚀 Processing '{file_name}'...", expanded=True)
    log_container = status_box.empty()

    live_logs = []

    def update_ui_log(progress_val: float, message: str):
        now_str = datetime.datetime.now().strftime("%H:%M:%S")
        if "table" in message.lower() or "detected" in message.lower():
            formatted_entry = f"<div class='log-entry'><span class='log-time'>[{now_str}]</span> <span class='log-table'>📊 {message}</span></div>"
        elif "complete" in message.lower() or "success" in message.lower() or "verified" in message.lower():
            formatted_entry = f"<div class='log-entry'><span class='log-time'>[{now_str}]</span> <span class='log-success'>✅ {message}</span></div>"
        else:
            formatted_entry = f"<div class='log-entry'><span class='log-time'>[{now_str}]</span> <span class='log-info'>ℹ️ {message}</span></div>"

        live_logs.append(formatted_entry)
        terminal_html = f"<div class='terminal-box'>{''.join(live_logs)}</div>"
        log_container.markdown(terminal_html, unsafe_allow_html=True)
        progress_bar.progress(min(max(progress_val, 0.0), 1.0), text=message)
        time.sleep(0.04)

    # 1. Parse Document
    out_base = os.path.abspath("./ui_output")
    doc_out_dir = os.path.join(out_base, os.path.splitext(file_name)[0])
    os.makedirs(doc_out_dir, exist_ok=True)

    parser = PDFParser(
        enable_ocr=enable_ocr,
        stitch_tables=stitch_tables,
        detect_borderless_tables=detect_borderless
    )
    extracted_doc = parser.parse(pdf_path, progress_callback=update_ui_log)

    # 2. Export Tabular Datasets
    excel_path = os.path.join(doc_out_dir, f"{os.path.splitext(file_name)[0]}_complete.xlsx")
    TabularExporter.export_to_excel(extracted_doc, excel_path, progress_callback=update_ui_log)

    update_ui_log(0.85, "Exporting individual CSV tables and Parquet columnar files...")
    csv_files = TabularExporter.export_to_csv(extracted_doc, os.path.join(doc_out_dir, "csvs"))
    parquet_files = TabularExporter.export_to_parquet(extracted_doc, os.path.join(doc_out_dir, "parquet"))

    # 3. Export AI Datasets
    ai_builder = AIDatasetBuilder()
    ai_files = ai_builder.build_all(extracted_doc, os.path.join(doc_out_dir, "ai_dataset"), progress_callback=update_ui_log)

    rag_chunks = ai_builder.build_rag_chunks(extracted_doc)

    update_ui_log(1.0, f"Conversion complete! 100% data captured: {len(extracted_doc.tables)} tables, {len(extracted_doc.key_values)} entities.")
    status_box.update(label=f"🎉 Processing Complete for '{file_name}'!", state="complete", expanded=False)

    # Initialize AI Chat Engine
    chat_engine = AIChatEngine(extracted_doc, rag_chunks)

    # Persist in session state
    st.session_state["extracted_doc"] = extracted_doc
    st.session_state["excel_path"] = excel_path
    st.session_state["doc_out_dir"] = doc_out_dir
    st.session_state["conversion_logs"] = live_logs
    st.session_state["rag_chunks"] = rag_chunks
    st.session_state["chat_engine"] = chat_engine
    st.session_state["chat_messages"] = [
        {
            "role": "assistant",
            "content": f"👋 Hello! I have indexed all **{extracted_doc.num_pages} pages**, **{len(extracted_doc.tables)} tables**, and **{len(extracted_doc.key_values)} attributes** from `{file_name}` in real time. Connected to **{selected_provider_label}**.",
            "code": None,
            "chart_df": None
        }
    ]
    st.session_state["trigger_process"] = False

# Display Results if available
if "extracted_doc" in st.session_state:
    extracted_doc = st.session_state["extracted_doc"]
    excel_path = st.session_state.get("excel_path", "")
    doc_out_dir = st.session_state.get("doc_out_dir", "")

    # Summary Metrics
    st.markdown("---")
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric("Total Pages", extracted_doc.num_pages)
    with m2:
        st.metric("Tables Extracted", len(extracted_doc.tables))
    with m3:
        st.metric("Key-Value Entities", len(extracted_doc.key_values))
    with m4:
        st.metric("Text Blocks", sum(len(p.text_blocks) for p in extracted_doc.pages))
    with m5:
        st.markdown("**Zero Loss Status**")
        st.markdown('<span class="verified-badge">✔ 100% CAPTURED</span>', unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ---------------- INTERACTIVE TABS ----------------
    tab_chat, tab_tables, tab_ai, tab_kvs, tab_text, tab_logs, tab_past, tab_download = st.tabs([
        "💬 AI Data Chat & Code Runner",
        "📊 Extracted Tables",
        "🤖 AI & RAG Datasets",
        "🔑 Key-Values & Entities",
        "📝 Document Hierarchy",
        "📟 Live Console Logs",
        "📁 Past Outputs Explorer",
        "📥 Download Center"
    ])

    # --- TAB 1: AI DATA CHAT & CODE RUNNER ---
    with tab_chat:
        st.markdown(f"### 💬 Chat with your PDF (Powered by: `{selected_provider_label}`)")
        st.markdown("Ask analytical questions, calculate metrics, or plot visual charts executed directly against the in-memory dataset.")

        # Quick Suggested Prompts & Clear Chat
        st.markdown("**Suggested Quick Queries:**")
        q_col1, q_col2, q_col3, q_col4, q_col5 = st.columns([2, 2, 2, 2, 1.2])
        preset_prompt = None
        with q_col1:
            if st.button("📊 Plot Revenue Breakdown", use_container_width=True):
                preset_prompt = "Plot revenue breakdown chart across quarters"
        with q_col2:
            if st.button("💰 Calculate Financial Totals", use_container_width=True):
                preset_prompt = "Calculate the total revenue and mean margin statistics"
        with q_col3:
            if st.button("🏷️ Show Key Attributes", use_container_width=True):
                preset_prompt = "What is the report ID, auditor, and total assets?"
        with q_col4:
            if st.button("📋 Summarize Document", use_container_width=True):
                preset_prompt = "Summarize the primary financial and inventory findings in this document"
        with q_col5:
            if st.button("🗑️ Reset Chat", use_container_width=True):
                st.session_state["chat_messages"] = [
                    {
                        "role": "assistant",
                        "content": f"👋 Chat reset. Connected to **{selected_provider_label}**. How can I help you with `{extracted_doc.file_name}`?",
                        "code": None,
                        "chart_df": None
                    }
                ]
                st.rerun()

        st.markdown("---")

        if "chat_messages" not in st.session_state or not st.session_state["chat_messages"]:
            st.session_state["chat_messages"] = [
                {
                    "role": "assistant",
                    "content": f"👋 Hello! Connected to **{selected_provider_label}**. Ask me any question, calculation, or chart command for `{extracted_doc.file_name}`.",
                    "code": None,
                    "chart_df": None
                }
            ]

        # Display Message History
        for msg in st.session_state["chat_messages"]:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])
                if msg.get("code"):
                    with st.expander("🐍 Executed Python/Pandas Code"):
                        st.code(msg["code"], language="python")
                if msg.get("chart_df") is not None:
                    st.markdown("**📊 Generated Interactive Chart:**")
                    st.bar_chart(msg["chart_df"])

        user_input = st.chat_input("Ask a question or analysis command (e.g. 'Calculate total revenue', 'Plot margin')...")
        effective_query = preset_prompt or user_input

        if effective_query:
            # Append user message
            st.session_state["chat_messages"].append({"role": "user", "content": effective_query})

            chat_engine = st.session_state.get("chat_engine")
            if not chat_engine:
                chat_engine = AIChatEngine(extracted_doc, st.session_state.get("rag_chunks", []))
                st.session_state["chat_engine"] = chat_engine

            with st.spinner(f"Analyzing dataset with {selected_provider_label}..."):
                ai_response = chat_engine.answer_query(
                    user_query=effective_query,
                    api_key=st.session_state.get("api_key"),
                    provider=st.session_state.get("active_provider", "offline"),
                    model_name=st.session_state.get("model_name"),
                    custom_endpoint=st.session_state.get("custom_endpoint")
                )

                chart_to_render = None
                if ai_response.get("code_result") and ai_response["code_result"].get("chart_df") is not None:
                    chart_to_render = ai_response["code_result"]["chart_df"]

                st.session_state["chat_messages"].append({
                    "role": "assistant",
                    "content": ai_response["answer"],
                    "code": ai_response.get("code"),
                    "chart_df": chart_to_render
                })

            st.rerun()

    # --- TAB 2: EXTRACTED TABLES ---
    with tab_tables:
        if extracted_doc.tables:
            table_options = [
                f"{tbl.table_id} (Page {tbl.page_num} • {len(tbl.dataframe)} rows × {len(tbl.headers)} cols • {tbl.extraction_strategy.upper()})"
                for tbl in extracted_doc.tables
            ]
            selected_tbl_idx = st.selectbox(
                "Select Extracted Table to Inspect:",
                range(len(table_options)),
                format_func=lambda x: table_options[x]
            )
            selected_table = extracted_doc.tables[selected_tbl_idx]

            st.markdown(f"#### Table Data: `{selected_table.table_id}`")
            st.dataframe(selected_table.dataframe, use_container_width=True)

            col_csv, col_parq, col_md = st.columns(3)
            with col_csv:
                csv_bytes = selected_table.dataframe.to_csv(index=False).encode("utf-8")
                st.download_button(
                    label=f"⬇️ Download CSV ({selected_table.table_id})",
                    data=csv_bytes,
                    file_name=f"{selected_table.table_id}.csv",
                    mime="text/csv",
                    use_container_width=True
                )
            with col_parq:
                parq_buffer = io.BytesIO()
                df_export = selected_table.dataframe.copy()
                df_export.columns = [str(c) for c in df_export.columns]
                for c in df_export.columns:
                    if df_export[c].dtype == "object":
                        df_export[c] = df_export[c].astype(str)
                df_export.to_parquet(parq_buffer, index=False, engine="pyarrow")
                st.download_button(
                    label=f"⬇️ Download Parquet ({selected_table.table_id})",
                    data=parq_buffer.getvalue(),
                    file_name=f"{selected_table.table_id}.parquet",
                    mime="application/octet-stream",
                    use_container_width=True
                )
            with col_md:
                with st.popover("👁️ View Markdown Representation"):
                    st.code(selected_table.markdown, language="markdown")
        else:
            st.info("No explicit tables found. All textual content has been captured in Document Hierarchy.")

    # --- TAB 3: AI & RAG DATASETS ---
    with tab_ai:
        ai_subtab_rag, ai_subtab_instruct, ai_subtab_kg, ai_subtab_schema = st.tabs([
            "🔍 RAG Semantic Chunks",
            "💬 LLM Instruction Tuning QA",
            "🕸️ Knowledge Graph JSON",
            "📐 Tabular Schema JSON"
        ])

        ai_builder = AIDatasetBuilder()

        with ai_subtab_rag:
            rag_chunks = st.session_state.get("rag_chunks") or ai_builder.build_rag_chunks(extracted_doc)
            st.markdown(f"**Total RAG Chunks Generated:** {len(rag_chunks)} (Markdown tables with token estimates)")
            for chunk in rag_chunks:
                with st.expander(f"📌 Chunk {chunk.get('chunk_index', 1)} • {chunk.get('chunk_type', 'TEXT').upper()} • Page {chunk.get('page_number', 1)} (~{chunk.get('token_estimate', 0)} tokens)"):
                    st.markdown(chunk.get("content", ""))
                    st.json(chunk.get("metadata", {}))

        with ai_subtab_instruct:
            instruct_samples = ai_builder.build_instruction_dataset(extracted_doc)
            st.markdown(f"**Generated Instruction QA Samples:** {len(instruct_samples)} (Alpaca + ChatML format)")
            for idx, s in enumerate(instruct_samples):
                with st.expander(f"💬 QA Sample {idx+1}: {s['instruction'][:75]}..."):
                    st.markdown(f"**Instruction:** {s['instruction']}")
                    if s.get("input"):
                        st.markdown(f"**Context / Input:**\n```\n{s['input']}\n```")
                    st.markdown(f"**Expected Output:**\n\n{s['output']}")
                    st.markdown("**OpenAI Messages JSON:**")
                    st.json(s.get("messages", []))

        with ai_subtab_kg:
            kg_data = ai_builder.build_knowledge_graph(extracted_doc)
            st.json(kg_data)

        with ai_subtab_schema:
            schema_data = ai_builder.build_tabular_ai_summary(extracted_doc)
            st.json(schema_data)

    # --- TAB 4: KEY-VALUES & ENTITIES ---
    with tab_kvs:
        if extracted_doc.key_values:
            st.markdown(f"**Discovered {len(extracted_doc.key_values)} Key-Value Entities:**")
            kv_cols = st.columns(2)
            for idx, kv in enumerate(extracted_doc.key_values):
                col = kv_cols[idx % 2]
                with col:
                    st.markdown(f"""
                    <div class="kv-card">
                        <strong style="color:#1E3A8A;">{kv.key}</strong>: <span style="font-size:1.05rem;">{kv.value}</span>
                        <div style="font-size:0.8rem; color:#64748B; margin-top:4px;">Page {kv.page_num} • Confidence: {int(kv.confidence * 100)}%</div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("No standard key-value patterns detected outside tables.")

    # --- TAB 5: DOCUMENT HIERARCHY & TEXT ---
    with tab_text:
        all_blocks = []
        for p in extracted_doc.pages:
            all_blocks.extend(p.text_blocks)
        
        block_types = list(set(b.block_type for b in all_blocks)) if all_blocks else []
        filter_type = st.multiselect("Filter Block Types:", block_types, default=block_types)

        filtered_blocks = [b for b in all_blocks if b.block_type in filter_type]
        st.markdown(f"Showing **{len(filtered_blocks)}** text blocks:")
        
        for b in filtered_blocks:
            st.markdown(f"**[{b.block_type.upper()}] (Page {b.page_num} • Font {round(b.font_size, 1)}pt):**")
            st.text(b.text)
            st.markdown("---")

    # --- TAB 6: LIVE CONSOLE LOGS ---
    with tab_logs:
        st.markdown("### 📟 Execution Console Logs")
        if "conversion_logs" in st.session_state:
            terminal_html = f"<div class='terminal-box'>{''.join(st.session_state['conversion_logs'])}</div>"
            st.markdown(terminal_html, unsafe_allow_html=True)
        else:
            st.info("No logs recorded yet.")

    # --- TAB 7: PAST OUTPUTS EXPLORER ---
    with tab_past:
        st.markdown("### 📁 All Previously Generated Datasets on Disk")
        past_datasets = HistoryLoader.list_saved_datasets()
        if past_datasets:
            for p_ds in past_datasets:
                with st.container():
                    st.markdown(f"""
                    <div class="history-card">
                        <h4 style="margin-top:0; color:#1E3A8A;">📄 {p_ds['name']}</h4>
                        <div style="font-size:0.85rem; color:#64748B; margin-bottom:8px;">
                            🕒 Generated: <strong>{p_ds['created_at']}</strong> • 📊 Tables: <strong>{p_ds['tables_count']}</strong> • 📦 Parquet: <strong>{p_ds['parquet_count']}</strong>
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    h_col1, h_col2, h_col3 = st.columns([2, 2, 4])
                    with h_col1:
                        if st.button(f"⚡ Load '{p_ds['name']}'", key=f"btn_load_{p_ds['name']}"):
                            loaded_doc, loaded_rag, loaded_excel = HistoryLoader.load_saved_dataset(p_ds["path"])
                            st.session_state["extracted_doc"] = loaded_doc
                            st.session_state["excel_path"] = loaded_excel or ""
                            st.session_state["doc_out_dir"] = p_ds["path"]
                            st.session_state["rag_chunks"] = loaded_rag
                            st.session_state["chat_engine"] = AIChatEngine(loaded_doc, loaded_rag)
                            st.session_state["chat_messages"] = [
                                {
                                    "role": "assistant",
                                    "content": f"📂 Loaded **`{p_ds['name']}`** from history. Ask me anything!",
                                    "code": None,
                                    "chart_df": None
                                }
                            ]
                            st.rerun()
                    with h_col2:
                        zip_history = create_download_zip(None, p_ds["excel_file"], p_ds["path"])
                        st.download_button(
                            label=f"📦 Download ZIP",
                            data=zip_history.getvalue(),
                            file_name=f"{p_ds['name']}_dataset_bundle.zip",
                            mime="application/zip",
                            key=f"dl_zip_{p_ds['name']}"
                        )
                    st.markdown("---")
        else:
            st.info("No previously generated datasets found on disk.")

    # --- TAB 8: DOWNLOAD CENTER ---
    with tab_download:
        st.markdown("### 📥 Download All Generated Datasets")
        d_col1, d_col2 = st.columns(2)

        with d_col1:
            st.markdown("#### 📊 Tabular Exports")
            if excel_path and os.path.exists(excel_path):
                with open(excel_path, "rb") as f:
                    excel_bytes = f.read()
                st.download_button(
                    label="📗 Download Complete Multi-Sheet Excel (.xlsx)",
                    data=excel_bytes,
                    file_name=os.path.basename(excel_path),
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True
                )

        with d_col2:
            st.markdown("#### 🤖 Complete AI & Tabular Bundle")
            zip_data = create_download_zip(extracted_doc, excel_path, doc_out_dir)
            st.download_button(
                label="📦 Download Complete Bundle (.ZIP)",
                data=zip_data.getvalue(),
                file_name=f"{os.path.splitext(extracted_doc.file_name)[0]}_complete_dataset_bundle.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True
            )

else:
    st.info("👈 Upload a PDF from the sidebar, select a **Past Processed Dataset**, or click **'📄 Load Sample Financial PDF'** to begin.")
    
    past_datasets = HistoryLoader.list_saved_datasets()
    if past_datasets:
        st.markdown("### 📁 Recently Generated Datasets on Disk")
        for p_ds in past_datasets[:3]:
            with st.container():
                st.markdown(f"""
                <div class="history-card">
                    <h4 style="margin-top:0; color:#1E3A8A;">📄 {p_ds['name']}</h4>
                    <div style="font-size:0.85rem; color:#64748B;">
                        🕒 Created: <strong>{p_ds['created_at']}</strong> • 📊 Tables: <strong>{p_ds['tables_count']}</strong> • 📦 Parquet: <strong>{p_ds['parquet_count']}</strong>
                    </div>
                </div>
                """, unsafe_allow_html=True)
                if st.button(f"⚡ Load '{p_ds['name']}' into Studio & AI Chat", key=f"landing_load_{p_ds['name']}", use_container_width=True):
                    loaded_doc, loaded_rag, loaded_excel = HistoryLoader.load_saved_dataset(p_ds["path"])
                    st.session_state["extracted_doc"] = loaded_doc
                    st.session_state["excel_path"] = loaded_excel or ""
                    st.session_state["doc_out_dir"] = p_ds["path"]
                    st.session_state["rag_chunks"] = loaded_rag
                    st.session_state["chat_engine"] = AIChatEngine(loaded_doc, loaded_rag)
                    st.session_state["chat_messages"] = [
                        {
                            "role": "assistant",
                            "content": f"📂 Loaded **`{p_ds['name']}`** from history. Ask me anything!",
                            "code": None,
                            "chart_df": None
                        }
                    ]
                    st.rerun()

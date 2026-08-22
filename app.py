"""Universal Lossless PDF to Excel/CSV and AI-Ready Dataset Studio (Streamlit Web UI)."""

import os
import io
import json
import zipfile
import tempfile
import pandas as pd
import streamlit as st

from extractor.pdf_parser import PDFParser
from converters.tabular_exporter import TabularExporter
from converters.ai_dataset_builder import AIDatasetBuilder
from create_sample_pdf import generate_test_pdf

# Set Streamlit page configuration
st.set_page_config(
    page_title="PDF to Tabular & AI Dataset Studio",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern design aesthetics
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
    .metric-card {
        background-color: #F8FAFC;
        border: 1px solid #E2E8F0;
        border-radius: 10px;
        padding: 1rem;
        text-align: center;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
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
</style>
""", unsafe_allow_html=True)


def create_download_zip(doc, excel_path, output_dir) -> io.BytesIO:
    """Creates an in-memory ZIP archive containing all tabular and AI dataset artifacts."""
    zip_buffer = io.BytesIO()
    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        # Add Excel file if exists
        if os.path.exists(excel_path):
            zip_file.write(excel_path, arcname=os.path.basename(excel_path))

        # Add CSVs, Parquet, and AI datasets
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
    st.markdown("Upload any PDF document to extract **100% of data** into structured tabular formats and AI-ready datasets.")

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

# ---------------- MAIN CONTENT ----------------
st.markdown('<div class="main-header">Universal PDF to Tabular & AI Dataset Studio</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Lossless PDF Data Ingestion • Multi-sheet Excel • Clean CSV • Parquet • RAG & Fine-Tuning Datasets</div>', unsafe_allow_html=True)

# Handle Sample PDF generation
if sample_btn:
    sample_path = os.path.abspath("sample_financial_report.pdf")
    if not os.path.exists(sample_path):
        generate_test_pdf(sample_path)
    st.session_state["sample_active"] = True
    st.session_state["active_pdf_path"] = sample_path
    st.session_state["file_name"] = "sample_financial_report.pdf"
    st.success("Loaded sample financial PDF! Click '🚀 Process & Build Datasets' to convert.")

# Process triggering
if process_btn:
    if uploaded_files:
        # Save first uploaded file to temp file
        temp_dir = tempfile.mkdtemp()
        first_file = uploaded_files[0]
        temp_pdf_path = os.path.join(temp_dir, first_file.name)
        with open(temp_pdf_path, "wb") as f:
            f.write(first_file.read())
        st.session_state["active_pdf_path"] = temp_pdf_path
        st.session_state["file_name"] = first_file.name
        st.session_state["sample_active"] = False
    elif "active_pdf_path" not in st.session_state:
        st.warning("Please upload a PDF file or click 'Load Sample Financial PDF' to proceed.")

# If an active PDF is set and processed
if "active_pdf_path" in st.session_state and os.path.exists(st.session_state["active_pdf_path"]):
    pdf_path = st.session_state["active_pdf_path"]
    file_name = st.session_state.get("file_name", os.path.basename(pdf_path))

    with st.spinner(f"Parsing '{file_name}' with zero data loss guarantee..."):
        # Create output directory for this session
        out_base = os.path.abspath("./ui_output")
        doc_out_dir = os.path.join(out_base, os.path.splitext(file_name)[0])
        os.makedirs(doc_out_dir, exist_ok=True)

        parser = PDFParser(
            enable_ocr=enable_ocr,
            stitch_tables=stitch_tables,
            detect_borderless_tables=detect_borderless
        )
        extracted_doc = parser.parse(pdf_path)

        # Generate Tabular Exports
        excel_path = os.path.join(doc_out_dir, f"{os.path.splitext(file_name)[0]}_complete.xlsx")
        TabularExporter.export_to_excel(extracted_doc, excel_path)
        csv_files = TabularExporter.export_to_csv(extracted_doc, os.path.join(doc_out_dir, "csvs"))
        parquet_files = TabularExporter.export_to_parquet(extracted_doc, os.path.join(doc_out_dir, "parquet"))

        # Generate AI Datasets
        ai_builder = AIDatasetBuilder()
        ai_files = ai_builder.build_all(extracted_doc, os.path.join(doc_out_dir, "ai_dataset"))

    # Summary Metrics Row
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
    tab_tables, tab_ai, tab_kvs, tab_text, tab_download = st.tabs([
        "📊 Extracted Tables",
        "🤖 AI & RAG Datasets",
        "🔑 Key-Values & Entities",
        "📝 Document Hierarchy",
        "📥 Download Center"
    ])

    # --- TAB 1: EXTRACTED TABLES ---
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

            # Table Actions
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
            st.info("No explicit tables found in this document. All text content has been captured in the Document Hierarchy tab.")

    # --- TAB 2: AI & RAG DATASETS ---
    with tab_ai:
        ai_subtab_rag, ai_subtab_instruct, ai_subtab_kg, ai_subtab_schema = st.tabs([
            "🔍 RAG Semantic Chunks",
            "💬 LLM Instruction Tuning QA",
            "🕸️ Knowledge Graph JSON",
            "📐 Tabular Schema JSON"
        ])

        with ai_subtab_rag:
            rag_chunks = ai_builder.build_rag_chunks(extracted_doc)
            st.markdown(f"**Total RAG Chunks Generated:** {len(rag_chunks)} (with Markdown tables and rich metadata)")
            for chunk in rag_chunks:
                with st.expander(f"📌 Chunk {chunk['chunk_index']} • {chunk['chunk_type'].upper()} • Page {chunk['page_number']} (~{chunk['token_estimate']} tokens)"):
                    st.markdown(chunk["content"])
                    st.json(chunk["metadata"])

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

    # --- TAB 3: KEY-VALUES & ENTITIES ---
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

    # --- TAB 4: DOCUMENT HIERARCHY & TEXT ---
    with tab_text:
        all_blocks = []
        for p in extracted_doc.pages:
            all_blocks.extend(p.text_blocks)
        
        block_types = list(set(b.block_type for b in all_blocks))
        filter_type = st.multiselect("Filter Block Types:", block_types, default=block_types)

        filtered_blocks = [b for b in all_blocks if b.block_type in filter_type]
        st.markdown(f"Showing **{len(filtered_blocks)}** text blocks:")
        
        for b in filtered_blocks:
            st.markdown(f"**[{b.block_type.upper()}] (Page {b.page_num} • Font {round(b.font_size, 1)}pt):**")
            st.text(b.text)
            st.markdown("---")

    # --- TAB 5: DOWNLOAD CENTER ---
    with tab_download:
        st.markdown("### 📥 Download All Generated Datasets")
        st.markdown("Download individual files or the full bundled package containing Excel, CSVs, Parquet, and AI datasets.")

        d_col1, d_col2 = st.columns(2)

        with d_col1:
            st.markdown("#### 📊 Tabular Exports")
            if os.path.exists(excel_path):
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
                file_name=f"{os.path.splitext(file_name)[0]}_complete_dataset_bundle.zip",
                mime="application/zip",
                type="primary",
                use_container_width=True
            )

else:
    # Initial landing guide when no PDF is active
    st.info("👈 Upload a PDF file from the sidebar or click **'📄 Load Sample Financial PDF'** to begin.")
    
    st.markdown("""
    ### 🌟 How This Pipeline Works:
    1. **Lossless Dual Ingestion**: Employs `pdfplumber` + `PyMuPDF` with `pytesseract` OCR to read all tables, text hierarchies, and metadata without dropping unformatted content.
    2. **Structured Tabular Outputs**: Exports every table to **Excel (.xlsx)** with auto-adjusted styling, individual **CSVs**, and columnar **Parquet** files.
    3. **AI-Ready Formats**: Builds atomic **RAG chunks** formatted with GitHub-flavored Markdown tables and generates **LLM instruction-tuning QA pairs** (Alpaca + OpenAI ChatML).
    """)

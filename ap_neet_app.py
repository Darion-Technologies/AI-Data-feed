"""AP NEET UG MBBS & BDS Seat Predictor and Counselling Analytics App.

Powered by:
1. Official Dr. NTR UHS / YSRUHS 2026-27 Provisional Merit List (14,310 verified candidates from ui_output/20260822154846200).
2. Official NMC Seat Matrix: Exactly 7,465 MBBS Seats (803 AIQ + 6,662 State Quota) across 19 Govt Colleges (3,415 seats), 20 Private Colleges (3,800 seats), 2 Deemed/Balance pools (250 seats) + 16 Dental Colleges (1,440 BDS seats).
3. Andhra Pradesh Statutory State Reservation Model & Presidential Order Quotas.
"""

import os
import io
import time
import pandas as pd
import numpy as np
import streamlit as st

from medical_predictor.data_loader import load_merit_dataset, search_candidate
from medical_predictor.seat_matrix import (
    get_seat_matrix_summary,
    get_all_medical_colleges,
    get_all_dental_colleges,
    GOVERNMENT_MEDICAL_COLLEGES,
    PRIVATE_MEDICAL_COLLEGES,
    DEEMED_MEDICAL_COLLEGES,
    DENTAL_COLLEGES
)
from medical_predictor.reservation_rules import RESERVATION_PERCENTAGES
from medical_predictor.prediction_engine import run_full_prediction
from medical_predictor.visualizations import (
    create_rank_score_curve,
    create_category_distribution_chart,
    create_area_distribution_chart,
    create_probability_gauge,
    create_cutoff_comparison_chart
)

# Set page configuration
st.set_page_config(
    page_title="AP NEET UG MBBS & BDS Seat Predictor 2026-27",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling (Rich Dark Glassmorphism)
st.markdown("""
<style>
    .main-header {
        font-size: 2.3rem;
        font-weight: 800;
        background: linear-gradient(90deg, #38BDF8, #818CF8, #34D399);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.2rem;
    }
    .sub-header {
        color: #94A3B8;
        font-size: 1.05rem;
        margin-bottom: 1.2rem;
    }
    .metric-card {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.8), rgba(15, 23, 42, 0.9));
        border: 1px solid rgba(148, 163, 184, 0.15);
        border-radius: 12px;
        padding: 16px;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.25);
        text-align: center;
    }
    .metric-val {
        font-size: 1.8rem;
        font-weight: 700;
        color: #38BDF8;
    }
    .metric-lbl {
        font-size: 0.85rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }
    .verdict-box-green {
        background: linear-gradient(135deg, rgba(6, 78, 59, 0.8), rgba(15, 23, 42, 0.9));
        border: 1px solid #10B981;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .verdict-box-blue {
        background: linear-gradient(135deg, rgba(30, 58, 138, 0.8), rgba(15, 23, 42, 0.9));
        border: 1px solid #3B82F6;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .verdict-box-yellow {
        background: linear-gradient(135deg, rgba(113, 63, 18, 0.8), rgba(15, 23, 42, 0.9));
        border: 1px solid #EAB308;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .verdict-box-orange {
        background: linear-gradient(135deg, rgba(124, 45, 18, 0.8), rgba(15, 23, 42, 0.9));
        border: 1px solid #F97316;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .badge-confirmed {
        background-color: #065F46;
        color: #6EE7B7;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-high {
        background-color: #1E3A8A;
        color: #93C5FD;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-moderate {
        background-color: #713F12;
        color: #FDE047;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-low {
        background-color: #7C2D12;
        color: #FDBA74;
        padding: 4px 10px;
        border-radius: 6px;
        font-weight: 600;
        font-size: 0.85rem;
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner="Loading official AP NEET Merit List & Seat Matrix...")
def get_cached_data():
    """Load cleaned merit list dataset and matrix summary."""
    df = load_merit_dataset()
    summary = get_seat_matrix_summary()
    return df, summary


# Load master data
try:
    df_merit, seat_summary = get_cached_data()
except Exception as e:
    st.error(f"Error loading dataset: {e}")
    st.stop()

# Header Section
st.markdown('<div class="main-header">🩺 Andhra Pradesh NEET UG MBBS & BDS Seat Predictor</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-header">Official Dr. YSRUHS / NTRUHS State Merit Data Engine & National Medical Commission (NMC) Seat Allocation Simulator</div>', unsafe_allow_html=True)

# Top KPI Metric Cards
col1, col2, col3, col4, col5 = st.columns(5)
with col1:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val">{seat_summary['total_mbbs_seats']:,}</div>
        <div class="metric-lbl">Total AP MBBS Seats</div>
    </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val">{seat_summary['total_aiq_mbbs_seats']:,}</div>
        <div class="metric-lbl">All India Quota (AIQ 15%)</div>
    </div>
    """, unsafe_allow_html=True)
with col3:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val">{seat_summary['total_state_mbbs_seats']:,}</div>
        <div class="metric-lbl">State Quota Pool (85%)</div>
    </div>
    """, unsafe_allow_html=True)
with col4:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val">{seat_summary['total_bds_seats']:,}</div>
        <div class="metric-lbl">Total BDS Dental Seats</div>
    </div>
    """, unsafe_allow_html=True)
with col5:
    st.markdown(f"""
    <div class="metric-card">
        <div class="metric-val">{len(df_merit):,}</div>
        <div class="metric-lbl">Verified AP Applicants</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Sidebar Inputs & Navigation
with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/en/thumb/4/41/Flag_of_India.svg/200px-Flag_of_India.svg.png", width=60)
    st.title("🎓 Candidate Profile")
    st.markdown("Select or enter candidate details to run precise category rank & college allotment predictions.")

    input_mode = st.radio(
        "Input Mode:",
        ["🔍 Search Official Merit List", "🧪 Custom Simulator"],
        index=0
    )

    selected_cand = None

    if input_mode == "🔍 Search Official Merit List":
        search_query = st.text_input(
            "Search by NEET Rank / Roll No / Name:",
            value="283",
            placeholder="e.g. 283, 1206202176, GORRELA"
        )
        if search_query:
            results = search_candidate(search_query, df_merit)
            if not results.empty:
                if len(results) == 1:
                    selected_cand = results.iloc[0]
                else:
                    cand_options = {
                        f"Rank #{row['NEET Rank']} | Score {row['NEET Score']} | {row['Name of the Candidate']} ({row['Category']})": idx
                        for idx, row in results.iterrows()
                    }
                    choice = st.selectbox("Select Candidate:", list(cand_options.keys()))
                    selected_cand = results.loc[cand_options[choice]]
            else:
                st.warning("No matching candidates found in the official list. You can switch to 'Custom Simulator'.")

    # Set parameters from selected candidate or defaults
    if selected_cand is not None:
        st.success(f"Loaded: **{selected_cand['Name of the Candidate']}** (Reg: {selected_cand['Registration ID']})")
        neet_rank = int(selected_cand["NEET Rank"])
        neet_score = int(selected_cand["NEET Score"])
        category = str(selected_cand["Category"])
        area = str(selected_cand["Area"])
        gender = str(selected_cand["Gender"])
        ews = str(selected_cand["EWS"])
        minority = str(selected_cand["Minority"])
    else:
        neet_rank = st.number_input("NEET All India Rank (AIR):", min_value=1, max_value=1500000, value=25000, step=100)
        neet_score = st.slider("NEET Score (out of 720):", min_value=100, max_value=720, value=585, step=1)
        category = st.selectbox(
            "Social Category / Sub-caste:",
            ["OC", "BC-A", "BC-B", "BC-C", "BC-D", "BC-E", "SC G-I", "SC G-II", "SC G-III", "ST"],
            index=0
        )
        area = st.selectbox("Local Area (Presidential Order):", ["AU", "SVU", "APNL"], index=0)
        gender = st.selectbox("Gender (33.3% Women Quota):", ["Male", "Female"], index=0)
        ews = st.selectbox("EWS (Economically Weaker Section):", ["No", "Yes"], index=0)
        minority = st.selectbox("Minority Status:", ["Non-Minority", "Muslim", "Christian", "Jain"], index=0)

    st.markdown("---")
    st.markdown("### 🏛️ AP Seat Breakdown")
    st.info(f"""
    • **Govt Colleges**: 19 ({seat_summary['govt_mbbs_seats']:,} Seats)
    • **Private Colleges**: 20 ({seat_summary['pvt_mbbs_seats']:,} Seats)
    • **Deemed / Pool**: 2 ({seat_summary['deemed_mbbs_seats']:,} Seats)
    • **BDS Dental**: 16 ({seat_summary['total_bds_seats']:,} Seats)
    • **AIQ Central**: {seat_summary['total_aiq_mbbs_seats']:,} Seats
    • **State Quota**: {seat_summary['total_state_mbbs_seats']:,} Seats
    """)

# Execute Full Prediction Engine
prediction = run_full_prediction(
    neet_rank=neet_rank,
    neet_score=neet_score,
    category=category,
    area=area,
    gender=gender,
    ews=ews,
    minority=minority,
    df_merit=df_merit
)

standing = prediction["standing"]

# Main Tabs
tab_verdict, tab_colleges, tab_seat_matrix, tab_analytics, tab_export = st.tabs([
    "📊 Admission Verdict & Standing",
    "🏥 College Predictor & Allotment",
    "🏛️ Official Seat Matrix Explorer",
    "📈 Competition & Rank Analytics",
    "📥 Download Dossier"
])

# ==================== TAB 1: ADMISSION VERDICT & STANDING ====================
with tab_verdict:
    # Verdict Box Banner
    box_class = (
        "verdict-box-green" if prediction["verdict_color"] == "green"
        else "verdict-box-blue" if prediction["verdict_color"] == "blue"
        else "verdict-box-yellow" if prediction["verdict_color"] == "yellow"
        else "verdict-box-orange"
    )

    st.markdown(f"""
    <div class="{box_class}">
        <h2 style="margin:0 0 10px 0; font-size:1.6rem; color:#FFFFFF;">{prediction['verdict_title']}</h2>
        <p style="font-size:1.1rem; margin:0; line-height:1.6; color:#F1F5F9;">{prediction['verdict_message']}</p>
    </div>
    """, unsafe_allow_html=True)

    # Merit Standing Metric Highlights
    mcol1, mcol2, mcol3, mcol4, mcol5 = st.columns(5)
    with mcol1:
        st.metric("AP State Merit Rank", f"#{standing['state_merit_rank']:,}", f"Top {100-standing['state_percentile']:.1f}%")
    with mcol2:
        st.metric(f"State {standing['category']} Rank", f"#{standing['state_category_rank']:,}", f"Out of {standing['total_in_category']:,}")
    with mcol3:
        st.metric(f"{standing['area']} Local {standing['category']} Rank", f"#{standing['area_category_rank']:,}", f"Out of {standing['total_in_area_category']:,}")
    with mcol4:
        if standing["gender"] == "Female":
            st.metric("Female Local Rank", f"#{standing['female_area_category_rank']:,}", "33.3% Quota")
        else:
            st.metric("NEET Score", f"{standing['neet_score']}/720", f"AIR #{standing['neet_rank']:,}")
    with mcol5:
        st.metric("Confirmed Govt Seats", f"{prediction['confirmed_govt_count']} Colleges", "High Chance")

    st.markdown("<br>", unsafe_allow_html=True)

    # Two column layout for Gauge & Key Recommendations
    rcol1, rcol2 = st.columns([1, 2])
    with rcol1:
        # Confidence Score
        top_prob = 0
        if prediction["govt_mbbs_predictions"]:
            top_prob = max(c["probability_percentage"] for c in prediction["govt_mbbs_predictions"])
        elif prediction["pvt_mbbs_predictions"]:
            top_prob = max(c["probability_percentage"] for c in prediction["pvt_mbbs_predictions"])
        st.plotly_chart(create_probability_gauge(top_prob), use_container_width=True)

    with rcol2:
        st.markdown("### 📋 Strategic Counselling Guidance (Round 1 & Round 2)")
        if prediction["confirmed_govt_count"] > 0:
            st.success(f"""
            **Recommended Web Options Strategy:**
            1. Place top premier Govt Medical Colleges (**Andhra Medical College, GMC Guntur, SVMC Tirupati, KMC Kurnool**) as your top choices.
            2. Follow with established district medical colleges in your local area (**{standing['area']} Region**).
            3. You have guaranteed admission under the State Convenor Quota (Annual Tuition Fee: **₹15,000/yr**).
            """)
        elif prediction["confirmed_pvt_a_count"] > 0:
            st.info(f"""
            **Recommended Web Options Strategy:**
            1. Fill all Government Medical Colleges first for upgradation sliding in Round 2.
            2. Place Top Private Medical Colleges (**ASRAM Eluru, Narayana Nellore, NRI Guntur, GSL Rajahmundry, PES Kuppam**) in Category-A Convenor Quota.
            3. Government Regulated Fee for Category-A is **₹16,500/year**.
            """)
        else:
            st.warning(f"""
            **Recommended Web Options Strategy:**
            1. Apply for Government Dental Colleges (Vijayawada / Kadapa) for low-cost medical allied careers.
            2. Register for **Category-B (Management Quota / SFI)** counselling via Dr. YSRUHS portal (Fee: ~₹12.0L - 13.2L/year).
            3. Consider top private dental institutes (Sibar, Vishnu, ANIDS).
            """)

    # Cutoff Comparison Chart
    st.markdown("<br>", unsafe_allow_html=True)
    all_colleges_for_chart = prediction["govt_mbbs_predictions"] + prediction["pvt_mbbs_predictions"][:6]
    st.plotly_chart(create_cutoff_comparison_chart(all_colleges_for_chart, standing["neet_rank"], max_colleges=12), use_container_width=True)


# ==================== TAB 2: COLLEGE PREDICTOR & ALLOTMENT ====================
with tab_colleges:
    st.markdown("### 🏥 Real-Time College Admission Predictor")
    st.markdown("Comprehensive evaluation across all 19 Govt Medical Colleges, 20 Private Medical Colleges, Deemed Pools, and 16 Dental Colleges.")

    # Filter Bar
    fcol1, fcol2, fcol3 = st.columns(3)
    with fcol1:
        stream_filter = st.selectbox(
            "Filter by College Type:",
            [
                "All Institutions",
                "Government Medical Colleges (19 Colleges - 3,415 Seats)",
                "Private Medical Colleges (Category-A Convenor - 1,900 Seats)",
                "Private Medical Colleges (Category-B Management - 1,330 Seats)",
                "Deemed Universities (250 Seats)",
                "Dental (BDS) Colleges (16 Colleges - 1,440 Seats)"
            ],
            index=0
        )
    with fcol2:
        region_filter = st.selectbox(
            "Filter by Region:",
            ["All Regions", "AU (Andhra University)", "SVU (Sri Venkateswara University)"],
            index=0
        )
    with fcol3:
        status_filter = st.selectbox(
            "Filter by Admission Probability:",
            ["All Probabilities", "Confirmed Only (🟢)", "High Chance (🔵)", "Moderate / Borderline (🟡)"],
            index=0
        )

    # Collect matching predictions
    col_pool = []
    if "Government Medical" in stream_filter:
        col_pool = prediction["govt_mbbs_predictions"]
    elif "Private Medical Colleges (Category-A" in stream_filter:
        col_pool = prediction["pvt_mbbs_predictions"]
    elif "Private Medical Colleges (Category-B" in stream_filter:
        # Show private colleges with Category-B fees & management cutoffs
        col_pool = [dict(c, calculated_cutoff=int(c["calculated_cutoff"] * 2.2), fee_display=f"₹{c['fee_cat_b']:,}/yr", quota_type="Category-B Management") for c in prediction["pvt_mbbs_predictions"]]
    elif "Deemed" in stream_filter:
        col_pool = prediction["deemed_mbbs_predictions"]
    elif "Dental" in stream_filter:
        col_pool = prediction["bds_predictions"]
    else:
        col_pool = prediction["govt_mbbs_predictions"] + prediction["pvt_mbbs_predictions"] + prediction["bds_predictions"]

    # Apply region filter
    if region_filter != "All Regions":
        target_reg = "AU" if "AU" in region_filter else "SVU"
        col_pool = [c for c in col_pool if c["region"] == target_reg or c["region"] == "AU/SVU"]

    # Apply status filter
    if "Confirmed Only" in status_filter:
        col_pool = [c for c in col_pool if c["probability_status"] == "CONFIRMED"]
    elif "High Chance" in status_filter:
        col_pool = [c for c in col_pool if c["probability_status"] in ["CONFIRMED", "HIGH CHANCE"]]
    elif "Moderate" in status_filter:
        col_pool = [c for c in col_pool if c["probability_status"] in ["CONFIRMED", "HIGH CHANCE", "MODERATE / BORDERLINE"]]

    st.markdown(f"**Found {len(col_pool)} colleges matching your criteria:**")

    # Render Table & Expandable Cards
    if col_pool:
        # Table view
        table_rows = []
        for c in col_pool:
            table_rows.append({
                "Status": c["badge"],
                "College Name": c["name"],
                "District": c["district"],
                "Region": c["region"],
                "Type": c["type"],
                "Total Seats": c["total_seats"],
                "Convener Seats (Cat-A)": c.get("cat_a_seats", c.get("seats_cat_a", "-")),
                "Expected Cutoff Rank": f"{c['calculated_cutoff']:,}",
                "Expected Round": c["expected_round"],
                "Annual Fee": f"₹{c.get('fee_cat_a', 15000):,}" if "Management" not in stream_filter else f"₹{c.get('fee_cat_b', 1200000):,}",
                "Beds": c.get("hospital_beds", "-")
            })
        st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

        st.markdown("<br>### 🏛️ Detailed College Profiles", unsafe_allow_html=True)
        for c in col_pool:
            with st.expander(f"{c['badge']} | {c['name']} ({c['district']} - {c['region']} Region)"):
                cc1, cc2, cc3 = st.columns(3)
                with cc1:
                    st.markdown(f"**College Type:** {c['type']}")
                    st.markdown(f"**Tier:** {c['tier']}")
                    st.markdown(f"**District:** {c['district']}")
                    st.markdown(f"**University Region:** {c['region']}")
                with cc2:
                    st.markdown(f"**Total Intake:** {c['total_seats']} MBBS/BDS Seats")
                    st.markdown(f"**Category-A (Convenor):** {c.get('cat_a_seats', '-')} Seats")
                    st.markdown(f"**Category-B (Management):** {c.get('cat_b_seats', '-')} Seats")
                    st.markdown(f"**Category-C (NRI):** {c.get('cat_c_seats', '-')} Seats")
                with cc3:
                    st.markdown(f"**Annual Tuition Fee (Cat-A):** ₹{c.get('fee_cat_a', 15000):,}")
                    st.markdown(f"**Management Fee (Cat-B):** ₹{c.get('fee_cat_b', 1200000):,}")
                    st.markdown(f"**Hospital Beds:** {c.get('hospital_beds', 'N/A')}")
                    st.markdown(f"**Expected Allotment Round:** {c['expected_round']}")
                st.info(f"ℹ️ **Overview:** {c.get('description', 'Recognized medical institution affiliated with Dr. YSR University of Health Sciences.')}")
    else:
        st.warning("No colleges found matching the selected filters. Try broadening your selection.")


# ==================== TAB 3: OFFICIAL SEAT MATRIX EXPLORER ====================
with tab_seat_matrix:
    st.markdown("### 🏛️ Official AP NMC Seat Matrix Directory")
    st.markdown("""
    **Verified NMC & Dr. YSRUHS State Quota Structure:**
    - **Total MBBS Seats:** Exactly **7,465 seats** (AIQ Central Pool: **803 seats** | State Quota: **6,662 seats**).
    - **19 Government Medical Colleges:** **3,415 seats** (AIQ 15% ~ 512 seats, State 85% ~ 2,903 seats).
    - **20 Private Medical Colleges:** **3,800 seats** (Cat-A Convener: 1,900 seats, Cat-B Management: 1,330 seats, Cat-C NRI: 570 seats).
    - **2 Deemed / Balance Pools:** **250 seats** (GITAM 150 + Balance 100).
    - **16 Dental (BDS) Colleges:** **1,440 seats** (2 Govt: 160 seats, 14 Private: 1,280 seats).
    """)

    matrix_type = st.radio(
        "Select Matrix View:",
        ["19 Government Medical Colleges (3,415 Seats)", "20 Private Medical Colleges (3,800 Seats)", "Deemed Pools (250 Seats)", "16 Dental (BDS) Colleges (1,440 Seats)"],
        horizontal=True
    )

    if "Government" in matrix_type:
        govt_df = pd.DataFrame([
            {
                "Code": c["code"],
                "College Name": c["name"],
                "District": c["district"],
                "Region": c["region"],
                "Total Intake": c["total_seats"],
                "AIQ Seats (15%)": c.get("aiq_seats", 0),
                "State Pool (85%)": c.get("state_seats", 0),
                "Annual Fee": f"₹{c['fee_cat_a']:,}",
                "Hospital Beds": c["hospital_beds"],
                "Est. Year": c.get("established", "-")
            }
            for c in GOVERNMENT_MEDICAL_COLLEGES
        ])
        st.dataframe(govt_df, use_container_width=True, hide_index=True)
        st.metric("Total Government MBBS Seats", f"{sum(c['total_seats'] for c in GOVERNMENT_MEDICAL_COLLEGES):,} across 19 Colleges")

    elif "Private Medical" in matrix_type:
        pvt_df = pd.DataFrame([
            {
                "Code": c["code"],
                "College Name": c["name"],
                "District": c["district"],
                "Region": c["region"],
                "Total Intake": c["total_seats"],
                "Category-A (50%)": c.get("seats_cat_a", 0),
                "Category-B (35%)": c.get("seats_cat_b", 0),
                "Category-C (15%)": c.get("seats_cat_c", 0),
                "Cat-A Fee": f"₹{c['fee_cat_a']:,}",
                "Cat-B Fee": f"₹{c['fee_cat_b']:,}",
                "Beds": c["hospital_beds"]
            }
            for c in PRIVATE_MEDICAL_COLLEGES
        ])
        st.dataframe(pvt_df, use_container_width=True, hide_index=True)
        st.metric("Total Private MBBS Seats", f"{sum(c['total_seats'] for c in PRIVATE_MEDICAL_COLLEGES):,} across 20 Colleges")

    elif "Deemed" in matrix_type:
        deemed_df = pd.DataFrame([
            {
                "Code": c["code"],
                "College Name": c["name"],
                "District": c["district"],
                "Region": c["region"],
                "Total Intake": c["total_seats"],
                "Category-B (Management)": c.get("seats_cat_b", 0),
                "Category-C (NRI)": c.get("seats_cat_c", 0),
                "Annual Fee": f"₹{c['fee_cat_b']:,}",
                "Beds": c["hospital_beds"]
            }
            for c in DEEMED_MEDICAL_COLLEGES
        ])
        st.dataframe(deemed_df, use_container_width=True, hide_index=True)

    else:
        dental_df = pd.DataFrame([
            {
                "Code": c["code"],
                "College Name": c["name"],
                "District": c["district"],
                "Region": c["region"],
                "Type": c["type"],
                "Total Seats": c["total_seats"],
                "Cat-A Seats": c.get("seats_cat_a", 0),
                "Cat-B Seats": c.get("seats_cat_b", 0),
                "Cat-C Seats": c.get("seats_cat_c", 0),
                "Annual Fee (Cat-A)": f"₹{c['fee_cat_a']:,}"
            }
            for c in DENTAL_COLLEGES
        ])
        st.dataframe(dental_df, use_container_width=True, hide_index=True)
        st.metric("Total BDS Dental Seats", f"{sum(c['total_seats'] for c in DENTAL_COLLEGES):,} across 16 Colleges")


# ==================== TAB 4: COMPETITION & RANK ANALYTICS ====================
with tab_analytics:
    st.markdown("### 📈 AP NEET Merit List & Competition Analytics")
    st.markdown(f"Deep statistical breakdown of all **14,310 verified candidates** from the official merit list.")

    # Rank vs Score Curve
    st.plotly_chart(create_rank_score_curve(df_merit, standing["neet_rank"], standing["neet_score"]), use_container_width=True)

    # Category and Area Distribution Charts
    acol1, acol2 = st.columns(2)
    with acol1:
        st.plotly_chart(create_category_distribution_chart(df_merit), use_container_width=True)
    with acol2:
        st.plotly_chart(create_area_distribution_chart(df_merit), use_container_width=True)

    # Social Category Reservation Table
    st.markdown("### 📊 AP Statutory Category Quota Breakdown")
    res_rows = []
    total_state_cat_a = seat_summary["govt_mbbs_seats"] + seat_summary["pvt_cat_a_seats"]
    for cat, pct in RESERVATION_PERCENTAGES.items():
        seats_approx = int(round(total_state_cat_a * (pct / 100.0)))
        cand_count = int((df_merit["Category"] == cat).sum())
        ratio = round(cand_count / max(1, seats_approx), 2)
        res_rows.append({
            "Category / Sub-Caste": cat,
            "Statutory Share (%)": f"{pct}%",
            "Allocated State Cat-A Seats (Approx)": seats_approx,
            "Total Applicants in AP List": cand_count,
            "Competition Ratio (Applicants/Seat)": f"{ratio} : 1"
        })
    st.dataframe(pd.DataFrame(res_rows), use_container_width=True, hide_index=True)


# ==================== TAB 5: DOWNLOAD DOSSIER ====================
with tab_export:
    st.markdown("### 📥 Export Your Personalized Counselling Report")
    st.markdown("Download comprehensive admission evaluation dossier with college choice order, fee details, and category standings.")

    # Build Markdown dossier
    dossier_text = f"""# AP NEET UG MBBS & BDS Counselling Assessment Report 2026-27

## Candidate Profile
- **Candidate Name:** {standing['matched_name']}
- **NEET Roll No:** {standing['roll_no']}
- **Registration ID:** {standing['reg_id']}
- **NEET All India Rank (AIR):** #{standing['neet_rank']:,}
- **NEET Score:** {standing['neet_score']} / 720
- **Social Category:** {standing['category']}
- **Local Area:** {standing['area']} Region
- **Gender:** {standing['gender']}
- **EWS Status:** {standing['ews']}
- **Minority Status:** {standing['minority']}

---

## State Merit Standings
- **AP State Merit Rank:** #{standing['state_merit_rank']:,} (out of {standing['total_applicants']:,} applicants)
- **State Category Rank ({standing['category']}):** #{standing['state_category_rank']:,} (out of {standing['total_in_category']:,})
- **Local Area Category Rank ({standing['area']} - {standing['category']}):** #{standing['area_category_rank']:,} (out of {standing['total_in_area_category']:,})
- **State Percentile:** {standing['state_percentile']}%

---

## Overall Admission Verdict
**{prediction['verdict_title']}**
{prediction['verdict_message']}

---

## Top Confirmed Government Medical Colleges (MBBS)
"""
    for c in prediction["govt_mbbs_predictions"][:10]:
        dossier_text += f"- **{c['name']}** ({c['district']}, {c['region']}): {c['badge']} | Cutoff Rank: {c['calculated_cutoff']:,} | Fee: ₹{c['fee_cat_a']:,}/yr | {c['expected_round']}\n"

    dossier_text += f"\n---\n## Top Confirmed Private Medical Colleges (Category-A Convenor)\n"
    for c in prediction["pvt_mbbs_predictions"][:10]:
        dossier_text += f"- **{c['name']}** ({c['district']}, {c['region']}): {c['badge']} | Cutoff Rank: {c['calculated_cutoff']:,} | Fee: ₹{c['fee_cat_a']:,}/yr | {c['expected_round']}\n"

    dossier_text += f"\n---\n## Dental (BDS) Colleges\n"
    for c in prediction["bds_predictions"][:5]:
        dossier_text += f"- **{c['name']}** ({c['district']}, {c['region']}): {c['badge']} | Cutoff Rank: {c['calculated_cutoff']:,} | Fee: ₹{c['fee_cat_a']:,}/yr\n"

    dossier_text += f"\n\n*Generated by AP NEET UG Data Engine - Dr. YSRUHS & NMC Sourced Data*"

    st.download_button(
        label="📄 Download Assessment Dossier (Markdown/Text)",
        data=dossier_text,
        file_name=f"AP_NEET_Counselling_Report_{standing['neet_rank']}.md",
        mime="text/markdown"
    )

    # Export predictions as CSV
    export_df = pd.DataFrame(table_rows if col_pool else [])
    if not export_df.empty:
        csv_buffer = io.StringIO()
        export_df.to_csv(csv_buffer, index=False)
        st.download_button(
            label="📊 Download College Predictions (CSV)",
            data=csv_buffer.getvalue(),
            file_name=f"AP_NEET_College_Predictions_{standing['neet_rank']}.csv",
            mime="text/csv"
        )

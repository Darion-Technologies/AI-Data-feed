"""AP NEET UG MBBS & BDS Seat Predictor & Counselling Analytics Web Application.

Standalone application powered by:
- 14,310 verified candidates from the official Dr. NTR UHS / YSRUHS Merit List.
- Official NMC Seat Matrix: Exactly 7,465 MBBS Seats (803 AIQ + 6,662 State Quota) across 19 Govt (3,415 seats), 20 Private (3,800 seats), 2 Deemed/Balance pools (250 seats) + 16 Dental Colleges (1,440 BDS seats).
- Andhra Pradesh Statutory Reservation Architecture.
"""

import os
import sys
import io
import time
import pandas as pd
import numpy as np
import streamlit as st

# Add current directory to path for standalone execution
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if CURRENT_DIR not in sys.path:
    sys.path.insert(0, CURRENT_DIR)

# Local imports
try:
    from data_loader import load_merit_dataset, search_candidate
    from seat_matrix import (
        get_seat_matrix_summary,
        get_all_medical_colleges,
        get_all_dental_colleges,
        GOVERNMENT_MEDICAL_COLLEGES,
        PRIVATE_MEDICAL_COLLEGES,
        DEEMED_MEDICAL_COLLEGES,
        DENTAL_COLLEGES
    )
    from reservation_rules import RESERVATION_PERCENTAGES
    from prediction_engine import run_full_prediction
    from visualizations import (
        create_rank_score_curve,
        create_category_distribution_chart,
        create_area_distribution_chart,
        create_probability_gauge,
        create_cutoff_comparison_chart
    )
except ImportError:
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

# Page Setup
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
        background: linear-gradient(135deg, rgba(6, 78, 59, 0.85), rgba(15, 23, 42, 0.95));
        border: 1px solid #10B981;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .verdict-box-blue {
        background: linear-gradient(135deg, rgba(30, 58, 138, 0.85), rgba(15, 23, 42, 0.95));
        border: 1px solid #3B82F6;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .verdict-box-yellow {
        background: linear-gradient(135deg, rgba(113, 63, 18, 0.85), rgba(15, 23, 42, 0.95));
        border: 1px solid #EAB308;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .verdict-box-orange {
        background: linear-gradient(135deg, rgba(124, 45, 18, 0.85), rgba(15, 23, 42, 0.95));
        border: 1px solid #F97316;
        border-radius: 14px;
        padding: 20px;
        margin-bottom: 20px;
    }
    .profile-card {
        background: rgba(30, 41, 59, 0.7);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 12px;
        padding: 16px;
        margin-bottom: 12px;
    }
    .step-card {
        background: linear-gradient(135deg, rgba(15, 23, 42, 0.9), rgba(30, 41, 59, 0.8));
        border-left: 4px solid #38BDF8;
        border-radius: 8px;
        padding: 14px 18px;
        margin-bottom: 12px;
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
                st.warning("No matching candidates found in the official list. Switch to 'Custom Simulator'.")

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
    st.markdown("### 🏛️ AP Seat Matrix")
    st.info(f"""
    • **Govt Colleges**: 19 ({seat_summary['govt_mbbs_seats']:,} Seats)
    • **Private Colleges**: 20 ({seat_summary['pvt_mbbs_seats']:,} Seats)
    • **Deemed / Pool**: 2 ({seat_summary['deemed_mbbs_seats']:,} Seats)
    • **BDS Dental**: 16 ({seat_summary['total_bds_seats']:,} Seats)
    • **AIQ Central**: {seat_summary['total_aiq_mbbs_seats']:,} Seats
    • **State Quota**: {seat_summary['total_state_mbbs_seats']:,} Seats
    """)

# Execute Prediction Engine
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

# Main Tabs (Including the New Dedicated Profile & Strategy Plan Section)
tab_plan, tab_verdict, tab_colleges, tab_seat_matrix, tab_analytics, tab_export = st.tabs([
    "🎯 Candidate Profile & Action Plan",
    "📊 Admission Verdict & Standing",
    "🏥 College Predictor & Allotment",
    "🏛️ Official Seat Matrix Explorer",
    "📈 Competition & Rank Analytics",
    "📥 Download Dossier"
])

# ==================== TAB 1: CANDIDATE PROFILE & ACTION PLAN ====================
with tab_plan:
    st.markdown("### 🎯 Candidate Profile & Strategic Counselling Action Plan")
    st.markdown("Comprehensive diagnostic profile, statutory quota breakdown, competitive positioning, and step-by-step admission roadmap.")

    # Candidate Profile Overview Cards
    pcol1, pcol2, pcol3 = st.columns(3)
    with pcol1:
        st.markdown(f"""
        <div class="profile-card">
            <h4 style="margin:0 0 10px 0; color:#38BDF8;">👤 Candidate Identity</h4>
            <p><b>Name:</b> {standing['matched_name']}</p>
            <p><b>Registration ID:</b> {standing['reg_id']}</p>
            <p><b>NEET Roll No:</b> {standing['roll_no']}</p>
            <p><b>Gender:</b> {standing['gender']} {('(33.3% Women Horizontal Quota Active)' if standing['gender']=='Female' else '')}</p>
        </div>
        """, unsafe_allow_html=True)

    with pcol2:
        st.markdown(f"""
        <div class="profile-card">
            <h4 style="margin:0 0 10px 0; color:#818CF8;">📊 Academic Standing</h4>
            <p><b>NEET All India Rank:</b> #{standing['neet_rank']:,}</p>
            <p><b>NEET Score:</b> {standing['neet_score']} / 720</p>
            <p><b>AP State Merit Rank:</b> #{standing['state_merit_rank']:,} (Top {100-standing['state_percentile']:.1f}%)</p>
            <p><b>State Percentile:</b> {standing['state_percentile']}%</p>
        </div>
        """, unsafe_allow_html=True)

    with pcol3:
        st.markdown(f"""
        <div class="profile-card">
            <h4 style="margin:0 0 10px 0; color:#34D399;">🏛️ Reservation & Quota Profile</h4>
            <p><b>Social Category:</b> {standing['category']} (Statutory Share: {RESERVATION_PERCENTAGES.get(standing['category'], 50)}%)</p>
            <p><b>Local Area:</b> {standing['area']} Region (85% Local Protection)</p>
            <p><b>EWS Status:</b> {standing['ews']} {('(10% Supernumerary Eligible)' if standing['ews']=='Yes' else '')}</p>
            <p><b>Minority Quota:</b> {standing['minority']}</p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Competitive Advantage Metrics
    st.markdown("### 🔍 Profile Competitive Intelligence & Advantage Index")
    cc1, cc2, cc3, cc4 = st.columns(4)
    with cc1:
        st.metric("Total AP Competitors", f"{standing['total_applicants']:,}", "State Applicant Pool")
    with cc2:
        st.metric(f"{standing['category']} Competitors", f"{standing['total_in_category']:,}", f"Category Rank #{standing['state_category_rank']:,}")
    with cc3:
        st.metric(f"{standing['area']} Local {standing['category']}", f"{standing['total_in_area_category']:,}", f"Local Rank #{standing['area_category_rank']:,}")
    with cc4:
        # Category Advantage Factor
        cat_mult = round(standing["state_merit_rank"] / max(1, standing["state_category_rank"]), 1)
        st.metric("Category Advantage Multiplier", f"{cat_mult}x", f"Rank #{standing['state_category_rank']} vs Overall #{standing['state_merit_rank']}")

    st.markdown("<br>", unsafe_allow_html=True)

    # Strategic Action Plan (Phased Roadmap)
    st.markdown("### 🗺️ Round-by-Round Strategic Action Roadmap")

    st.markdown(f"""
    <div class="step-card">
        <h4 style="margin:0 0 6px 0; color:#38BDF8;">📍 Phase 1: Document Verification & Grievance Window</h4>
        <p style="margin:0; line-height:1.5; color:#CBD5E1;">
        Ensure your uploaded caste certificate (MeeSeva/Integrated for {standing['category']}), 
        study certificates (Class 6 to 12) for <b>{standing['area']} Local Status</b>, and EWS certificate (if applicable) 
        are approved without defects. If any discrepancy appears on the provisional merit list, submit grievances via the official student portal immediately.
        </p>
    </div>
    <div class="step-card">
        <h4 style="margin:0 0 6px 0; color:#818CF8;">📍 Phase 2: Round 1 Web Options Choice Filling Strategy</h4>
        <p style="margin:0; line-height:1.5; color:#CBD5E1;">
        <b>Recommended Order for Rank #{standing['neet_rank']:,}:</b><br>
        1. <b>Tier-1 Apex Govt Colleges:</b> Andhra Medical College, GMC Guntur, SVMC Tirupati, Kurnool Medical College.<br>
        2. <b>Established District Govt Colleges:</b> RMC Kakinada, SMC Vijayawada, ACSR Nellore, GMC Anantapur, GMC Kadapa.<br>
        3. <b>New Govt Medical Colleges:</b> GMC Vizianagaram, Rajamahendravaram, Eluru, Machilipatnam, Nandyal, Piduguralla, Pulivendula.<br>
        4. <b>Top Category-A Private Medical Colleges:</b> ASRAM Eluru, Narayana Nellore, NRI Guntur, GSL Rajahmundry, PES Kuppam, Apollo Chittoor.<br>
        5. <b>BDS Dental Backup:</b> Govt Dental College Vijayawada & RIMS Kadapa.
        </p>
    </div>
    <div class="step-card">
        <h4 style="margin:0 0 6px 0; color:#34D399;">📍 Phase 3: Round 2 Upgradation & Sliding Protocol</h4>
        <p style="margin:0; line-height:1.5; color:#CBD5E1;">
        If allotted a Category-A or Government seat in Round 1, complete the reporting formalities to retain your seat security. 
        Opt for <b>Web Options Sliding</b> in Round 2 to compete for premier college upgradation without losing your initial seat.
        </p>
    </div>
    <div class="step-card">
        <h4 style="margin:0 0 6px 0; color:#F59E0B;">📍 Phase 4: Financial Planning & Fee Structure</h4>
        <p style="margin:0; line-height:1.5; color:#CBD5E1;">
        • <b>Government MBBS / BDS (State Quota):</b> Tuition Fee: <b>₹15,000 / year</b> (University Registration Fee: ~₹10,600).<br>
        • <b>Private Medical College Category-A (Convenor):</b> Government-regulated Tuition Fee: <b>₹16,500 / year</b>.<br>
        • <b>Private Medical College Category-B (Management Quota):</b> Tuition Fee: <b>₹12,00,000 to ₹13,20,000 / year</b>.<br>
        • <b>Private BDS Dental (Cat-A):</b> Tuition Fee: <b>₹14,000 / year</b>.
        </p>
    </div>
    <div class="step-card">
        <h4 style="margin:0 0 6px 0; color:#EF4444;">📍 Phase 5: Mandatory Document Verification Checklist</h4>
        <p style="margin:0; line-height:1.5; color:#CBD5E1;">
        Keep the following original documents along with 3 sets of attested photocopies ready:<br>
        ✅ NEET UG Admit Card & Score Card 2026<br>
        ✅ SSC / 10th Class Marks Memo (Date of Birth Proof)<br>
        ✅ Intermediate / 10+2 Marks Memo (Bi.P.C)<br>
        ✅ Study Certificates from Class 6 to Intermediate (Local Area verification)<br>
        ✅ Integrated Caste Certificate (for BC / SC / ST candidates from MeeSeva)<br>
        ✅ EWS Income & Asset Certificate for 2026-27 (if applicable)<br>
        ✅ Transfer Certificate (TC) & Residence Certificate<br>
        ✅ Recent Passport Size Photographs (10 copies)
        </p>
    </div>
    """, unsafe_allow_html=True)


# ==================== TAB 2: ADMISSION VERDICT & STANDING ====================
with tab_verdict:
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

    rcol1, rcol2 = st.columns([1, 2])
    with rcol1:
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
            1. Place top premier Govt Medical Colleges (**Andhra Medical College, GMC Guntur, SVMC Tirupati, KMC Kurnool**) as top priorities.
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
            1. Apply for Government Dental Colleges (Vijayawada / Kadapa) for low-cost medical career.
            2. Register for **Category-B (Management Quota / SFI)** counselling via Dr. YSRUHS portal (Fee: ~₹12.0L - 13.2L/year).
            3. Consider top private dental institutes (Sibar, Vishnu, ANIDS).
            """)

    st.markdown("<br>", unsafe_allow_html=True)
    all_colleges_for_chart = prediction["govt_mbbs_predictions"] + prediction["pvt_mbbs_predictions"][:6]
    st.plotly_chart(create_cutoff_comparison_chart(all_colleges_for_chart, standing["neet_rank"], max_colleges=12), use_container_width=True)


# ==================== TAB 3: COLLEGE PREDICTOR & ALLOTMENT ====================
with tab_colleges:
    st.markdown("### 🏥 Real-Time College Admission Predictor")
    st.markdown("Comprehensive evaluation across all 19 Govt Medical Colleges, 20 Private Medical Colleges, Deemed Pools, and 16 Dental Colleges.")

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
            index=0,
            key="pred_stream_filter"
        )
    with fcol2:
        region_filter = st.selectbox(
            "Filter by Region:",
            ["All Regions", "AU (Andhra University)", "SVU (Sri Venkateswara University)"],
            index=0,
            key="pred_region_filter"
        )
    with fcol3:
        status_filter = st.selectbox(
            "Filter by Admission Probability:",
            ["All Probabilities", "Confirmed Only (🟢)", "High Chance (🔵)", "Moderate / Borderline (🟡)"],
            index=0,
            key="pred_status_filter"
        )

    col_pool = []
    if "Government Medical" in stream_filter:
        col_pool = prediction["govt_mbbs_predictions"]
    elif "Private Medical Colleges (Category-A" in stream_filter:
        col_pool = prediction["pvt_mbbs_predictions"]
    elif "Private Medical Colleges (Category-B" in stream_filter:
        col_pool = [dict(c, calculated_cutoff=int(c["calculated_cutoff"] * 2.2), fee_display=f"₹{c['fee_cat_b']:,}/yr", quota_type="Category-B Management") for c in prediction["pvt_mbbs_predictions"]]
    elif "Deemed" in stream_filter:
        col_pool = prediction["deemed_mbbs_predictions"]
    elif "Dental" in stream_filter:
        col_pool = prediction["bds_predictions"]
    else:
        col_pool = prediction["govt_mbbs_predictions"] + prediction["pvt_mbbs_predictions"] + prediction["bds_predictions"]

    if region_filter != "All Regions":
        target_reg = "AU" if "AU" in region_filter else "SVU"
        col_pool = [c for c in col_pool if c["region"] == target_reg or c["region"] == "AU/SVU"]

    if "Confirmed Only" in status_filter:
        col_pool = [c for c in col_pool if c["probability_status"] == "CONFIRMED"]
    elif "High Chance" in status_filter:
        col_pool = [c for c in col_pool if c["probability_status"] in ["CONFIRMED", "HIGH CHANCE"]]
    elif "Moderate" in status_filter:
        col_pool = [c for c in col_pool if c["probability_status"] in ["CONFIRMED", "HIGH CHANCE", "MODERATE / BORDERLINE"]]

    st.markdown(f"**Found {len(col_pool)} colleges matching your criteria:**")

    if col_pool:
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
        st.warning("No colleges found matching the selected filters.")


# ==================== TAB 4: OFFICIAL SEAT MATRIX EXPLORER ====================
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
        horizontal=True,
        key="matrix_view_radio"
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


# ==================== TAB 5: COMPETITION & RANK ANALYTICS ====================
with tab_analytics:
    st.markdown("### 📈 AP NEET Merit List & Competition Analytics")
    st.markdown(f"Deep statistical breakdown of all **14,310 verified candidates** from the official merit list.")

    st.plotly_chart(create_rank_score_curve(df_merit, standing["neet_rank"], standing["neet_score"]), use_container_width=True)

    acol1, acol2 = st.columns(2)
    with acol1:
        st.plotly_chart(create_category_distribution_chart(df_merit), use_container_width=True)
    with acol2:
        st.plotly_chart(create_area_distribution_chart(df_merit), use_container_width=True)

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


# ==================== TAB 6: DOWNLOAD DOSSIER ====================
with tab_export:
    st.markdown("### 📥 Export Your Personalized Counselling Report")
    st.markdown("Download comprehensive admission evaluation dossier with college choice order, fee details, and category standings.")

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

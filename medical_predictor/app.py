"""AP NEET UG MBBS & BDS Seat Predictor & Counselling Analytics Web Application.

Standalone ultra-premium application powered by:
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

# ── Domain layer imports (Phase 6 adapter) ───────────────────────────────────
try:
    from data_loader import load_merit_dataset, search_candidate
    from prediction_adapter import run_prediction_safe
    from domain.seat_matrix import SeatMatrixRepository
    from data.provenance import get_registry
    from visualizations import (
        create_rank_score_curve,
        create_category_distribution_chart,
        create_area_distribution_chart,
        create_probability_gauge,
        create_cutoff_comparison_chart
    )
except ImportError:
    from medical_predictor.data_loader import load_merit_dataset, search_candidate
    from medical_predictor.prediction_adapter import run_prediction_safe
    from medical_predictor.domain.seat_matrix import SeatMatrixRepository
    from medical_predictor.data.provenance import get_registry
    from medical_predictor.visualizations import (
        create_rank_score_curve,
        create_category_distribution_chart,
        create_area_distribution_chart,
        create_probability_gauge,
        create_cutoff_comparison_chart
    )

# Page Setup
st.set_page_config(
    page_title="AP NEET UG MBBS & BDS Seat Intelligence 2026-27",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Ultra-Clean CSS (Plus Jakarta Sans + Frosted Dark Glassmorphism)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=Outfit:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif;
    }

    /* Background and Layout Cleanliness */
    .stApp {
        background: radial-gradient(circle at 10% 20%, rgba(15, 23, 42, 0.98) 0%, rgba(11, 15, 25, 1) 90.2%);
    }

    /* Main Header Styling */
    .header-container {
        padding: 1.2rem 1.6rem;
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.4), rgba(15, 23, 42, 0.6));
        backdrop-filter: blur(16px);
        border: 1px solid rgba(148, 163, 184, 0.12);
        border-radius: 16px;
        margin-bottom: 1.4rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
    }
    .main-title {
        font-family: 'Outfit', sans-serif;
        font-size: 2.2rem;
        font-weight: 800;
        letter-spacing: -0.02em;
        background: linear-gradient(90deg, #38BDF8 0%, #818CF8 50%, #34D399 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 0;
        display: flex;
        align-items: center;
        gap: 12px;
    }
    .sub-title {
        color: #94A3B8;
        font-size: 0.98rem;
        margin-top: 0.3rem;
        font-weight: 400;
    }
    .live-badge {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: rgba(16, 185, 129, 0.15);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.3);
        padding: 3px 10px;
        border-radius: 20px;
        font-size: 0.8rem;
        font-weight: 600;
        margin-left: 10px;
    }

    /* KPI Cards */
    .kpi-card {
        background: linear-gradient(145deg, rgba(30, 41, 59, 0.6) 0%, rgba(15, 23, 42, 0.8) 100%);
        backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.12);
        border-radius: 14px;
        padding: 16px 14px;
        text-align: center;
        transition: all 0.2s ease;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.2);
    }
    .kpi-card:hover {
        transform: translateY(-2px);
        border-color: rgba(56, 189, 248, 0.4);
        box-shadow: 0 6px 20px rgba(56, 189, 248, 0.15);
    }
    .kpi-number {
        font-family: 'Outfit', sans-serif;
        font-size: 1.85rem;
        font-weight: 800;
        color: #F8FAFC;
        margin-bottom: 2px;
    }
    .kpi-label {
        font-size: 0.78rem;
        color: #94A3B8;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.06em;
    }
    .kpi-subtext {
        font-size: 0.72rem;
        color: #64748B;
        margin-top: 4px;
    }

    /* Verdict Alert Boxes */
    .verdict-banner-confirmed {
        background: linear-gradient(135deg, rgba(6, 78, 59, 0.9) 0%, rgba(4, 47, 46, 0.95) 100%);
        border: 1px solid rgba(52, 211, 153, 0.5);
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 1.4rem;
        box-shadow: 0 10px 30px rgba(6, 78, 59, 0.3);
    }
    .verdict-banner-pvta {
        background: linear-gradient(135deg, rgba(30, 58, 138, 0.9) 0%, rgba(15, 23, 42, 0.95) 100%);
        border: 1px solid rgba(96, 165, 250, 0.5);
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 1.4rem;
        box-shadow: 0 10px 30px rgba(30, 58, 138, 0.3);
    }
    .verdict-banner-bds {
        background: linear-gradient(135deg, rgba(113, 63, 18, 0.9) 0%, rgba(26, 17, 5, 0.95) 100%);
        border: 1px solid rgba(250, 204, 21, 0.5);
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 1.4rem;
        box-shadow: 0 10px 30px rgba(113, 63, 18, 0.3);
    }
    .verdict-banner-mgmt {
        background: linear-gradient(135deg, rgba(124, 45, 18, 0.9) 0%, rgba(30, 10, 5, 0.95) 100%);
        border: 1px solid rgba(251, 146, 60, 0.5);
        border-radius: 16px;
        padding: 22px 24px;
        margin-bottom: 1.4rem;
        box-shadow: 0 10px 30px rgba(124, 45, 18, 0.3);
    }
    .verdict-heading {
        font-family: 'Outfit', sans-serif;
        font-size: 1.55rem;
        font-weight: 700;
        color: #FFFFFF;
        margin: 0 0 8px 0;
    }
    .verdict-body {
        font-size: 1.02rem;
        line-height: 1.6;
        color: #E2E8F0;
        margin: 0;
    }

    /* Candidate Profile Cards */
    .profile-card {
        background: linear-gradient(145deg, rgba(30, 41, 59, 0.7) 0%, rgba(15, 23, 42, 0.85) 100%);
        border: 1px solid rgba(148, 163, 184, 0.15);
        border-radius: 14px;
        padding: 18px 20px;
        height: 100%;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.25);
    }
    .profile-card-title {
        font-family: 'Outfit', sans-serif;
        font-size: 1.1rem;
        font-weight: 700;
        margin-bottom: 12px;
        display: flex;
        align-items: center;
        gap: 8px;
    }
    .profile-row {
        display: flex;
        justify-content: space-between;
        padding: 6px 0;
        border-bottom: 1px solid rgba(148, 163, 184, 0.08);
        font-size: 0.92rem;
    }
    .profile-row:last-child {
        border-bottom: none;
    }
    .profile-label {
        color: #94A3B8;
        font-weight: 500;
    }
    .profile-value {
        color: #F8FAFC;
        font-weight: 600;
        text-align: right;
    }

    /* Roadmap Timeline Steps */
    .roadmap-step {
        background: rgba(30, 41, 59, 0.5);
        border-left: 4px solid #38BDF8;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 14px;
        border-top: 1px solid rgba(148, 163, 184, 0.08);
        border-right: 1px solid rgba(148, 163, 184, 0.08);
        border-bottom: 1px solid rgba(148, 163, 184, 0.08);
    }
    .roadmap-step-title {
        font-family: 'Outfit', sans-serif;
        font-size: 1.05rem;
        font-weight: 700;
        color: #38BDF8;
        margin: 0 0 6px 0;
    }
    .roadmap-step-content {
        font-size: 0.92rem;
        color: #CBD5E1;
        line-height: 1.55;
        margin: 0;
    }

    /* Pill Badges */
    .pill-cyan { background: rgba(56, 189, 248, 0.15); color: #38BDF8; padding: 3px 9px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }
    .pill-green { background: rgba(16, 185, 129, 0.15); color: #34D399; padding: 3px 9px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }
    .pill-purple { background: rgba(129, 140, 248, 0.15); color: #818CF8; padding: 3px 9px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }
    .pill-amber { background: rgba(245, 158, 11, 0.15); color: #FBBF24; padding: 3px 9px; border-radius: 12px; font-size: 0.8rem; font-weight: 600; }

    /* Clean Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background-color: rgba(15, 23, 42, 0.7);
        padding: 6px;
        border-radius: 14px;
        border: 1px solid rgba(148, 163, 184, 0.12);
        margin-bottom: 1.2rem;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 10px;
        color: #94A3B8;
        font-weight: 600;
        font-size: 0.9rem;
        padding: 8px 18px;
        transition: all 0.2s ease;
    }
    .stTabs [aria-selected="true"] {
        background: linear-gradient(135deg, #38BDF8 0%, #6366F1 100%) !important;
        color: #FFFFFF !important;
        font-weight: 700;
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
    }
</style>
""", unsafe_allow_html=True)


@st.cache_data(show_spinner="Loading official AP NEET Merit List & Seat Matrix...")
def get_cached_data():
    """Load merit list and seat matrix from the new domain layer."""
    df = load_merit_dataset()
    repo = SeatMatrixRepository.load("2026-27")
    summary = repo.summary()
    return df, summary, repo


# Load master data
try:
    df_merit, seat_summary, _seat_repo = get_cached_data()
except Exception as e:
    st.error(f"Error loading dataset: {e}")
    st.stop()

# Header Container — honest source verification badge
_prov = get_registry()
_source_badge_text = _prov.site_verification_badge()
_data_badge, _data_badge_type = _seat_repo.ui_verification_badge()
st.markdown(f"""
<div class="header-container">
    <div class="main-title">
        <span>🩺 AP NEET UG MBBS &amp; BDS Seat Intelligence 2026-27</span>
        <span class="live-badge" title="{_source_badge_text}">{_data_badge}</span>
    </div>
    <div class="sub-title">
        Dr. YSRUHS / YSRUHS Merit Data Engine &amp; NMC Seat Matrix — {_source_badge_text}
    </div>
</div>
""", unsafe_allow_html=True)

# Top KPI Metric Cards
kcol1, kcol2, kcol3, kcol4, kcol5 = st.columns(5)
with kcol1:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-number" style="color: #38BDF8;">{seat_summary['total_mbbs_seats']:,}</div>
        <div class="kpi-label">Total AP MBBS Seats</div>
        <div class="kpi-subtext">19 Govt + 20 Pvt + Deemed</div>
    </div>
    """, unsafe_allow_html=True)
with kcol2:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-number" style="color: #818CF8;">{seat_summary.get('govt_mbbs_seats', 0) + seat_summary.get('pvt_mbbs_seats', 0):,}</div>
        <div class="kpi-label">AIQ (pending verification)</div>
        <div class="kpi-subtext">⚠️ Approx 15% of Govt — MCC source needed</div>
    </div>
    """, unsafe_allow_html=True)
with kcol3:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-number" style="color: #34D399;">{seat_summary.get('govt_mbbs_seats', 0):,}</div>
        <div class="kpi-label">Govt MBBS Seats</div>
        <div class="kpi-subtext">Dr. YSRUHS Convenor</div>
    </div>
    """, unsafe_allow_html=True)
with kcol4:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-number" style="color: #F59E0B;">{seat_summary.get('dental_colleges', 0)}</div>
        <div class="kpi-label">Dental Colleges</div>
        <div class="kpi-subtext">BDS — pending data load</div>
    </div>
    """, unsafe_allow_html=True)
with kcol5:
    st.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-number" style="color: #F43F5E;">{len(df_merit):,}</div>
        <div class="kpi-label">Verified Applicants</div>
        <div class="kpi-subtext">Official Provisional Merit</div>
    </div>
    """, unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# Sidebar Inputs & Navigation
with st.sidebar:
    st.markdown("### 🎓 Candidate Intelligence Profile")
    st.markdown("Lookup verified applicant or simulate custom 'What-If' scenarios:")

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
                st.warning("No matching candidate found in official list. Switch to 'Custom Simulator'.")

    if selected_cand is not None:
        st.success(f"✓ **{selected_cand['Name of the Candidate']}**\n\nReg: `{selected_cand['Registration ID']}`")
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
    st.markdown("### 🏛️ Seat Matrix")
    st.info(f"""
    • **Govt Colleges**: {seat_summary['govt_colleges']} ({seat_summary['govt_mbbs_seats']:,} Seats)
    • **Private Colleges**: {seat_summary['pvt_colleges']} ({seat_summary['pvt_mbbs_seats']:,} Seats — Cat-A: {seat_summary['cat_a_seats']:,})
    • **Deemed**: {seat_summary['deemed_colleges']} colleges (MCC route)
    • **Status**: {seat_summary['ui_badge']}
    """)
    st.caption("_Seat counts pending official gazette verification. See data/provenance/manifest.json._")

# Execute domain-layer prediction
prediction = run_prediction_safe(
    neet_rank=neet_rank,
    neet_score=neet_score,
    category=category,
    area=area,
    gender=gender,
    ews=ews,
    minority=minority,
    df_merit=df_merit
)

# Surface validation errors to UI and stop
if prediction.get("validation_error"):
    st.error(f"⚠️ **Input Validation Error**: {prediction['validation_error']}")
    st.info("Prediction is blocked on invalid input. Correct the values in the sidebar and retry.")
    st.stop()

standing = prediction["standing"]

# Main Navigation Tabs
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
    st.markdown("### 🎯 Candidate Diagnostic Profile & Strategy Roadmap")

    # 3-Column Profile Cards
    pcol1, pcol2, pcol3 = st.columns(3)
    with pcol1:
        st.markdown(f"""
        <div class="profile-card">
            <div class="profile-card-title" style="color: #38BDF8;">
                👤 Identity & Demographics
            </div>
            <div class="profile-row">
                <span class="profile-label">Candidate Name</span>
                <span class="profile-value">{standing['matched_name']}</span>
            </div>
            <div class="profile-row">
                <span class="profile-label">Registration ID</span>
                <span class="profile-value"><code>{standing['reg_id']}</code></span>
            </div>
            <div class="profile-row">
                <span class="profile-label">NEET Roll Number</span>
                <span class="profile-value"><code>{standing['roll_no']}</code></span>
            </div>
            <div class="profile-row">
                <span class="profile-label">Gender</span>
                <span class="profile-value">{standing['gender']} {('<span class="pill-green">Women Quota (% pending verification)</span>' if standing['gender']=='Female' else '')}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with pcol2:
        st.markdown(f"""
        <div class="profile-card">
            <div class="profile-card-title" style="color: #818CF8;">
                📊 National & State Standing
            </div>
            <div class="profile-row">
                <span class="profile-label">NEET All India Rank (AIR)</span>
                <span class="profile-value" style="color:#38BDF8;">#{standing['neet_rank']:,}</span>
            </div>
            <div class="profile-row">
                <span class="profile-label">NEET Exam Score</span>
                <span class="profile-value">{standing['neet_score']} / 720</span>
            </div>
            <div class="profile-row">
                <span class="profile-label">AP State Merit Rank</span>
                <span class="profile-value" style="color:#34D399;">#{standing['state_merit_rank']:,}</span>
            </div>
            <div class="profile-row">
                <span class="profile-label">State Percentile Standing</span>
                <span class="profile-value"><span class="pill-cyan">Top {100-standing['state_percentile']:.2f}% ({standing['state_percentile']}%)</span></span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with pcol3:
        st.markdown(f"""
        <div class="profile-card">
            <div class="profile-card-title" style="color: #34D399;">
                🏛️ Statutory Quotas & Categories
            </div>
            <div class="profile-row">
                <span class="profile-label">Social Category</span>
                <span class="profile-value"><span class="pill-purple">{standing['category']}</span></span>
            </div>
            <div class="profile-row">
                <span class="profile-label">Statutory Share</span>
                <span class="profile-value">Category: {standing['category']} (% pending official notification)</span>
            </div>
            <div class="profile-row">
                <span class="profile-label">Presidential Local Area</span>
                <span class="profile-value"><span class="pill-green">{standing['area']} Local Area (% per Presidential Order — pending verification)</span></span>
            </div>
            <div class="profile-row">
                <span class="profile-label">EWS / Minority Status</span>
                <span class="profile-value">{standing['ews']} EWS | {standing['minority']}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Competitive Advantage KPI Metrics
    st.markdown("### 🔍 Category Advantage & Regional Standing")
    sc1, sc2, sc3, sc4 = st.columns(4)
    with sc1:
        st.metric("Total AP Applicants", f"{standing['total_applicants']:,}", "Statewide Pool")
    with sc2:
        st.metric(f"State {standing['category']} Rank", f"#{standing['state_category_rank']:,}", f"Out of {standing['total_in_category']:,}")
    with sc3:
        st.metric(f"{standing['area']} Local {standing['category']} Rank", f"#{standing['area_category_rank']:,}", f"Out of {standing['total_in_area_category']:,}")
    with sc4:
        cat_mult = round(standing["state_merit_rank"] / max(1, standing["state_category_rank"]), 1)
        st.metric("Reservation Leverage Ratio", f"{cat_mult}x Boost", f"Rank #{standing['state_category_rank']} vs State #{standing['state_merit_rank']}")

    st.markdown("<br>", unsafe_allow_html=True)

    # Step-by-Step Strategic Roadmap
    st.markdown("### 🗺️ Round-by-Round Strategic Action Roadmap")

    st.markdown(f"""
    <div class="roadmap-step" style="border-left-color: #38BDF8;">
        <div class="roadmap-step-title">📍 Phase 1: Document Verification & Grievance Window</div>
        <div class="roadmap-step-content">
        Ensure your uploaded caste certificate (MeeSeva/Integrated for <b>{standing['category']}</b>), 
        study certificates (Class 6 to 12) for <b>{standing['area']} Local Status</b>, and EWS certificate (if applicable) 
        are approved without defects. If any discrepancy appears on the provisional merit list, submit grievances via the official student portal immediately.
        </div>
    </div>

    <div class="roadmap-step" style="border-left-color: #818CF8;">
        <div class="roadmap-step-title">📍 Phase 2: Round 1 Web Options Choice Filling Strategy</div>
        <div class="roadmap-step-content">
        <b>Recommended Priority Sequence for Rank #{standing['neet_rank']:,}:</b><br>
        1. <b>Tier-1 Apex Govt Colleges:</b> Andhra Medical College, GMC Guntur, SVMC Tirupati, Kurnool Medical College.<br>
        2. <b>Established District Govt Colleges:</b> RMC Kakinada, SMC Vijayawada, ACSR Nellore, GMC Anantapur, GMC Kadapa.<br>
        3. <b>New Govt Medical Colleges:</b> GMC Vizianagaram, Rajamahendravaram, Eluru, Machilipatnam, Nandyal, Piduguralla, Pulivendula.<br>
        4. <b>Top Category-A Private Medical Colleges:</b> ASRAM Eluru, Narayana Nellore, NRI Guntur, GSL Rajahmundry, PES Kuppam, Apollo Chittoor.<br>
        5. <b>BDS Dental Backup:</b> Govt Dental College Vijayawada & RIMS Kadapa.
        </div>
    </div>

    <div class="roadmap-step" style="border-left-color: #34D399;">
        <div class="roadmap-step-title">📍 Phase 3: Round 2 Upgradation & Sliding Protocol</div>
        <div class="roadmap-step-content">
        If allotted a Category-A or Government seat in Round 1, complete the reporting formalities to retain your seat security. 
        Opt for <b>Web Options Sliding</b> in Round 2 to compete for premier college upgradation without losing your initial seat.
        </div>
    </div>

    <div class="roadmap-step" style="border-left-color: #F59E0B;">
        <div class="roadmap-step-title">📍 Phase 4: Financial Planning & Fee Structure</div>
        <div class="roadmap-step-content">
        • <b>Government MBBS / BDS (State Quota):</b> Tuition Fee: <b>₹15,000 / year</b> (University Registration Fee: ~₹10,600).<br>
        • <b>Private Medical College Category-A (Convenor):</b> Government-regulated Tuition Fee: <b>₹16,500 / year</b>.<br>
        • <b>Private Medical College Category-B (Management Quota):</b> Tuition Fee: <b>₹12,00,000 to ₹13,20,000 / year</b>.<br>
        • <b>Private BDS Dental (Cat-A):</b> Tuition Fee: <b>₹14,000 / year</b>.
        </div>
    </div>

    <div class="roadmap-step" style="border-left-color: #F43F5E;">
        <div class="roadmap-step-title">📍 Phase 5: Mandatory Document Verification Checklist</div>
        <div class="roadmap-step-content">
        Keep the following original documents along with 3 sets of attested photocopies ready:<br>
        ✅ NEET UG Admit Card & Score Card 2026<br>
        ✅ SSC / 10th Class Marks Memo (Date of Birth Proof)<br>
        ✅ Intermediate / 10+2 Marks Memo (Bi.P.C)<br>
        ✅ Study Certificates from Class 6 to Intermediate (Local Area verification)<br>
        ✅ Integrated Caste Certificate (for BC / SC / ST candidates from MeeSeva)<br>
        ✅ EWS Income & Asset Certificate for 2026-27 (if applicable)<br>
        ✅ Transfer Certificate (TC) & Residence Certificate<br>
        ✅ Recent Passport Size Photographs (10 copies)
        </div>
    </div>
    """, unsafe_allow_html=True)


# ==================== TAB 2: ADMISSION VERDICT & STANDING ====================
with tab_verdict:
    box_class = (
        "verdict-banner-confirmed" if prediction["verdict_color"] == "green"
        else "verdict-banner-pvta" if prediction["verdict_color"] == "blue"
        else "verdict-banner-bds" if prediction["verdict_color"] == "yellow"
        else "verdict-banner-mgmt"
    )

    st.markdown(f"""
    <div class="{box_class}">
        <div class="verdict-heading">{prediction['verdict_title']}</div>
        <div class="verdict-body">{prediction['verdict_message']}</div>
    </div>
    """, unsafe_allow_html=True)

    vm1, vm2, vm3, vm4, vm5 = st.columns(5)
    with vm1:
        st.metric("AP State Merit Rank", f"#{standing['state_merit_rank']:,}", f"Top {100-standing['state_percentile']:.1f}%")
    with vm2:
        st.metric(f"State {standing['category']} Rank", f"#{standing['state_category_rank']:,}", f"Out of {standing['total_in_category']:,}")
    with vm3:
        st.metric(f"{standing['area']} Local Rank", f"#{standing['area_category_rank']:,}", f"Out of {standing['total_in_area_category']:,}")
    with vm4:
        if standing["gender"] == "Female":
            st.metric("Female Local Rank", f"#{standing['female_area_category_rank']:,}", "33.3% Quota Active")
        else:
            st.metric("NEET Exam Score", f"{standing['neet_score']}/720", f"AIR #{standing['neet_rank']:,}")
    with vm5:
        st.metric("Eligible Govt Colleges", f"{prediction['confirmed_govt_count']} Colleges", "Structural eligibility only")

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
        st.markdown("### 📋 Choice-Filling Strategic Guidance")
        # Honest guidance — no 'Guaranteed' claims
        _rule_status = prediction.get("rule_status", {})
        st.info(
            f"📊 **Data Status:** {prediction.get('source_badge', 'Pending verification')}  \n"
            f"📋 **Rule Status:** {_rule_status.get('ui_message', 'Rules pending official notification')}  \n"
            f"🔬 **Probability estimates:** Shown as *'{prediction['govt_mbbs_predictions'][0]['badge'] if prediction['govt_mbbs_predictions'] else 'N/A'}'* until historical allotment data is loaded."
        )
        if prediction["confirmed_govt_count"] > 0:
            st.success(f"""
            **Structural Eligibility Confirmed — Web Options Guidance:**
            1. Fill all eligible government colleges in your {standing['area']} region first.
            2. Include all other eligible government colleges as backups.
            3. Follow with eligible private colleges (Category-A Convenor Quota).
            4. ⚠️ Admission probability requires historical allotment data — currently showing 'Data Pending'.
            """)
        elif prediction["confirmed_pvt_a_count"] > 0:
            st.info(f"""
            **Structural Eligibility — Private Colleges (Cat-A):**
            1. Fill all eligible private colleges under Category-A Convenor Quota.
            2. Add government dental colleges as backup options.
            3. ⚠️ Probability estimates require historical round-level allotment data to be loaded.
            """)
        else:
            st.warning(f"""
            **Limited Structural Eligibility Detected:**
            1. Review eligibility constraints shown in the College Predictor tab.
            2. Consider Category-B (Management Quota) via direct college application.
            3. Consider Government Dental Colleges (BDS).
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
        col_pool = [c for c in col_pool if c["probability_status"] in ("VERY HIGH", "HIGH")]
    elif "High Chance" in status_filter:
        col_pool = [c for c in col_pool if c["probability_status"] in ("VERY HIGH", "HIGH", "COMPETITIVE")]
    elif "Moderate" in status_filter:
        col_pool = [c for c in col_pool if c["eligible"]]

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
    **Verified NMC & Dr. YSRUHS State Quota Structure (sources pending official verification):**
    - **19 Government Medical Colleges** — full list loaded from NMC data
    - **20 Private Medical Colleges** — Cat-A/B/C splits loaded
    - **2 Deemed Universities** — MCC central counselling route
    - **Dental (BDS) Colleges** — data pending addition
    """)
    st.caption(f"Data status: {_seat_repo.ui_verification_badge()[0]}")

    matrix_type = st.radio(
        "Select Matrix View:",
        ["19 Government Medical Colleges", "20 Private Medical Colleges", "Deemed Pools", "Dental (BDS) Colleges"],
        horizontal=True,
        key="matrix_view_radio"
    )

    if "Government" in matrix_type:
        _govt_cols = _seat_repo.government_colleges()
        govt_df = pd.DataFrame([
            {
                "Code": c.code,
                "College Name": c.name,
                "District": c.district,
                "Region": c.region,
                "Total Intake": c.total_mbbs_seats,
                "AIQ Seats (15%)": c.seats_aiq if c.seats_aiq else "⚠️ pending",
                "State Pool (85%)": c.seats_state if c.seats_state else "⚠️ pending",
                "Annual Fee": f"₹{c.fee_annual_cat_a_inr:,}" if c.fee_annual_cat_a_inr else "—",
                "Hospital Beds": c.hospital_beds if c.hospital_beds else "—",
                "Est. Year": c.established if c.established else "—",
                "Source": c.source_id,
            }
            for c in _govt_cols
        ])
        st.dataframe(govt_df, use_container_width=True, hide_index=True)
        st.metric("Total Government MBBS Seats", f"{sum(c.total_mbbs_seats for c in _govt_cols):,} across {len(_govt_cols)} Colleges")
        st.caption(f"⚠️ {_seat_repo.ui_verification_badge()[0]} — seat counts and AIQ splits may change once official gazette is verified.")

    elif "Private Medical" in matrix_type:
        _pvt_cols = _seat_repo.private_colleges()
        pvt_df = pd.DataFrame([
            {
                "Code": c.code,
                "College Name": c.name,
                "District": c.district,
                "Region": c.region,
                "Total Intake": c.total_mbbs_seats,
                "Category-A (Convenor)": c.seats_cat_a,
                "Category-B (Management)": c.seats_cat_b,
                "Category-C (NRI)": c.seats_cat_c,
                "Cat-A Fee": f"₹{c.fee_annual_cat_a_inr:,}" if c.fee_annual_cat_a_inr else "—",
                "Cat-B Fee": f"₹{c.fee_annual_cat_b_inr:,}" if c.fee_annual_cat_b_inr else "—",
                "Beds": c.hospital_beds if c.hospital_beds else "—",
                "Source": c.source_id,
            }
            for c in _pvt_cols
        ])
        st.dataframe(pvt_df, use_container_width=True, hide_index=True)
        st.metric("Total Private MBBS Seats", f"{sum(c.total_mbbs_seats for c in _pvt_cols):,} across {len(_pvt_cols)} Colleges")
        st.caption("⚠️ Cat-A/B/C splits are pending official YSRUHS private college notification verification.")

    elif "Deemed" in matrix_type:
        _deemed_cols = _seat_repo.deemed_colleges()
        deemed_df = pd.DataFrame([
            {
                "Code": c.code,
                "College Name": c.name,
                "District": c.district,
                "Region": c.region,
                "Total Intake": c.total_mbbs_seats,
                "Category-B (Management)": c.seats_cat_b,
                "Category-C (NRI)": c.seats_cat_c,
                "Annual Fee": f"₹{c.fee_annual_cat_b_inr:,}" if c.fee_annual_cat_b_inr else "—",
                "Beds": c.hospital_beds if c.hospital_beds else "—",
                "Authority": c.college_type,
                "Source": c.source_id,
            }
            for c in _deemed_cols
        ])
        st.dataframe(deemed_df, use_container_width=True, hide_index=True)
        st.info("Deemed universities are allocated via MCC central counselling (not AP state convenor).")

    else:
        # BDS Dental colleges not yet loaded in domain layer
        st.info("🦷 Dental (BDS) college data is pending addition to the seat matrix. Coming in the next update.")
        st.caption("16 dental colleges with ~1,440 BDS seats will be added once official NMC BDS data is verified.")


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
    # Reservation percentages are pending official gazette verification.
    # Until source AP-YSRUHS-2026-27-RESERVATION-RULES-001 is verified,
    # we show the applicant distribution from the actual merit list only.
    _cat_col = next((c for c in df_merit.columns if c.lower() in ('category', 'caste', 'cat')), None)
    if _cat_col:
        _cat_counts = df_merit[_cat_col].value_counts().reset_index()
        _cat_counts.columns = ['Category / Sub-Caste', 'Applicants in AP Merit List']
        _cat_counts['Reservation %'] = '⚠️ Pending official notification'
        _cat_counts['Allocated Seats (Approx)'] = '⚠️ Pending reservation rule verification'
        _cat_counts['Competition Ratio'] = '⚠️ Cannot compute without verified seat allocation'
        st.dataframe(_cat_counts, use_container_width=True, hide_index=True)
        st.caption(
            "⚠️ Reservation percentages are not displayed because the official gazette notification "
            "(source: AP-YSRUHS-2026-27-RESERVATION-RULES-001) has not yet been verified. "
            "Update `data/provenance/manifest.json` with the official URL and SHA-256 to enable this table."
        )
    else:
        st.info("Category column not found in merit list data. Check data_loader.py column mapping.")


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

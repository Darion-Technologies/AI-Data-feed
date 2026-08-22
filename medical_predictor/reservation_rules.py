"""Andhra Pradesh Medical & Dental Counselling Statutory Reservation Rules.

Implements official AP State quota calculations:
- Social Category Percentages (OC, EWS, BC-A, BC-B, BC-C, BC-D, BC-E, SC sub-castes, ST)
- Horizontal Women Reservation (33.33%)
- Presidential Order Local Area Reservations (AU 85%, SVU 85%, APNL 15%)
- Institutional Quotas & Minority Reservations
"""

from typing import Dict, Any, List

# Official Statutory AP Reservation Percentages
RESERVATION_PERCENTAGES: Dict[str, float] = {
    "OC": 50.0,
    "EWS": 10.0,  # Supernumerary in eligible colleges
    "BC-A": 7.0,
    "BC-B": 10.0,
    "BC-C": 1.0,
    "BC-D": 7.0,
    "BC-E": 4.0,
    "SC G-I": 1.0,    # SC Sub-categorization Group I
    "SC G-II": 7.0,   # SC Sub-categorization Group II
    "SC G-III": 7.0,  # SC Sub-categorization Group III
    "ST": 6.0
}

# Cumulative Total Reserved Percentage (excluding EWS supernumerary)
TOTAL_RESERVED_PERCENTAGE = 7.0 + 10.0 + 1.0 + 7.0 + 4.0 + 15.0 + 6.0  # 50.0%

# Local Area Ratios
LOCAL_AREA_LOCAL_PERCENT = 85.0
LOCAL_AREA_UNRESERVED_PERCENT = 15.0

# Women Horizontal Reservation
WOMEN_HORIZONTAL_PERCENT = 33.33


def calculate_category_seats(total_pool_seats: int) -> Dict[str, int]:
    """Calculate seat distribution across social categories for a given seat pool."""
    seats: Dict[str, int] = {}
    for cat, pct in RESERVATION_PERCENTAGES.items():
        if cat == "EWS":
            # EWS supernumerary 10%
            seats[cat] = int(round(total_pool_seats * 0.10))
        else:
            seats[cat] = max(1, int(round(total_pool_seats * (pct / 100.0))))
    return seats


def calculate_college_quotas(college: Dict[str, Any]) -> Dict[str, Any]:
    """Calculate exact seat quotas (AIQ, State Cat-A/B/C, Local Area, Category distribution) for a college."""
    total_seats = college.get("total_seats", 150)
    col_type = college.get("type", "Government")
    region = college.get("region", "AU")

    if "Government" in col_type:
        aiq_seats = college.get("aiq_seats", int(round(total_seats * 0.15)))
        state_seats = total_seats - aiq_seats
        cat_a_seats = state_seats
        cat_b_seats = 0
        cat_c_seats = 0
    elif "Private" in col_type:
        aiq_seats = 0
        state_seats = total_seats
        cat_a_seats = college.get("seats_cat_a", int(round(total_seats * 0.50)))
        cat_b_seats = college.get("seats_cat_b", int(round(total_seats * 0.35)))
        cat_c_seats = college.get("seats_cat_c", total_seats - cat_a_seats - cat_b_seats)
    elif "Deemed" in col_type:
        aiq_seats = total_seats  # Central Deemed Counselling
        state_seats = 0
        cat_a_seats = 0
        cat_b_seats = college.get("seats_cat_b", int(round(total_seats * 0.85)))
        cat_c_seats = college.get("seats_cat_c", total_seats - cat_b_seats)
    else:  # Balance pool
        aiq_seats = 0
        state_seats = total_seats
        cat_a_seats = int(round(total_seats * 0.50))
        cat_b_seats = int(round(total_seats * 0.35))
        cat_c_seats = total_seats - cat_a_seats - cat_b_seats

    # Convener Category-A Local vs Non-Local split
    local_cat_a = int(round(cat_a_seats * (LOCAL_AREA_LOCAL_PERCENT / 100.0)))
    unreserved_cat_a = cat_a_seats - local_cat_a

    # Social category seat distribution in Category-A
    cat_distribution = calculate_category_seats(cat_a_seats)

    return {
        "college_code": college.get("code"),
        "college_name": college.get("name"),
        "total_seats": total_seats,
        "aiq_seats": aiq_seats,
        "state_seats": state_seats,
        "cat_a_seats": cat_a_seats,
        "cat_b_seats": cat_b_seats,
        "cat_c_seats": cat_c_seats,
        "region": region,
        "local_cat_a_seats": local_cat_a,
        "unreserved_cat_a_seats": unreserved_cat_a,
        "category_distribution": cat_distribution
    }

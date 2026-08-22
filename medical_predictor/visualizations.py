"""Plotly interactive visualizations for AP NEET UG Counselling and Analytics."""

import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from typing import Dict, List, Any


def create_rank_score_curve(df_merit: pd.DataFrame, cand_rank: int = None, cand_score: int = None) -> go.Figure:
    """Plot NEET Score vs NEET Rank curve across all 14,310 AP applicants."""
    # Sample 500 points for smooth ultra-fast rendering
    step = max(1, len(df_merit) // 500)
    sample_df = df_merit.iloc[::step].copy()

    fig = go.Figure()

    # Base curve
    fig.add_trace(go.Scatter(
        x=sample_df["NEET Rank"],
        y=sample_df["NEET Score"],
        mode="lines",
        name="AP Merit Trajectory",
        line=dict(color="#3B82F6", width=3),
        hovertemplate="NEET Rank: %{x}<br>NEET Score: %{y}<extra></extra>"
    ))

    # Candidate marker
    if cand_rank and cand_score:
        fig.add_trace(go.Scatter(
            x=[cand_rank],
            y=[cand_score],
            mode="markers+text",
            name="Your Position",
            text=[f"Rank: {cand_rank:,}<br>Score: {cand_score}"],
            textposition="top right",
            marker=dict(color="#EF4444", size=14, symbol="star", line=dict(color="#FFFFFF", width=2)),
            hovertemplate="<b>Your Position</b><br>Rank: %{x}<br>Score: %{y}<extra></extra>"
        ))

    fig.update_layout(
        title="<b>AP NEET UG Rank vs Score Distribution</b>",
        xaxis_title="NEET All India Rank",
        yaxis_title="NEET Score (out of 720)",
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0.8)",
        plot_bgcolor="rgba(15, 23, 42, 0.6)",
        font=dict(family="Inter, sans-serif", color="#F8FAFC"),
        margin=dict(l=40, r=40, t=50, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    return fig


def create_category_distribution_chart(df_merit: pd.DataFrame) -> go.Figure:
    """Create interactive bar chart of candidate counts per social category."""
    cat_counts = df_merit["Category"].value_counts().reset_index()
    cat_counts.columns = ["Category", "Count"]
    cat_counts = cat_counts.sort_values(by="Count", ascending=True)

    fig = go.Figure(go.Bar(
        x=cat_counts["Count"],
        y=cat_counts["Category"],
        orientation="h",
        marker=dict(
            color=cat_counts["Count"],
            colorscale="Tealgrn",
            showscale=False
        ),
        text=cat_counts["Count"],
        textposition="outside",
        hovertemplate="Category: %{y}<br>Applicants: %{x:,}<extra></extra>"
    ))

    fig.update_layout(
        title="<b>Category & Sub-Caste Applicant Distribution (Total: 14,310)</b>",
        xaxis_title="Number of Applicants",
        yaxis_title="Social Category",
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0.8)",
        plot_bgcolor="rgba(15, 23, 42, 0.6)",
        font=dict(family="Inter, sans-serif", color="#F8FAFC"),
        margin=dict(l=40, r=40, t=50, b=40)
    )
    return fig


def create_area_distribution_chart(df_merit: pd.DataFrame) -> go.Figure:
    """Create donut chart showing regional distribution (AU vs SVU vs Non-Local)."""
    area_counts = df_merit["Area"].value_counts().reset_index()
    area_counts.columns = ["Area", "Count"]

    colors = {"AU": "#3B82F6", "SVU": "#10B981", "APNL": "#F59E0B"}
    chart_colors = [colors.get(a, "#6B7280") for a in area_counts["Area"]]

    fig = go.Figure(data=[go.Pie(
        labels=area_counts["Area"],
        values=area_counts["Count"],
        hole=0.55,
        marker=dict(colors=chart_colors),
        textinfo="label+percent",
        hovertemplate="Region: %{label}<br>Applicants: %{value:,}<br>Share: %{percent}<extra></extra>"
    )])

    fig.update_layout(
        title="<b>Regional Distribution (Presidential Order)</b>",
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0.8)",
        plot_bgcolor="rgba(15, 23, 42, 0.6)",
        font=dict(family="Inter, sans-serif", color="#F8FAFC"),
        margin=dict(l=20, r=20, t=40, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=-0.1, xanchor="center", x=0.5)
    )
    return fig


def create_probability_gauge(prob_pct: int) -> go.Figure:
    """Create admission probability dial gauge."""
    if prob_pct >= 85:
        bar_color = "#10B981"  # Emerald Green
    elif prob_pct >= 70:
        bar_color = "#3B82F6"  # Blue
    elif prob_pct >= 50:
        bar_color = "#EAB308"  # Yellow
    elif prob_pct >= 30:
        bar_color = "#F97316"  # Orange
    else:
        bar_color = "#EF4444"  # Red

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=prob_pct,
        number=dict(suffix="%", font=dict(size=36, color="#F8FAFC")),
        gauge=dict(
            axis=dict(range=[0, 100], tickwidth=1, tickcolor="#94A3B8"),
            bar=dict(color=bar_color, thickness=0.8),
            bgcolor="rgba(30, 41, 59, 0.7)",
            borderwidth=1,
            bordercolor="#475569",
            steps=[
                dict(range=[0, 30], color="rgba(239, 68, 68, 0.2)"),
                dict(range=[30, 60], color="rgba(234, 179, 8, 0.2)"),
                dict(range=[60, 85], color="rgba(59, 130, 246, 0.2)"),
                dict(range=[85, 100], color="rgba(16, 185, 129, 0.2)")
            ]
        )
    ))

    fig.update_layout(
        title="<b>Admission Confidence Index</b>",
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0.8)",
        font=dict(family="Inter, sans-serif", color="#F8FAFC"),
        height=220,
        margin=dict(l=25, r=25, t=40, b=20)
    )
    return fig


def create_cutoff_comparison_chart(predictions: List[Dict[str, Any]], candidate_rank: int, max_colleges: int = 15) -> go.Figure:
    """Create horizontal bar chart comparing candidate rank against college cutoffs."""
    sub_list = predictions[:max_colleges][::-1]  # Reverse for bottom-up bar chart
    names = [c["name"][:30] + ("..." if len(c["name"]) > 30 else "") for c in sub_list]
    cutoffs = [c["calculated_cutoff"] for c in sub_list]
    colors = [
        "#10B981" if c["probability_status"] == "CONFIRMED"
        else "#3B82F6" if c["probability_status"] == "HIGH CHANCE"
        else "#EAB308" if "MODERATE" in c["probability_status"]
        else "#F97316" if "LOW" in c["probability_status"]
        else "#EF4444"
        for c in sub_list
    ]

    fig = go.Figure()

    # Cutoff bars
    fig.add_trace(go.Bar(
        y=names,
        x=cutoffs,
        orientation="h",
        marker=dict(color=colors),
        name="Calculated Cutoff Rank",
        hovertemplate="College: %{y}<br>Cutoff Rank: %{x:,}<extra></extra>"
    ))

    # Candidate Rank vertical line
    fig.add_vline(
        x=candidate_rank,
        line_width=2.5,
        line_dash="dash",
        line_color="#F43F5E",
        annotation_text=f"Your Rank: {candidate_rank:,}",
        annotation_position="top right"
    )

    fig.update_layout(
        title="<b>Top College Cutoff Thresholds vs Your Rank</b>",
        xaxis_title="NEET Rank (Higher Bar = Easier Admission)",
        yaxis_title="",
        template="plotly_dark",
        paper_bgcolor="rgba(15, 23, 42, 0.8)",
        plot_bgcolor="rgba(15, 23, 42, 0.6)",
        font=dict(family="Inter, sans-serif", color="#F8FAFC"),
        margin=dict(l=40, r=40, t=50, b=40),
        height=450
    )
    return fig

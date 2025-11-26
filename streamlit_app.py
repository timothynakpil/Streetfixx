"""
StreetFix web application for road management, analytics, and image-assisted reporting.
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict

import altair as alt
import pandas as pd
import streamlit as st
from PIL import Image

from streetfix.data import create_report, filter_by_regions, load_reports, save_reports
from streetfix.image_processing import analyze_road_surface, describe_severity

st.set_page_config(page_title="StreetFix | Road Management", page_icon="🚧", layout="wide")

PH_LOCATIONS: Dict[str, Dict[str, float | str]] = {
    "Manila": {"province": "Metro Manila", "region": "NCR", "lat": 14.5995, "lon": 120.9842},
    "Quezon City": {"province": "Metro Manila", "region": "NCR", "lat": 14.676, "lon": 121.0437},
    "Cebu City": {"province": "Cebu", "region": "Central Visayas", "lat": 10.3157, "lon": 123.8854},
    "Davao City": {"province": "Davao del Sur", "region": "Davao Region", "lat": 7.1907, "lon": 125.4553},
    "Baguio City": {"province": "Benguet", "region": "Cordillera", "lat": 16.4023, "lon": 120.596},
    "Iloilo City": {"province": "Iloilo", "region": "Western Visayas", "lat": 10.7202, "lon": 122.5621},
    "Zamboanga City": {"province": "Zamboanga del Sur", "region": "Zamboanga Peninsula", "lat": 6.9214, "lon": 122.079},
    "Cagayan de Oro": {"province": "Misamis Oriental", "region": "Northern Mindanao", "lat": 8.4542, "lon": 124.6319},
    "Naga City": {"province": "Camarines Sur", "region": "Bicol Region", "lat": 13.6218, "lon": 123.1948},
    "Tacloban City": {"province": "Leyte", "region": "Eastern Visayas", "lat": 11.2433, "lon": 125.0083},
}


@st.cache_data
def get_reports() -> pd.DataFrame:
    return load_reports()


def refresh_data(updated: pd.DataFrame) -> None:
    save_reports(updated)
    st.session_state["reports"] = updated


if "reports" not in st.session_state:
    st.session_state["reports"] = get_reports()

reports = st.session_state["reports"]

st.title("StreetFix: Philippines Road Management")
st.caption("Create actionable road reports, explore analytics per area, and triage issues with quick image analysis.")

overview_tab, report_tab, analytics_tab, image_tab = st.tabs(
    ["Overview", "Create Report", "Regional Analytics", "Image Lab"]
)

with overview_tab:
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Reports", len(reports))
    col2.metric("Open Cases", int((reports["status"] == "Open").sum()))
    col3.metric("Average Severity", f"{reports['severity'].mean():.1f} / 5")
    col4.metric("Regions Covered", reports["region"].nunique())

    st.subheader("Latest activity")
    st.dataframe(
        reports.sort_values("created_at", ascending=False).head(10).assign(
            created_at=lambda df: df["created_at"].dt.strftime("%Y-%m-%d")
        ),
        use_container_width=True,
    )

    st.subheader("National view")
    st.map(reports[["latitude", "longitude"]].rename(columns={"latitude": "lat", "longitude": "lon"}))

with report_tab:
    st.subheader("Log a new road issue")
    st.markdown(
        "Provide details and optionally attach a photo. StreetFix will highlight stressed surfaces and include a quick risk readout."
    )

    with st.form("report_form"):
        left, right = st.columns([2, 1])
        with left:
            area_name = st.selectbox("Area", sorted(PH_LOCATIONS.keys()))
            issue_type = st.selectbox(
                "Issue type",
                ["Pothole", "Road Crack", "Drainage Issue", "Surface Wear", "Signage"],
            )
            description = st.text_area("Description", placeholder="Describe the issue and nearby landmarks")
        with right:
            severity = st.slider("Severity", min_value=1, max_value=5, value=3)
            status = st.selectbox("Status", ["Open", "In Progress", "Resolved"])
            upload = st.file_uploader("Attach road photo", type=["png", "jpg", "jpeg"])

        analyzed_image = None
        analysis_summary = None
        if upload:
            raw_image = Image.open(upload)
            analysis = analyze_road_surface(raw_image)
            analyzed_image = analysis.processed_image
            analysis_summary = analysis

        submit = st.form_submit_button("Save report")

    if submit:
        location = PH_LOCATIONS[area_name]
        new_reports = create_report(
            reports,
            area_name=area_name,
            province=str(location["province"]),
            region=str(location["region"]),
            issue_type=issue_type,
            severity=severity,
            status=status,
            latitude=float(location["lat"]),
            longitude=float(location["lon"]),
            description=description or "Details not provided",
            created_at=datetime.utcnow(),
        )
        refresh_data(new_reports)
        reports = new_reports
        st.success("Report saved and analytics refreshed.")

        if analysis_summary:
            st.info(
                f"Image triage: {describe_severity(analysis_summary.severity_score)} (score {analysis_summary.severity_score:.2f})."
            )

    if analyzed_image:
        st.markdown("### Image triage preview")
        col_img1, col_img2 = st.columns(2)
        with col_img1:
            st.image(upload, caption="Uploaded photo", use_column_width=True)
        with col_img2:
            st.image(analyzed_image, caption="Surface stress heatmap", use_column_width=True)

with analytics_tab:
    st.subheader("Regional analytics")
    selected_regions = st.multiselect(
        "Filter regions", options=sorted(reports["region"].unique()), default=[]
    )
    filtered = filter_by_regions(reports, selected_regions)

    col_a, col_b = st.columns([1, 1])
    with col_a:
        status_chart = (
            alt.Chart(filtered)
            .mark_bar()
            .encode(
                x=alt.X("status:N", title="Status"),
                y=alt.Y("count():Q", title="Reports"),
                color="status:N",
                column=alt.Column("region:N", title="Region", header=alt.Header(labelAngle=0)),
            )
        )
        st.altair_chart(status_chart, use_container_width=True)

    with col_b:
        severity_chart = (
            alt.Chart(filtered)
            .mark_bar()
            .encode(
                x=alt.X("area_name:N", title="Area"),
                y=alt.Y("mean(severity):Q", title="Average severity"),
                color="region:N",
            )
        )
        st.altair_chart(severity_chart, use_container_width=True)

    st.markdown("### Timeline")
    timeline = (
        alt.Chart(filtered)
        .mark_line(point=True)
        .encode(
            x=alt.X("yearmonth(created_at):T", title="Month"),
            y=alt.Y("count():Q", title="Reports"),
            color="region:N",
        )
    )
    st.altair_chart(timeline, use_container_width=True)

    st.markdown("### Data table")
    st.dataframe(
        filtered.assign(created_at=lambda df: df["created_at"].dt.strftime("%Y-%m-%d")),
        use_container_width=True,
    )

with image_tab:
    st.subheader("Image diagnostics")
    st.write(
        "Upload any road photo to estimate surface stress. High contrast areas indicate potential cracks, potholes, or worn pavement."
    )
    uploaded = st.file_uploader("Upload a road image", type=["png", "jpg", "jpeg"], key="image_lab")
    if uploaded:
        raw_image = Image.open(uploaded)
        analysis = analyze_road_surface(raw_image)
        col1, col2 = st.columns(2)
        with col1:
            st.image(raw_image, caption="Original", use_column_width=True)
        with col2:
            st.image(analysis.processed_image, caption="Surface heatmap", use_column_width=True)

        st.metric("Estimated severity", f"{analysis.severity_score:.2f}", help="0 = stable surface, 1 = critical stress")
        st.write(describe_severity(analysis.severity_score))
        st.json(analysis.detail)

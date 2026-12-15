
import streamlit as st
import pandas as pd
import os

from dotenv import load_dotenv
from lead_engine import (
    get_leads,
    get_top_leads,
    save_leads,
    initialize_database
)
from sources import fetch_all_sources

load_dotenv()
initialize_database()

st.set_page_config(
    page_title="Lead Intelligence",
    page_icon="🎯",
    layout="wide"
)

st.title("🎯 Lead Intelligence Dashboard")
st.caption("Multi-source business lead discovery and management")

# Sidebar
st.sidebar.header("Lead Filters")

industry = st.sidebar.selectbox(
    "Select Industry",
    [
        "All",
        "Solar",
        "Education",
        "Real Estate",
        "Banking Societies",
        "Other"
    ]
)

limit = st.sidebar.selectbox(
    "Number of Leads",
    [10, 25, 50, 100, 250]
)

search = st.sidebar.text_input(
    "Search company / location"
)

# Data collection
st.sidebar.divider()
st.sidebar.subheader("Data Collection")

if st.sidebar.button("Fetch Latest Leads", use_container_width=True):
    with st.spinner("Collecting leads from connected sources..."):
        new_leads = fetch_all_sources()
        count = save_leads(new_leads)

    st.sidebar.success(f"Processed {count} lead records")

if st.sidebar.button("Refresh Dashboard", use_container_width=True):
    st.rerun()

# Load data
all_leads = get_leads()
filtered = get_top_leads(industry, limit)

if search:
    mask = (
        filtered["company"].str.contains(search, case=False, na=False)
        | filtered["location"].str.contains(search, case=False, na=False)
    )
    filtered = filtered[mask]

# Metrics
total = len(all_leads)
solar = len(all_leads[all_leads["industry"] == "Solar"])
education = len(all_leads[all_leads["industry"] == "Education"])
real_estate = len(all_leads[all_leads["industry"] == "Real Estate"])

c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Leads", total)
c2.metric("Solar Leads", solar)
c3.metric("Education Leads", education)
c4.metric("Real Estate Leads", real_estate)

st.divider()

# Industry chart
st.subheader("Industry Distribution")

if not all_leads.empty:
    industry_data = all_leads["industry"].value_counts()
    st.bar_chart(industry_data)

st.divider()

# Lead table
st.subheader(f"🏆 Top {limit} Leads")

if filtered.empty:
    st.info(
        "No leads found. Upload a CSV or connect a data source."
    )
else:
    display_columns = [
        "company",
        "industry",
        "location",
        "website",
        "contact_person",
        "email",
        "phone",
        "source",
        "lead_score"
    ]

    st.dataframe(
        filtered[display_columns],
        use_container_width=True,
        hide_index=True,
        column_config={
            "website": st.column_config.LinkColumn(
                "Website"
            ),
            "lead_score": st.column_config.ProgressColumn(
                "Lead Score",
                min_value=0,
                max_value=100
            )
        }
    )

    csv = filtered.to_csv(index=False).encode("utf-8")

    st.download_button(
        "⬇️ Download Leads CSV",
        data=csv,
        file_name="top_50_leads.csv",
        mime="text/csv"
    )

    excel = filtered.to_excel(index=False) if False else None

    from io import BytesIO

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        filtered.to_excel(
            writer,
            index=False,
            sheet_name="Top Leads"
        )

    st.download_button(
        "⬇️ Download Excel",
        data=output.getvalue(),
        file_name="top_50_leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

st.divider()

# CSV upload
st.subheader("📁 Import Leads Manually")

uploaded_file = st.file_uploader(
    "Upload a CSV file",
    type=["csv"]
)

if uploaded_file:
    uploaded_df = pd.read_csv(uploaded_file)

    st.write("Preview:")
    st.dataframe(uploaded_df.head())

    if st.button("Import Uploaded Leads"):
        count = save_leads(uploaded_df)
        st.success(f"Processed {count} records")
        st.rerun()

st.caption(
    "Lead scores are completeness-based, not verified buying intent. "
    "Always validate contact information before outreach."
)

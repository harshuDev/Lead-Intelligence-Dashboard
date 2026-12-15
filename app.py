
import streamlit as st
import pandas as pd
import os
import hmac
from io import BytesIO

from dotenv import load_dotenv

from lead_engine import (
    get_leads,
    get_top_leads,
    save_leads,
    initialize_database
)

from sources import fetch_all_sources


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Lead Intelligence",
    page_icon="🎯",
    layout="wide"
)


# --------------------------------------------------
# LOAD ENVIRONMENT
# --------------------------------------------------

load_dotenv()


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def login():

    # Read credentials from Streamlit Cloud Secrets
    try:
        correct_username = st.secrets["DASHBOARD_USERNAME"]
        correct_password = st.secrets["DASHBOARD_PASSWORD"]

    except Exception:
        st.error(
            "Login credentials are not configured. "
            "Please add DASHBOARD_USERNAME and "
            "DASHBOARD_PASSWORD in Streamlit Cloud Secrets."
        )
        return False

    # Check existing login session
    if st.session_state.get("authenticated", False):
        return True

    # Login screen
    st.markdown(
        "<h1 style='text-align:center;'>🎯 Lead Intelligence</h1>",
        unsafe_allow_html=True
    )

    st.markdown(
        "<p style='text-align:center;'>"
        "Secure Administrator Login"
        "</p>",
        unsafe_allow_html=True
    )

    st.divider()

    col1, col2, col3 = st.columns([1, 2, 1])

    with col2:

        username = st.text_input(
            "Username",
            placeholder="Enter username"
        )

        password = st.text_input(
            "Password",
            type="password",
            placeholder="Enter password"
        )

        if st.button("Login", use_container_width=True):

            username_ok = hmac.compare_digest(
                str(username),
                str(correct_username)
            )

            password_ok = hmac.compare_digest(
                str(password),
                str(correct_password)
            )

            if username_ok and password_ok:

                st.session_state["authenticated"] = True

                st.rerun()

            else:
                st.error("Incorrect username or password.")

    st.caption(
        "Authorized access only."
    )

    return False


# Stop application until login succeeds
if not login():
    st.stop()


# --------------------------------------------------
# DATABASE INITIALIZATION
# --------------------------------------------------

initialize_database()


# --------------------------------------------------
# DASHBOARD HEADER
# --------------------------------------------------

header1, header2 = st.columns([4, 1])

with header1:
    st.title("🎯 Lead Intelligence Dashboard")
    st.caption(
        "Multi-source business lead discovery and management"
    )

with header2:
    st.write("")
    if st.button("Logout", use_container_width=True):

        st.session_state["authenticated"] = False

        st.rerun()


st.divider()


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

st.sidebar.title("Lead Filters")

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
    [10, 25, 50, 100, 250],
    index=2
)

search = st.sidebar.text_input(
    "Search company / location"
)


# --------------------------------------------------
# DATA COLLECTION
# --------------------------------------------------

st.sidebar.divider()

st.sidebar.subheader("Data Collection")

if st.sidebar.button(
    "Fetch Latest Leads",
    use_container_width=True
):

    with st.spinner(
        "Collecting leads from connected sources..."
    ):

        try:
            new_leads = fetch_all_sources()

            count = save_leads(new_leads)

            st.sidebar.success(
                f"Processed {count} lead records"
            )

            st.rerun()

        except Exception as error:

            st.sidebar.error(
                f"Data collection failed: {error}"
            )


if st.sidebar.button(
    "Refresh Dashboard",
    use_container_width=True
):

    st.rerun()


# --------------------------------------------------
# LOAD LEADS
# --------------------------------------------------

all_leads = get_leads()

filtered = get_top_leads(
    industry,
    limit
)


# --------------------------------------------------
# SEARCH FILTER
# --------------------------------------------------

if search:

    mask = (
        filtered["company"].str.contains(
            search,
            case=False,
            na=False
        )
        |
        filtered["location"].str.contains(
            search,
            case=False,
            na=False
        )
    )

    filtered = filtered[mask]


# --------------------------------------------------
# DASHBOARD METRICS
# --------------------------------------------------

total = len(all_leads)

solar = len(
    all_leads[
        all_leads["industry"] == "Solar"
    ]
)

education = len(
    all_leads[
        all_leads["industry"] == "Education"
    ]
)

real_estate = len(
    all_leads[
        all_leads["industry"] == "Real Estate"
    ]
)

banking = len(
    all_leads[
        all_leads["industry"] == "Banking Societies"
    ]
)


c1, c2, c3, c4, c5 = st.columns(5)

c1.metric("Total Leads", total)

c2.metric("Solar", solar)

c3.metric("Education", education)

c4.metric("Real Estate", real_estate)

c5.metric("Banking Societies", banking)


st.divider()


# --------------------------------------------------
# INDUSTRY DISTRIBUTION
# --------------------------------------------------

st.subheader("📊 Industry Distribution")

if not all_leads.empty:

    industry_data = (
        all_leads["industry"].value_counts()
    )

    st.bar_chart(industry_data)

else:

    st.info(
        "No leads available yet. "
        "Connect a data source or upload a CSV."
    )


st.divider()


# --------------------------------------------------
# LEAD TABLE
# --------------------------------------------------

st.subheader(
    f"🏆 Top {limit} Leads"
)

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


    # --------------------------------------------------
    # CSV EXPORT
    # --------------------------------------------------

    csv = filtered.to_csv(
        index=False
    ).encode("utf-8")

    st.download_button(
        "⬇️ Download Leads CSV",
        data=csv,
        file_name="top_50_leads.csv",
        mime="text/csv"
    )


    # --------------------------------------------------
    # EXCEL EXPORT
    # --------------------------------------------------

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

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


# --------------------------------------------------
# CSV UPLOAD
# --------------------------------------------------

st.subheader("📁 Import Leads Manually")

uploaded_file = st.file_uploader(
    "Upload a CSV file",
    type=["csv"]
)

if uploaded_file:

    try:

        uploaded_df = pd.read_csv(
            uploaded_file
        )

        st.write("Preview:")
        st.dataframe(
            uploaded_df.head(),
            use_container_width=True
        )

        if st.button("Import Uploaded Leads"):

            count = save_leads(
                uploaded_df
            )

            st.success(
                f"Processed {count} lead records."
            )

            st.rerun()

    except Exception as error:

        st.error(
            f"CSV import failed: {error}"
        )


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Lead Intelligence Dashboard | "
    "Administrator Access Only | "
    "Lead scores indicate data completeness, "
    "not verified buying intent."
)

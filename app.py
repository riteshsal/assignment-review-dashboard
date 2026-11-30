import streamlit as st
import pandas as pd

if st.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

st.set_page_config(
    page_title="Assignment Review Dashboard",
    layout="wide"
)

st.title("Assignment Review Dashboard")
st.write("AI-assisted candidate assignment review system")

# Google Sheet CSV URL
SHEET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQ4mvaJ-D26o-CyptjN67WPA-KLQPyqy29CUm0cP2TZLPO28KFYw5JlrBBmzyEO5tocbgyrhG7uJIcV/pub?output=csv"

# Load candidate submissions
@st.cache_data(ttl=10)
def load_data():
    return pd.read_csv(SHEET_URL)

df = load_data()

# Dashboard metrics
total_candidates = len(df)

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Total Candidates", total_candidates)

with col2:
    st.metric("Pending Reviews", total_candidates)

with col3:
    st.metric("Reviewed", 0)

st.divider()

st.subheader("Candidate Submissions")

st.dataframe(
    df,
    column_config={
        "Assignment Submission (PDF) ": st.column_config.LinkColumn(
            "Assignment PDF",
            display_text="📄 Open PDF"
        )
    },
    use_container_width=True,
    hide_index=True
)
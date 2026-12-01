import streamlit as st
import pandas as pd
import os
import fitz
from groq import Groq
from dotenv import load_dotenv
import requests
import gspread
from google.oauth2.service_account import Credentials

load_dotenv()

# -----------------------------
# Page Configuration
# -----------------------------

st.set_page_config(
    page_title="Assignment Review Dashboard",
    layout="wide"
)

# -----------------------------
# Google Sheets Connection
# -----------------------------

scopes = [
    "https://www.googleapis.com/auth/spreadsheets"
]

credentials = Credentials.from_service_account_info(
    st.secrets["gcp_service_account"],
    scopes=scopes
)

gc = gspread.authorize(credentials)

SHEET_ID = "1GJkburWTwkLtZ9F4cAQ54kJoD86KqnBugXLJt9M1024"

sheet = gc.open_by_key(SHEET_ID).sheet1

# -----------------------------
# Groq Connection
# -----------------------------

client = Groq(
    api_key=st.secrets["GROQ_API_KEY"]
)

# -----------------------------
# Google Sheet CSV URL
# -----------------------------

SHEET_URL = "https://docs.google.com/spreadsheets/d/e/2PACX-1vQ4mvaJ-D26o-CyptjN67WPA-KLQPyqy29CUm0cP2TZLPO28KFYw5JlrBBmzyEO5tocbgyrhG7uJIcV/pub?output=csv"

# -----------------------------
# Session State
# -----------------------------



# -----------------------------
# Load Candidate Data
# -----------------------------

@st.cache_data(ttl=10)
def load_data():
    return pd.read_csv(SHEET_URL)


df = load_data()

# -----------------------------
# Functions
# -----------------------------

def generate_summary(pdf_path):

    doc = fitz.open(pdf_path)

    text = ""

    for page in doc:
        text += page.get_text()

    doc.close()

    prompt = f"""
You are helping an HR reviewer understand a candidate's assignment.

Summarize the assignment briefly and clearly.

Include:
1. Project Overview
2. Approach Used
3. Technologies Used
4. Main Outcome

Assignment text:
{text}
"""

    response = client.chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content


def download_pdf(url, output_path="candidate_assignment.pdf"):

    if "id=" in url:
        file_id = url.split("id=")[1].split("&")[0]

    elif "/file/d/" in url:
        file_id = url.split("/file/d/")[1].split("/")[0]

    else:
        raise ValueError("Could not find Google Drive file ID.")

    download_url = (
        f"https://drive.google.com/uc?export=download&id={file_id}"
    )

    response = requests.get(download_url)

    response.raise_for_status()

    if not response.content.startswith(b"%PDF"):
        raise ValueError(
            "Google Drive did not return a PDF. "
            "Make sure the uploaded file is accessible."
        )

    with open(output_path, "wb") as file:
        file.write(response.content)

    return output_path


def save_ai_summary(email, summary):

    email_cell = sheet.find(email)

    summary_column = sheet.find("AI Summary").col

    sheet.update_cell(
        email_cell.row,
        summary_column,
        summary
    )


def save_review(email, marks, feedback):

    row = sheet.find(email).row

    marks_column = sheet.find("Marks").col
    feedback_column = sheet.find("HR Feedback").col
    status_column = sheet.find("Review Status").col

    sheet.update_cell(
        row,
        marks_column,
        marks
    )

    sheet.update_cell(
        row,
        feedback_column,
        feedback
    )

    sheet.update_cell(
        row,
        status_column,
        "Reviewed"
    )

def get_review(email):
    row = sheet.find(email).row

    marks_column = sheet.find("Marks").col
    feedback_column = sheet.find("HR Feedback").col
    status_column = sheet.find("Review Status").col

    marks = sheet.cell(row, marks_column).value
    feedback = sheet.cell(row, feedback_column).value
    status = sheet.cell(row, status_column).value

    return marks, feedback, status

# -----------------------------
# Refresh Button
# -----------------------------

if st.button("🔄 Refresh Data"):
    st.cache_data.clear()
    st.rerun()

# -----------------------------
# Dashboard Header
# -----------------------------

st.title("Assignment Review Dashboard")

st.write(
    "AI-assisted candidate assignment review system"
)

# -----------------------------
# Dashboard Metrics
# -----------------------------

total_candidates = len(df)

review_status_column = sheet.find("Review Status").col

review_statuses = sheet.col_values(review_status_column)

reviewed_count = review_statuses.count("Reviewed")

pending_count = total_candidates - reviewed_count

col1, col2, col3 = st.columns(3)

with col1:
    st.metric(
        "Total Candidates",
        total_candidates
    )

with col2:
    st.metric(
        "Pending Reviews",
        pending_count
    )

with col3:
    st.metric(
        "Reviewed",
        reviewed_count
    )

st.divider()

# -----------------------------
# Candidate Submissions
# -----------------------------

st.subheader("Candidate Submissions")

for index, row in df.iterrows():

    candidate_id = row["Email"]

    summary_key = f"summary_{candidate_id}"

    # Candidate information

    st.write(f"### {row['Name']}")

    st.write(
        f"**Department:** {row['Department']}"
    )

    st.write(
        f"**Assignment:** {row['Assignment Name']}"
    )

    pdf_url = row["Assignment Submission (PDF) "]

    st.markdown(
        f"[📄 Open Assignment PDF]({pdf_url})"
    )

    # -------------------------
    # AI Summary
    # -------------------------

    if summary_key not in st.session_state:

        row_number = sheet.find(candidate_id).row

        summary_column = sheet.find("AI Summary").col

        existing_summary = sheet.cell(
            row_number,
            summary_column
        ).value

        if existing_summary:

            st.session_state[summary_key] = existing_summary

        else:

            with st.spinner("Generating AI summary..."):

                pdf_path = download_pdf(pdf_url)

                summary = generate_summary(pdf_path)

                save_ai_summary(
                    candidate_id,
                    summary
                )

            st.session_state[summary_key] = summary

    # View Summary

    if st.button(
        "🤖 View AI Summary",
        key=f"view_{index}"
    ):

        st.write(
            st.session_state[summary_key]
        )

    # -------------------------
    # HR Review
    # -------------------------

    st.subheader("HR Review")

    existing_marks, existing_feedback, existing_status = get_review(
        candidate_id
    )

    if existing_status == "Reviewed":
        st.success("✅ Reviewed")

    marks = st.number_input(
        "Marks",
        min_value=0,
        max_value=100,
        value=int(existing_marks) if existing_marks else 0,
        key=f"marks_{index}"
    )

    feedback = st.text_area(
        "Feedback",
        value=existing_feedback if existing_feedback else "",
        key=f"feedback_{index}"
    )

    if st.button(
    "✅ Submit Review",
    key=f"review_{index}"
):

        save_review(
            candidate_id,
            marks,
            feedback
        )

        st.success(
            "Review saved successfully!"
        )

        st.rerun()

        st.write(
            "**Marks:**",
            marks
        )

        st.write(
            "**Feedback:**",
            feedback
        )

    st.divider()
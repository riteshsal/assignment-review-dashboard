import os
import fitz
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def extract_text_from_pdf(pdf_path):
    doc = fitz.open(pdf_path)

    text = ""

    for page in doc:
        text += page.get_text()

    doc.close()

    return text


def generate_summary(text):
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
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        temperature=0.2
    )

    return response.choices[0].message.content


pdf_path = "Smart_Bill_Organizer_Submission.pdf"

text = extract_text_from_pdf(pdf_path)

summary = generate_summary(text)

print(summary)
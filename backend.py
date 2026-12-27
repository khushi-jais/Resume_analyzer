import os
import PyPDF2
from dotenv import load_dotenv
from google import genai
from google.genai import types

# Loads the API key securely from the .env file
load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def read_resume(file_path):
    text = ""
    reader = PyPDF2.PdfReader(file_path)
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text

def analyze_resume(text):
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=f"""
You are an expert ATS resume analyzer.

Analyze the resume below and return detailed ATS score and structured feedback.

Resume:
{text}

Return in JSON format with these exact keys:
- ats_score (integer 0-100)
- rating_label (short text like "Good Resume!", "Excellent Resume!", or "Needs Improvement")
- rating_subtext (short text like "You're on the right track.")
- profile_summary (2-3 lines concise summary of the candidate)
- key_skills (list of top 6-10 technical/professional skills extracted from resume)
- experience_summary (2-3 lines summarizing total years of experience, companies, and core work)
- strengths (list of 3-4 concise points)
- weaknesses (list of 3-4 concise areas of improvement)
- recommended_roles (list of 3 best-fit job titles)
- tips (list of 3 actionable tips to improve the resume)
""",
        config=types.GenerateContentConfig(
            response_mime_type="application/json"
        ),
    )
    return response.text

if __name__ == "__main__":
    import tkinter as tk
    from tkinter import filedialog

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    file_name = filedialog.askopenfilename(
        title="Select Resume PDF", filetypes=[("PDF Files", "*.pdf")]
    )
    if file_name:
        with open(file_name, "rb") as f:
            resume_text = read_resume(f)
        print(analyze_resume(resume_text))

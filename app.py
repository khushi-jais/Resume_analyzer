import html
import io
import json

import streamlit as st

from backend import analyze_resume, read_resume

st.set_page_config(page_title="ResumeAI", page_icon="✨", layout="wide")

st.markdown("""
<style>
.stApp {background: radial-gradient(900px 500px at 85% -10%, #2a1d5c 0%, #080D1B 60%); color:#F8FAFC;}
header[data-testid="stHeader"] {background:transparent;}
[data-testid="stSidebar"] {background:#0D1426; border-right:1px solid #ffffff14;}
.stApp h1,.stApp h2,.stApp h3,.stApp p,.stApp label,.stApp li {color:#F8FAFC;}
.stApp .muted, .stApp .muted p {color:#94A3B8;}
.stButton>button, .stDownloadButton>button {background:linear-gradient(90deg,#8B5CF6,#6366F1);
  color:#fff; border:0; border-radius:10px; font-weight:600; transition:.2s;}
.stButton>button:hover, .stDownloadButton>button:hover {filter:brightness(1.15); transform:translateY(-2px); color:#fff;}
.stButton>button:disabled {opacity:.4;}
[data-testid="stFileUploaderDropzone"] {background:#111C31; border:2px dashed #8B5CF6; border-radius:16px; padding:32px;}
[data-testid="stFileUploaderDropzone"] * {color:#F8FAFC;}
[data-testid="stFileUploaderDropzone"] button {background:#1d2a47;}
[data-testid="stExpander"] details {background:#111C31; border:1px solid #ffffff1a; border-radius:12px;}
[data-testid="stExpander"] summary:hover {background:#1d2a47;}
.card {background:#111C31cc; border:1px solid #ffffff1a; border-radius:16px; padding:20px; margin-bottom:16px; transition:border-color .2s;}
.card:hover {border-color:#8B5CF6;}
.card h4 {margin:0 0 10px; padding:0; color:#F8FAFC; font-size:1rem;}
.pill {display:inline-block; margin:4px; padding:6px 14px; border-radius:99px; background:#22D3EE18; border:1px solid #22D3EE55; color:#a5f3fc;}
.item {padding:10px 14px; margin:8px 0; border-radius:10px; background:#ffffff08; border-left:3px solid var(--c);}
.ring {width:170px; height:170px; border-radius:50%; margin:8px auto; display:grid; place-items:center;
  background:conic-gradient(var(--c) calc(var(--s)*1%), #ffffff14 0);}
.ring div {width:136px; height:136px; border-radius:50%; background:#111C31; display:grid; place-content:center; text-align:center;}
.ring b {font-size:44px; line-height:1;}
.center {text-align:center;}
</style>
""", unsafe_allow_html=True)

PAGES = ["📊 Overview", "🧠 Skills", "💼 Experience", "🎯 ATS score",
         "💡 Suggestions", "🚀 Career roles", "📤 New analysis", "ℹ️ About"]
UPLOAD = PAGES[6]

state = st.session_state
state.setdefault("data", None)
state.setdefault("page", UPLOAD)
state.setdefault("file", None)        # (name, bytes)
state.setdefault("uploader_key", 0)
state.setdefault("done", set())


# page change requested during the last run (must happen before the sidebar radio)
if "goto" in state:
    state.page = state.pop("goto")


def go(page):
    state.page = page


def reset():
    state.data = None
    state.file = None
    state.done = set()
    state.uploader_key += 1
    state.page = UPLOAD


def esc(value):
    """Make AI/resume text safe to place inside HTML."""
    if isinstance(value, dict):
        value = ", ".join(str(v) for v in value.values())
    return html.escape(str(value))


def as_list(key):
    value = (state.data or {}).get(key) or []
    return value if isinstance(value, list) else [value]


def card(title, body):
    st.markdown(f'<div class="card"><h4>{title}</h4>{body}</div>', unsafe_allow_html=True)


def items(title, key, color):
    body = "".join(f'<div class="item" style="--c:{color}">{esc(x)}</div>' for x in as_list(key))
    card(title, body or "Not available in this analysis.")


def skills():
    body = "".join(f'<span class="pill">{esc(s)}</span>' for s in as_list("key_skills"))
    card("Key skills", body or "No skills returned.")


def text(title, key):
    card(title, esc((state.data or {}).get(key) or "Not available in this analysis."))


def score_ring():
    try:
        score = max(0, min(100, int(float(state.data.get("ats_score", 0)))))
    except (TypeError, ValueError):
        card("ATS score", "The score was not returned in a readable form.")
        return
    color = "#22C55E" if score >= 75 else "#F59E0B" if score >= 50 else "#EF4444"
    card("ATS score",
         f'<div class="center"><div class="ring" style="--s:{score};--c:{color}">'
         f'<div><b>{score}</b>out of 100</div></div>'
         f'<b>{esc(state.data.get("rating_label", ""))}</b><br>'
         f'{esc(state.data.get("rating_subtext", ""))}</div>')


def report():
    lines = ["RESUMEAI ANALYSIS REPORT"]
    for key, value in state.data.items():
        lines.append("\n" + key.replace("_", " ").upper())
        lines += [f"- {v}" for v in value] if isinstance(value, list) else [str(value)]
    return "\n".join(lines)


with st.sidebar:
    st.markdown("## ✨ ResumeAI")
    st.radio("Navigation", PAGES, key="page", label_visibility="collapsed")
    st.button("➕ Start over", on_click=reset, use_container_width=True)
    if state.data:
        st.download_button("⬇️ Download report", report(), "resume_report.txt",
                           use_container_width=True)
    if state.file:
        st.download_button("📄 Download my resume", state.file[1], state.file[0],
                           "application/pdf", use_container_width=True)

page = state.page

if page == UPLOAD:
    st.title("Your resume deserves better. Let AI make it exceptional.")
    st.markdown('<p class="muted">Upload a PDF to see your strengths, ATS score '
                'and the changes worth making.</p>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Drop your resume here (PDF)", type=["pdf"],
                                key=f"pdf{state.uploader_key}")
    if uploaded:
        raw = uploaded.getvalue()
        st.success(f"{uploaded.name} · {len(raw) / 1024:.0f} KB")
        left, right = st.columns(2)
        right.button("🗑️ Remove file", on_click=reset, use_container_width=True)
        if left.button("✨ Analyze resume", use_container_width=True):
            try:
                if not raw.startswith(b"%PDF"):
                    raise ValueError("This file is not a valid PDF.")
                with st.spinner("Reading your resume and asking Gemini..."):
                    content = read_resume(io.BytesIO(raw))
                    if not content.strip():
                        raise ValueError("No text found. Upload a text-based PDF, not a scan.")
                    result = json.loads(analyze_resume(content))
                    if not isinstance(result, dict):
                        raise ValueError("The AI reply was in an unexpected format. Try again.")
                state.data, state.file, state.done = result, (uploaded.name, raw), set()
            except Exception as e:
                st.error(f"Analysis failed: {e}")
            else:
                # rerun so the sidebar buttons appear, then open the dashboard
                state.goto = PAGES[0]
                st.rerun()
    if state.data:
        st.button("View current results →", on_click=go, args=(PAGES[0],))

elif page == PAGES[7]:
    st.title("About ResumeAI")
    card("How it works", "Your PDF is read with PyPDF2 and its text is sent to Google Gemini, "
                         "which returns the analysis. Scores are AI estimates, not the result "
                         "of any employer's real ATS.")

elif not state.data:
    st.title(page)
    st.info("No analysis yet. Upload a resume first.")
    st.button("📤 Upload resume", on_click=go, args=(UPLOAD,))

else:
    st.title(page)
    if page == PAGES[0]:
        a, b = st.columns([1, 2])
        with a:
            score_ring()
        with b:
            text("Profile summary", "profile_summary")
            skills()
        text("Experience summary", "experience_summary")
        a, b = st.columns(2)
        with a:
            items("Strengths", "strengths", "#22C55E")
        with b:
            items("Areas to improve", "weaknesses", "#F59E0B")
        a, b = st.columns(2)
        a.button("See suggestions →", on_click=go, args=(PAGES[4],), use_container_width=True)
        b.button("See career roles →", on_click=go, args=(PAGES[5],), use_container_width=True)
    elif page == PAGES[1]:
        st.metric("Skills identified", len(as_list("key_skills")))
        skills()
    elif page == PAGES[2]:
        text("Experience summary", "experience_summary")
        items("Strengths", "strengths", "#22C55E")
    elif page == PAGES[3]:
        score_ring()
        items("What is holding the score back", "weaknesses", "#EF4444")
        items("How to improve", "tips", "#22D3EE")
    elif page == PAGES[4]:
        tips = as_list("tips")
        finished = sum(i in state.done for i in range(len(tips)))
        if tips:
            st.progress(finished / len(tips), text=f"{finished} of {len(tips)} done")
        for i, tip in enumerate(tips):
            with st.container():
                card(f"Suggestion {i + 1}", esc(tip))
                checked = st.checkbox("Mark as done", value=i in state.done,
                                      key=f"tip{state.uploader_key}_{i}")
                if checked != (i in state.done):
                    state.done ^= {i}
                    st.rerun()
        items("Areas to improve", "weaknesses", "#F59E0B")
    elif page == PAGES[5]:
        for role in as_list("recommended_roles"):
            card(esc(role), "Suggested from the skills and experience in your resume.")
        skills()

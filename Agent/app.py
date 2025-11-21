# app.py — CODE HEALTH ANALYZER + CODE EXPLAINER + Crew-like Helper (Groq-backed)
from dotenv import load_dotenv
load_dotenv()

import os
import io
import traceback
import streamlit as st
from groq import Groq

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import mm
from xml.sax.saxutils import escape

# -------------------------
# GROQ CLIENT
# -------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY") or ""
if not GROQ_API_KEY:
    st.warning("⚠️ GROQ_API_KEY not set in .env — Groq calls will fail.")
client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

def groq_chat(prompt: str, model="llama-3.1-8b-instant", temperature=0.4, max_retries=2):
    """Robust wrapper for Groq chat completions."""
    if not client:
        return "Groq client not configured. Set GROQ_API_KEY in .env."
    for attempt in range(max_retries + 1):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature
            )
            # robust extraction
            choice = getattr(resp, "choices", None)
            if choice:
                first = choice[0]
                message = getattr(first, "message", None)
                if message:
                    content = getattr(message, "content", None)
                    if content:
                        return content
                    if isinstance(message, dict):
                        return message.get("content", str(resp))
                for attr in ("text", "content"):
                    if hasattr(first, attr):
                        return getattr(first, attr)
            return str(resp)
        except Exception as e:
            if attempt < max_retries:
                import time
                time.sleep(0.8 + attempt * 0.5)
                continue
            return f"Groq request failed: {e}\n{traceback.format_exc()}"

# -------------------------
# CODE HEALTH ANALYZER
# -------------------------
def analyze_code(code_snippet: str, language: str):
    system = (
        "You are a senior software engineer & static code analyzer. "
        "Analyze the given code for: bugs, smells, inefficiencies, bad practices, missing validations, security issues, complexity, and performance problems. "
        "Return sections titled:\n"
        "1) Overall Health Score (0–100)\n"
        "2) Issues Found\n"
        "3) Required Fixes\n"
        "4) Optimized Version of the Code\n"
        "Write clearly and professionally."
    )
    full_prompt = f"{system}\n\nLanguage: {language}\n\nCode:\n{code_snippet}"
    return groq_chat(full_prompt, temperature=0.3)

# -------------------------
# CODE EXPLAINER
# -------------------------
def explain_code(code_snippet: str, language: str):
    system = (
        "You are a friendly expert programmer. Explain the code in simple terms, "
        "using step-by-step commentary, examples, and small analogies. "
        "Also describe the purpose, flow, and edge cases."
    )
    full_prompt = f"{system}\n\nLanguage: {language}\n\nCode:\n{code_snippet}"
    return groq_chat(full_prompt, temperature=0.5)

# -------------------------
# CREW-LIKE CODE HELPER
# -------------------------
def crew_ai_code_helper(query: str, role_hint: str = None):
    system = (
        "You are a multi-step reasoning agent for code-related tasks. "
        "Break tasks down, think step-by-step, show reasoning stages, and return a final actionable answer."
    )
    if role_hint:
        system += f" Act as: {role_hint}."
    prompt = f"{system}\n\nUser request:\n{query}"
    return groq_chat(prompt, temperature=0.45)

# -------------------------
# PDF GENERATOR
# -------------------------
def generate_pdf(title, body):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=20*mm,
        rightMargin=20*mm,
        topMargin=20*mm,
        bottomMargin=20*mm
    )

    title_style = ParagraphStyle(
        "title",
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=colors.HexColor("#4a90e2"),
        spaceAfter=12,
    )
    body_style = ParagraphStyle(
        "body",
        fontName="Helvetica",
        fontSize=12,
        leading=16,
    )

    story = [
        Paragraph(escape(title), title_style),
        Spacer(1, 10),
        Paragraph(escape(body).replace("\n", "<br/>"), body_style),
    ]

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()

# -------------------------
# STREAMLIT UI
# -------------------------
st.set_page_config(page_title="Code Health Analyzer", page_icon="🧪", layout="centered")
st.title("🧪 Code Health Analyzer (Groq)")
st.markdown("Check your code quality • Explain code • Multi-step helper")

# Tabs
tab1, tab2, tab3 = st.tabs(["🩺 Code Health", "📘 Code Explainer", "🤖 Crew Helper"])

# 1: Code Health Analyzer
with tab1:
    st.header("🩺 Analyze Code Health")
    language = st.selectbox("Language", ["Python", "JavaScript", "Java", "C++", "C#", "Go"], key="lang1")
    code = st.text_area("Paste your code here", height=250, key="code_input")

    if st.button("🔍 Analyze Code", key="analyze_btn"):
        if not code.strip():
            st.error("Please paste your code.")
        else:
            result = analyze_code(code, language)
            st.session_state["analysis"] = result
            st.success("Analysis complete!")

    if st.session_state.get("analysis"):
        st.subheader("🩺 Analysis Result")
        edited = st.text_area("Edit result (optional)", st.session_state["analysis"], height=300)
        pdf_bytes = generate_pdf("Code Health Report", edited)
        st.download_button("📄 Download Report PDF", data=pdf_bytes, file_name="code_health_report.pdf", mime="application/pdf")

# 2: Code Explainer
with tab2:
    st.header("📘 Explain Code")
    language2 = st.selectbox("Language", ["Python", "JavaScript", "Java", "C++", "C#", "Go"], key="lang2")
    code2 = st.text_area("Paste code to explain", height=250, key="code_input2")

    if st.button("✨ Explain Code", key="explain_btn"):
        if not code2.strip():
            st.error("Please paste your code.")
        else:
            result = explain_code(code2, language2)
            st.session_state["explainer"] = result
            st.success("Explanation ready!")

    if st.session_state.get("explainer"):
        st.subheader("📘 Explanation")
        edited = st.text_area("Edit explanation (optional)", st.session_state["explainer"], height=300)
        pdf_bytes = generate_pdf("Code Explanation", edited)
        st.download_button("📄 Download Explanation PDF", data=pdf_bytes, file_name="code_explanation.pdf", mime="application/pdf")

# 3: Crew-like Helper
with tab3:
    st.header("🤖 Crew-like Code Helper")
    query = st.text_area("Ask anything (debugging steps, refactor plan, system design, etc.)", key="crew_query")
    role_hint = st.text_input("Optional role hint (e.g., 'debugger', 'refactor expert')", key="crew_role")

    if st.button("🚀 Run Helper", key="crew_btn"):
        if not query.strip():
            st.error("Please enter a question.")
        else:
            try:
                reply = crew_ai_code_helper(query, role_hint=role_hint.strip() or None)
                st.subheader("🧠 Helper Response")
                st.write(reply)
            except Exception as e:
                st.error("Helper failed:")
                st.code(str(e))

# Footer
st.markdown(
    "<p style='text-align:center; color:gray; margin-top:35px;'>"
    "Developed by <b>Akshada Ghorpade</b> 💻"
    "</p>",
    unsafe_allow_html=True
)

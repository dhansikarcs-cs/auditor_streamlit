import streamlit as st
from google import genai
import datetime, os, json
from docx import Document

# --- 1. CONFIG & PATHS ---
st.set_page_config(page_title="Architect Pro", page_icon="🕵️", layout="wide")

# Isolated files to prevent "News" pollution
AUDIT_JSON = "auditor_history.json"
AUDIT_DOCX = "Senior_Architect_Logs.docx"

# Quota Logic Limits
DAILY_LIMIT = 1500
MIN_LIMIT = 15

# --- 2. STORAGE ENGINE ---
def save_audit(data):
    history = []
    if os.path.exists(AUDIT_JSON):
        with open(AUDIT_JSON, "r") as f:
            try: history = json.load(f)
            except: history = []
    history.append(data)
    with open(AUDIT_JSON, "w") as f:
        json.dump(history, f, indent=4)

    # Permanent Word Log
    doc = Document() if not os.path.exists(AUDIT_DOCX) else Document(AUDIT_DOCX)
    doc.add_heading(f"Audit: {data['time']}", level=1)
    doc.add_heading("Code Sample:", level=2); doc.add_paragraph(data['code'])
    doc.add_heading("Architect's Report:", level=2); doc.add_paragraph(data['report'])
    doc.add_page_break()
    doc.save(AUDIT_DOCX)

# --- 3. QUOTA & SESSION STATE ---
if 'history' not in st.session_state:
    if os.path.exists(AUDIT_JSON):
        with open(AUDIT_JSON, "r") as f:
            try: st.session_state.history = json.load(f)
            except: st.session_state.history = []
    else: st.session_state.history = []

if 'daily_usage' not in st.session_state: st.session_state.daily_usage = 0
if 'min_usage' not in st.session_state: st.session_state.min_usage = 0
if 'reset_time' not in st.session_state: st.session_state.reset_time = datetime.datetime.now()

# Minutely Timer Logic
now = datetime.datetime.now()
time_diff = (now - st.session_state.reset_time).total_seconds()
if time_diff >= 60:
    st.session_state.min_usage = 0
    st.session_state.reset_time = now

# --- 4. SIDEBAR ---
with st.sidebar:
    st.title("🛡️ Dashboard")
    
    # MS Word Download
    if os.path.exists(AUDIT_DOCX):
        with open(AUDIT_DOCX, "rb") as f:
            st.download_button("📥 Download Word Log", f, file_name="Senior_Architect_Audits.docx")
    
    if st.button("🔄 FORCE UNLOCK UI"):
        st.session_state.clear()
        st.cache_data.clear()
        st.rerun()
    
    st.divider()
    
    # Live Quota Meters
    col1, col2 = st.columns(2)
    col1.metric("Daily Left", DAILY_LIMIT - st.session_state.daily_usage)
    col2.metric("Min Slots", MIN_LIMIT - st.session_state.min_usage)
    st.write(f"Refilling in: `{max(0, int(60 - time_diff))}s`")

    st.divider()
    selected_model = st.selectbox("Model:", ["gemini-3-flash-preview", "gemini-2.0-flash"])
    
    # Clean History Browser
    if st.session_state.history:
        st.subheader("📜 Code Audits")
        for idx, item in enumerate(reversed(st.session_state.history[-10:])):
            if st.button(f"📄 {item['time']}", key=f"h_{idx}"):
                st.session_state.active_report = item

# --- 5. MAIN UI ---
st.title("🕵️ Senior Architect Auditor")

if 'active_report' in st.session_state:
    if st.button("⬅️ New Scan"):
        del st.session_state.active_report
        st.rerun()
    report = st.session_state.active_report
    st.info(f"Report Generated: {report['time']}")
    st.code(report['code'], language='python') #
    st.markdown(f"### 📑 AI Analysis\n{report['report']}") #

else:
    user_code = st.text_area("Paste Python code for review:", height=300)
    if st.button("🚀 EXECUTE AUDIT"):
        if st.session_state.min_usage >= MIN_LIMIT:
            st.error("Rate limit! Wait for the minute-slot to reset.")
        elif not user_code.strip():
            st.warning("Bruh, paste some code first.")
        else:
            with st.spinner("Senior Architect is analyzing..."):
                try:
                    API_KEY = "# ADD YOUR OWN API KEY"
                    client = genai.Client(api_key=API_KEY)
                    
                    # Corrected instructions path
                    rules = "Act as a professional auditor."
                    if os.path.exists("instructions.txt"):
                        with open("instructions.txt", "r") as f: rules = f.read()

                    response = client.models.generate_content(
                        model=selected_model, 
                        contents=f"{rules}\n\nCODE:\n{user_code}"
                    )
                    
                    data = {
                        "time": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "code": user_code,
                        "report": response.text
                    }
                    
                    # Update usage stats
                    st.session_state.daily_usage += 1
                    st.session_state.min_usage += 1
                    
                    save_audit(data)
                    st.session_state.history.append(data)
                    st.session_state.active_report = data
                    st.rerun()
                except Exception as e:
                    st.error(f"Audit Failed: {e}")

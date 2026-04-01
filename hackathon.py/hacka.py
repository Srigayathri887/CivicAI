import streamlit as st
import csv
import os
import base64
from datetime import datetime
import folium
from streamlit_folium import st_folium
import urllib.parse
import requests

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
API_FILE = os.path.join(BASE_DIR, "api.txt")


def load_groq_api_keys():
    keys = []

    env_key = os.getenv("GROQ_API_KEY", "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").strip()
    if env_key:
        keys.append(env_key)

    if os.path.exists(API_FILE):
        with open(API_FILE, "r", encoding="utf-8") as f:
            for line in f:
                key = line.strip()
                if key:
                    keys.append(key)

    return list(dict.fromkeys(keys))

# ============================================================
# GROQ API CONFIGURATION
# Two keys — primary tried first, secondary as fallback
# ============================================================
GROQ_API_KEYS = load_groq_api_keys()

GROQ_API_URL  = "https://api.groq.com/openai/v1/chat/completions"
TEXT_MODEL    = "llama-3.3-70b-versatile"
VISION_MODEL  = "meta-llama/llama-4-scout-17b-16e-instruct"


# ---- core POST with dual-key fallback ----------------------
def _groq_post(payload: dict) -> str:
    """
    POST to Groq /v1/chat/completions.
    Tries available keys from env/api.txt in order.
    Returns assistant reply text, or an 'Error: ...' string.
    """
    if not GROQ_API_KEYS:
        return "Error: No Groq API key found. Set GROQ_API_KEY or add keys to api.txt."

    last_err = "Unknown error"
    for api_key in GROQ_API_KEYS:
        try:
            resp = requests.post(
                GROQ_API_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
                timeout=60,
            )
            data = resp.json()
            if resp.status_code == 200:
                return data["choices"][0]["message"]["content"].strip()
            last_err = data.get("error", {}).get("message", f"HTTP {resp.status_code}")
        except Exception as exc:
            last_err = str(exc)
    return f"Error: {last_err}"


# ---- plain text call ---------------------------------------
def call_groq_text(prompt: str) -> str:
    payload = {
        "model": TEXT_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "max_completion_tokens": 1024,
        "temperature": 0.7,
    }
    return _groq_post(payload)


# ---- vision call: uploaded file → base64 data-URI ----------
def call_groq_vision(prompt: str, uploaded_file) -> str:
    """
    Takes a Streamlit UploadedFile, converts its bytes to a
    base64 data-URI, then sends it to Groq's vision model.
    No external hosting required.
    """
    raw_bytes = uploaded_file.getvalue()
    mime_type = uploaded_file.type or "image/jpeg"
    b64_str   = base64.b64encode(raw_bytes).decode("utf-8")
    data_uri  = f"data:{mime_type};base64,{b64_str}"

    payload = {
        "model": VISION_MODEL,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text",      "text": prompt},
                    {"type": "image_url", "image_url": {"url": data_uri}},
                ],
            }
        ],
        "max_completion_tokens": 1024,
        "temperature": 0.7,
    }
    return _groq_post(payload)


# ---- complaint letter generation ---------------------------
def generate_letter_ai(name, age, address, phone, email,
                       area, street, issue_type, urgency,
                       description, lang: str, image_analysis: str = "") -> str:
    if lang == "English":
        prompt = (
            f"Write a formal complaint letter to the Municipal Commissioner,\n"
            f"Trichy Municipal Corporation about {issue_type} at {street}, {area}, Trichy.\n"
            f"Details:\n"
            f"- Name: {name}, Age: {age}\n"
            f"- Address: {address}\n"
            f"- Contact: {phone}{(' | Email: ' + email) if email else ''}\n"
            f"- Issue: {issue_type}\n"
            f"- Location: {street}, {area}, Trichy\n"
            f"- Urgency: {urgency}\n"
            f"- Description: {description if description else f'There is a {issue_type} that needs immediate attention.'}\n\n"
            f"{('Image Analysis: ' + image_analysis + chr(10) + chr(10)) if image_analysis else ''}"
            "Write a professional 3-paragraph formal letter with a proper salutation, "
            "subject line, body, and closing. Return only the letter text."
        )
    else:
        prompt = (
            f"திருச்சிராப்பள்ளி மாநகராட்சி ஆணையருக்கு {street}, {area}, திருச்சி இல் உள்ள "
            f"{issue_type} பற்றி தமிழில் முறையான புகார் கடிதம் எழுதவும்.\n"
            f"விவரங்கள்:\n"
            f"- பெயர்: {name}, வயது: {age}\n"
            f"- முகவரி: {address}\n"
            f"- தொடர்பு: {phone}{(' | மின்னஞ்சல்: ' + email) if email else ''}\n"
            f"- பிரச்சனை: {issue_type}\n"
            f"- இடம்: {street}, {area}, திருச்சி\n"
            f"- அவசரம்: {urgency}\n"
            f"- விவரம்: {description if description else f'{issue_type} உடனடி கவனம் தேவை.'}\n\n"
            "3 பத்திகளில் முறையான கடிதம் மட்டும் எழுதவும்."
        )
    return call_groq_text(prompt)


# ---- AI civic issue analysis -------------------------------
def get_ai_analysis(issue_type: str, description: str,
                    uploaded_file=None) -> str:
    """
    Returns a 3-5 sentence natural-language analysis.
    Uses vision model when a photo is provided (base64 data-URI),
    otherwise uses the text model.
    """
    prompt = (
        f"Analyze this civic issue.\n"
        f"Issue type: {issue_type}\n"
        f"Description: {description if description else 'No description provided.'}\n\n"
        "Write a clear, natural response in 3 to 5 sentences. "
        "Describe what is visible, what civic problem it represents, "
        "and the likely public impact. "
        "Do NOT output a severity label like Low/Medium/High/Critical."
    )
    if uploaded_file:
        prompt += "\nBase your analysis on the uploaded image as the primary evidence."
        return call_groq_vision(prompt, uploaded_file)
    return call_groq_text(prompt)


def suggest_severity_from_analysis(analysis: str, lang: str) -> str:
    text = (analysis or "").lower()
    if not text or text.startswith("error:"):
        return ""

    low_markers = ["low", "minor", "small", "limited", "slight", "not severe", "inconvenience"]
    medium_markers = ["medium", "moderate", "noticeable", "needs attention", "potential safety risks"]
    high_markers = ["high", "urgent", "major", "serious", "significant risk", "deep", "large", "high-traffic"]
    critical_markers = ["critical", "life-threatening", "immediate danger", "extreme risk", "collapsed"]
    tamil = {
        "Low": "à®•à¯à®±à¯ˆà®¨à¯à®¤",
        "Medium": "à®¨à®Ÿà¯à®¤à¯à®¤à®°",
        "High": "à®…à®¤à®¿à®•",
        "Critical": "à®®à®¿à®• à®…à®µà®šà®°à®®à¯",
    }
    if "pothole" in text:
        if any(marker in text for marker in critical_markers):
            return "Critical" if lang == "English" else tamil["Critical"]
        if any(marker in text for marker in high_markers):
            return "High" if lang == "English" else tamil["High"]
        if any(marker in text for marker in low_markers):
            return "Low" if lang == "English" else tamil["Low"]
        if any(marker in text for marker in medium_markers):
            return "Medium" if lang == "English" else tamil["Medium"]
        return "Low" if lang == "English" else tamil["Low"]

    if any(marker in text for marker in critical_markers):
        return "Critical" if lang == "English" else tamil["Critical"]
    if any(marker in text for marker in high_markers):
        return "High" if lang == "English" else tamil["High"]
    if any(marker in text for marker in low_markers):
        return "Low" if lang == "English" else tamil["Low"]
    if any(marker in text for marker in medium_markers):
        return "Medium" if lang == "English" else tamil["Medium"]
    return "Medium" if lang == "English" else tamil["Medium"]


# ============================================================
# THEME / CSS
# ============================================================
st.markdown("""
<style>
    .stApp { background-color:#ffffff !important; color:black !important; }
    .stButton>button {
        background-color:#FF6600; color:white; border-radius:10px;
        padding:10px 20px; font-size:16px; border:none; width:100%;
    }
    .stButton>button:hover { background-color:#cc5200; }
    h1,h2,h3 { color:#FF6600; }
    .stTextInput>div>div>input {
        border:2px solid #FF6600; border-radius:8px; padding:8px;
        color:black !important; background-color:white !important;
    }
    .stTextArea>div>div>textarea {
        border:2px solid #FF6600; border-radius:8px;
        color:black !important; background-color:white !important;
    }
    .stSelectbox>div>div {
        border:2px solid #FF6600; border-radius:8px;
        color:black !important; background-color:white !important;
    }
    label { color:black !important; font-weight:500 !important; }
    .header-box {
        background-color:#FF6600; padding:20px; border-radius:10px;
        text-align:center; margin-bottom:20px;
    }
    .header-box h1 { color:white !important; }
    .header-box p  { color:white; font-size:16px; }
    .stFileUploader>div {
        background-color:#fff3e6 !important;
        border:2px dashed #FF6600 !important;
        border-radius:10px !important; color:black !important;
    }
    .stFileUploader>div>div { color:black !important; }
    .stFileUploader button {
        background-color:#FF6600 !important;
        color:white !important; border-radius:8px !important;
    }
    [data-testid="metric-container"] {
        background-color:#fff3e6 !important;
        border:2px solid #FF6600 !important;
        border-radius:10px !important; padding:15px !important;
    }
    [data-testid="stMetricValue"] {
        color:#FF6600 !important; font-size:40px !important; font-weight:900 !important;
    }
    [data-testid="stMetricLabel"] {
        color:black !important; font-size:16px !important; font-weight:bold !important;
    }
    div[data-testid="stAlert"] * { color:black !important; font-weight:bold !important; }
</style>
""", unsafe_allow_html=True)


# ============================================================
# CSV SETUP
# ============================================================
CSV_FILE   = "reports.csv"
CSV_FIELDS = [
    "Timestamp","Name","Phone","Age","Address","Email",
    "Location","Issue Type","Urgency","Description","Status","Department",
]
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        csv.writer(f).writerow(CSV_FIELDS)


# ============================================================
# SESSION STATE DEFAULTS
# ============================================================
_DEFAULTS = {
    "page":             "language",
    "language":         "English",
    "user":             {},
    "otp_sent":         False,
    "report_submitted": False,
    "generated_letter": "",
    "selected_issue":   "",
    "ai_analysis":      "",
    "ai_suggested_urgency": "",
    "_last_location":   "",
    "_last_issue":      "",
}
for _k, _v in _DEFAULTS.items():
    if _k not in st.session_state:
        st.session_state[_k] = _v


# ============================================================
# TRANSLATIONS
# ============================================================
T = {
    "English": {
        "title":           "🏙️ CivicAI - Smart Civic Issue Reporter",
        "subtitle":        "Report civic issues easily and track their resolution",
        "login_title":     "👤 Login Details",
        "name":            "Full Name *",
        "phone":           "Phone Number *",
        "age":             "Age *",
        "address":         "Your Address *",
        "email":           "Email Address (optional)",
        "send_otp":        "Send OTP",
        "enter_otp":       "Enter OTP",
        "verify":          "Verify & Continue",
        "otp_hint":        "💡 Enter 1234 for demo",
        "wrong_otp":       "❌ Wrong OTP! Try 1234",
        "fill_fields":     "⚠️ Please fill all required fields!",
        "complaint_title": "📝 Report an Issue",
        "select_issue":    "Select Issue Type",
        "select_city":     "Select Your Area in Trichy *",
        "enter_area":      "Enter Specific Street / Landmark *",
        "urgency":         "Urgency Level",
        "ai_section":      "🤖 AI Image Analysis (Optional)",
        "photo_label":     "Upload a photo — app converts it for AI analysis",
        "analyse_btn":     "🔍 Analyse with Groq AI",
        "change_urgency":  "Choose severity manually",
        "description":     "Describe the Issue (or use Voice below)",
        "voice_label":     "🎤 Voice Input",
        "submit":          "Submit Report",
        "success":         "✅ Report submitted successfully!",
        "letter_title":    "📬 AI Generated Complaint Letter",
        "send_gmail":      "📧 Send via Gmail",
        "send_whatsapp":   "💬 Send via WhatsApp",
        "map_title":       "🗺️ Reported Issues Map",
        "past_title":      "📋 My Reports & Status",
        "stats_title":     "📊 Statistics",
        "total":           "Total",
        "resolved":        "Resolved",
        "progress":        "In Progress",
        "submitted":       "Submitted",
        "no_reports":      "No reports yet!",
        "logout":          "🚪 Logout",
        "welcome":         "Welcome",
        "urgencies":       ["Low", "Medium", "High", "Critical"],
        "issues_en": {
            "🕳️ Pothole":            "Pothole",
            "🗑️ Garbage":            "Garbage",
            "💡 Broken Streetlight":  "Broken Streetlight",
            "💧 Waterlogging":       "Waterlogging",
            "🚧 Damaged Road":       "Damaged Road",
            "📋 Other":              "Other",
        },
        "departments": [
            "Roads Department","Sanitation Department",
            "Electricity Department","Drainage Department","General Department",
        ],
    },
    "Tamil": {
        "title":           "🏙️ CivicAI - குடிமை பிரச்சனை அறிக்கையாளர்",
        "subtitle":        "குடிமை பிரச்சனைகளை எளிதாக புகாரளிக்கவும்",
        "login_title":     "👤 உள்நுழைவு விவரங்கள்",
        "name":            "முழு பெயர் *",
        "phone":           "தொலைபேசி எண் *",
        "age":             "வயது *",
        "address":         "உங்கள் முகவரி *",
        "email":           "மின்னஞ்சல் முகவரி (விருப்பமானது)",
        "send_otp":        "OTP அனுப்பவும்",
        "enter_otp":       "OTP உள்ளிடவும்",
        "verify":          "சரிபார்த்து தொடரவும்",
        "otp_hint":        "💡 டெமோவிற்கு 1234 உள்ளிடவும்",
        "wrong_otp":       "❌ தவறான OTP! 1234 முயற்சிக்கவும்",
        "fill_fields":     "⚠️ அனைத்து கட்டாய புலங்களையும் நிரப்பவும்!",
        "complaint_title": "📝 பிரச்சனையை புகாரளிக்கவும்",
        "select_issue":    "பிரச்சனை வகையை தேர்வு செய்யுங்கள்",
        "select_city":     "திருச்சியில் உங்கள் பகுதியை தேர்வு செய்யுங்கள் *",
        "enter_area":      "குறிப்பிட்ட தெரு / அடையாளம் *",
        "urgency":         "அவசர நிலை",
        "ai_section":      "🤖 AI படம் பகுப்பாய்வு (விருப்பமானது)",
        "photo_label":     "புகைப்படம் பதிவேற்றவும் — AI பகுப்பாய்வுக்கு தயார் செய்யும்",
        "analyse_btn":     "🔍 Groq AI மூலம் பகுப்பாய்வு",
        "change_urgency":  "தீவிரத்தை நீங்கள் தேர்வு செய்யவும்",
        "description":     "பிரச்சனையை விவரிக்கவும்",
        "voice_label":     "🎤 குரல் உள்ளீடு",
        "submit":          "புகார் சமர்ப்பிக்கவும்",
        "success":         "✅ புகார் வெற்றிகரமாக சமர்ப்பிக்கப்பட்டது!",
        "letter_title":    "📬 AI உருவாக்கிய புகார் கடிதம்",
        "send_gmail":      "📧 Gmail மூலம் அனுப்பவும்",
        "send_whatsapp":   "💬 WhatsApp மூலம் அனுப்பவும்",
        "map_title":       "🗺️ புகாரளிக்கப்பட்ட பிரச்சனைகள் வரைபடம்",
        "past_title":      "📋 என் புகார்கள் & நிலை",
        "stats_title":     "📊 புள்ளிவிவரங்கள்",
        "total":           "மொத்தம்",
        "resolved":        "தீர்க்கப்பட்டவை",
        "progress":        "நடவடிக்கையில்",
        "submitted":       "சமர்ப்பிக்கப்பட்டவை",
        "no_reports":      "இன்னும் புகார்கள் இல்லை!",
        "logout":          "🚪 வெளியேறு",
        "welcome":         "வரவேற்கிறோம்",
        "urgencies":       ["குறைந்த", "நடுத்தர", "அதிக", "மிக அவசரம்"],
        "issues_en": {
            "🕳️ பள்ளம்":              "பள்ளம்",
            "🗑️ குப்பை":              "குப்பை",
            "💡 தெரு விளக்கு பழுது":   "தெரு விளக்கு பழுது",
            "💧 நீர் தேக்கம்":         "நீர் தேக்கம்",
            "🚧 சேதமடைந்த சாலை":      "சேதமடைந்த சாலை",
            "📋 மற்றவை":               "மற்றவை",
        },
        "departments": [
            "சாலைத் துறை","சுகாதாரத் துறை",
            "மின்சாரத் துறை","வடிகால் துறை","பொது துறை",
        ],
    },
}

def t(key):
    return T[st.session_state.language][key]


# ============================================================
# STATIC DATA
# ============================================================
city_coords = {
    "Srirangam / ஸ்ரீரங்கம்":      [10.8622, 78.6934],
    "Thillai Nagar / தில்லை நகர்":  [10.8231, 78.6950],
    "Woraiyur / வோராியூர்":          [10.8402, 78.7056],
    "Ariyamangalam / ஆரியமங்கலம்":  [10.7732, 78.7431],
    "Mannarpuram / மண்ணார்புரம்":    [10.7987, 78.7102],
    "Cantonment / கன்டோன்மென்ட்":   [10.8183, 78.6857],
    "KK Nagar / கே.கே நகர்":        [10.8102, 78.7023],
    "Ponmalai / பொன்மலை":           [10.8072, 78.7289],
    "Karumandapam / கரும்மண்டபம்":  [10.8299, 78.6762],
    "Tennur / டென்னூர்":             [10.8364, 78.7013],
    "Kattur / கட்டூர்":              [10.8501, 78.6823],
    "Puthur / புதூர்":               [10.7865, 78.6923],
    "Vayalur Road / வயலூர் சாலை":   [10.7723, 78.7056],
    "Samayapuram / சமயபுரம்":        [10.9372, 78.6845],
    "Golden Rock / கோல்டன் ராக்":   [10.8065, 78.7301],
}
city_list = list(city_coords.keys())

dept_map = {
    "Pothole":            "Roads Department",
    "Damaged Road":       "Roads Department",
    "Garbage":            "Sanitation Department",
    "Broken Streetlight": "Electricity Department",
    "Waterlogging":       "Drainage Department",
    "Other":              "General Department",
    "பள்ளம்":             "சாலைத் துறை",
    "சேதமடைந்த சாலை":    "சாலைத் துறை",
    "குப்பை":             "சுகாதாரத் துறை",
    "தெரு விளக்கு பழுது": "மின்சாரத் துறை",
    "நீர் தேக்கம்":       "வடிகால் துறை",
    "மற்றவை":             "பொது துறை",
}

DEPARTMENTS_EN = [
    "Roads Department","Sanitation Department",
    "Electricity Department","Drainage Department","General Department",
]


# ============================================================
# ADMIN PAGE
# ============================================================
if "admin" in st.query_params:
    st.markdown("""
    <div class='header-box'>
        <h1>🔐 Admin Panel</h1>
        <p>Trichy Municipal Corporation — Authority Dashboard</p>
    </div>""", unsafe_allow_html=True)

    if "admin_logged_in" not in st.session_state:
        st.session_state.admin_logged_in = False

    if not st.session_state.admin_logged_in:
        pwd = st.text_input("Enter Admin Password", type="password")
        if st.button("Login as Admin"):
            if pwd == "admin123":
                st.session_state.admin_logged_in = True
                st.rerun()
            else:
                st.error("❌ Wrong password!")
    else:
        reports = []
        if os.path.exists(CSV_FILE):
            with open(CSV_FILE, "r", encoding="utf-8") as f:
                reports = list(csv.DictReader(f))

        total     = len(reports)
        resolved  = sum(1 for r in reports if r.get("Status") == "Resolved")
        progress  = sum(1 for r in reports if r.get("Status") == "In Progress")
        submitted = sum(1 for r in reports if r.get("Status") == "Submitted")

        st.markdown("## 📊 Statistics")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total", total)
        c2.metric("Submitted", submitted)
        c3.metric("In Progress", progress)
        c4.metric("Resolved", resolved)
        st.markdown("---")
        st.markdown("## 📋 All Reported Issues")

        if not reports:
            st.info("No reports yet!")
        else:
            for i, report in enumerate(reports):
                status = report.get("Status", "Submitted")
                dept   = report.get("Department", "Not Assigned")
                dot    = "🟢" if status=="Resolved" else "🟡" if status=="In Progress" else "🔴"
                with st.expander(
                    f"{dot} {report.get('Issue Type','')} — "
                    f"{report.get('Location','')} — {report.get('Timestamp','')}"
                ):
                    c1, c2 = st.columns(2)
                    with c1:
                        st.write(f"**Name:** {report.get('Name','')}")
                        st.write(f"**Phone:** {report.get('Phone','')}")
                        st.write(f"**Age:** {report.get('Age','')}")
                        st.write(f"**Urgency:** {report.get('Urgency','')}")
                    with c2:
                        st.write(f"**Location:** {report.get('Location','')}")
                        st.write(f"**Issue:** {report.get('Issue Type','')}")
                        st.write(f"**Status:** {status}")
                        st.write(f"**Department:** {dept}")
                    st.write(f"**Description:** {report.get('Description','')}")

                    c3, c4 = st.columns(2)
                    with c3:
                        cur_s = report.get("Status","Submitted")
                        if cur_s not in ["Submitted","In Progress","Resolved"]:
                            cur_s = "Submitted"
                        new_status = st.selectbox(
                            "Update Status",
                            ["Submitted","In Progress","Resolved"],
                            index=["Submitted","In Progress","Resolved"].index(cur_s),
                            key=f"status_{i}",
                        )
                    with c4:
                        cur_d = report.get("Department","General Department")
                        if cur_d not in DEPARTMENTS_EN:
                            cur_d = "General Department"
                        new_dept = st.selectbox(
                            "Assign Department",
                            DEPARTMENTS_EN,
                            index=DEPARTMENTS_EN.index(cur_d),
                            key=f"dept_{i}",
                        )
                    if st.button("✅ Update", key=f"update_{i}"):
                        reports[i]["Status"]     = new_status
                        reports[i]["Department"] = new_dept
                        with open(CSV_FILE,"w",newline="",encoding="utf-8") as f:
                            w = csv.DictWriter(f, fieldnames=CSV_FIELDS)
                            w.writeheader()
                            w.writerows(reports)
                        st.success(f"✅ Updated! Status: {new_status} | Dept: {new_dept}")
                        st.rerun()

        if st.button("🚪 Admin Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()


# ============================================================
# PAGE 1 — LANGUAGE SELECTION
# ============================================================
elif st.session_state.page == "language":
    st.markdown("""
    <div class='header-box'>
        <h1>🏙️ CivicAI</h1>
        <p>Smart Civic Issue Reporter | குடிமை பிரச்சனை அறிக்கையாளர்</p>
    </div>""", unsafe_allow_html=True)

    st.markdown("### Choose your language | உங்கள் மொழியை தேர்வு செய்யுங்கள்")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("🇬🇧 English"):
            st.session_state.language = "English"
            st.session_state.page = "login"
            st.rerun()
    with c2:
        if st.button("🇮🇳 தமிழ்"):
            st.session_state.language = "Tamil"
            st.session_state.page = "login"
            st.rerun()


# ============================================================
# PAGE 2 — LOGIN
# ============================================================
elif st.session_state.page == "login":
    st.markdown(f"""
    <div class='header-box'>
        <h1>{t('title')}</h1><p>{t('subtitle')}</p>
    </div>""", unsafe_allow_html=True)

    st.markdown(f"## {t('login_title')}")
    name    = st.text_input(t("name"))
    phone   = st.text_input(t("phone"), max_chars=10)
    age     = st.text_input(t("age"))
    address = st.text_area(t("address"))
    email   = st.text_input(t("email"))

    if st.button(t("send_otp")):
        if not name.strip() or not phone.strip() or not age.strip() or not address.strip():
            st.warning(t("fill_fields"))
        else:
            st.session_state.user = {
                "name":    name.strip(),
                "phone":   phone.strip(),
                "age":     age.strip(),
                "address": address.strip(),
                "email":   email.strip(),
            }
            st.session_state.otp_sent = True
            dest = email.strip() if email.strip() else phone.strip()
            st.success(f"✅ OTP sent to {dest}!")

    if st.session_state.otp_sent:
        otp = st.text_input(t("enter_otp"), max_chars=4)
        st.info(t("otp_hint"))
        if st.button(t("verify")):
            if otp == "1234":
                st.session_state.page = "complaint"
                st.rerun()
            else:
                st.error(t("wrong_otp"))


# ============================================================
# PAGE 3 — COMPLAINT FORM
# ============================================================
elif st.session_state.page == "complaint":
    user = st.session_state.user

    st.markdown(f"""
    <div class='header-box'>
        <h1>{t('title')}</h1>
        <p>{t('welcome')}, {user.get('name','')}! 👋</p>
    </div>""", unsafe_allow_html=True)

    if st.button(t("logout")):
        for k in list(_DEFAULTS.keys()):
            st.session_state.pop(k, None)
        st.rerun()

    # ---- stats ----
    st.markdown(f"## {t('stats_title')}")
    all_reports = []
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, "r", encoding="utf-8") as f:
            all_reports = list(csv.DictReader(f))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(t("total"),     len(all_reports))
    c2.metric(t("submitted"), sum(1 for r in all_reports if r.get("Status")=="Submitted"))
    c3.metric(t("progress"),  sum(1 for r in all_reports if r.get("Status")=="In Progress"))
    c4.metric(t("resolved"),  sum(1 for r in all_reports if r.get("Status")=="Resolved"))
    st.markdown("---")

    # ---- issue type selector ----
    st.markdown(f"## {t('complaint_title')}")
    st.markdown(f"### {t('select_issue')}")
    issues_dict = t("issues_en")
    issue_keys  = list(issues_dict.keys())
    btn_cols    = st.columns(3)
    for idx, label in enumerate(issue_keys):
        with btn_cols[idx % 3]:
            if st.button(label, key=f"issue_{idx}"):
                st.session_state.selected_issue = issues_dict[label]
    if st.session_state.selected_issue:
        st.success(f"✅ Selected: {st.session_state.selected_issue}")
    issue_type = st.session_state.selected_issue or list(issues_dict.values())[0]

    # ---- location ----
    area   = st.selectbox(t("select_city"), city_list)
    street = st.text_input(t("enter_area"))

    # ---- voice input ----
    st.markdown(f"### {t('voice_label')}")
    if st.session_state.language == "Tamil":
        speak_lbl = "🎤 பேசுவதற்கு கிளிக்"
        copy_lbl  = "📋 நகலெடு"
        listen_lbl= "🎙️ கேட்கிறது..."
        done_lbl  = "✅ முடிந்தது!"
        copy_done = "📋 நகலெடுக்கப்பட்டது!"
        err_lbl   = "❌ Chrome பயன்படுத்தவும்! "
        lang_code = "ta-IN"
    else:
        speak_lbl = "🎤 Click to Speak"
        copy_lbl  = "📋 Copy text"
        listen_lbl= "🎙️ Listening..."
        done_lbl  = "✅ Done! Paste below."
        copy_done = "📋 Copied!"
        err_lbl   = "❌ Use Chrome for voice! "
        lang_code = "en-IN"

    st.components.v1.html(f"""
    <div style="text-align:center;margin:10px 0;">
      <button onclick="startVoice()" style="background-color:#FF6600;color:white;
        border:none;padding:12px 24px;border-radius:10px;font-size:16px;cursor:pointer;">
        {speak_lbl}
      </button>
      <p id="status" style="color:#FF6600;margin-top:8px;font-weight:bold;"></p>
      <p id="result" style="color:black;background:#fff3e6;padding:10px;border-radius:8px;
        margin-top:5px;border:1px solid #FF6600;min-height:40px;"></p>
      <button onclick="copyText()" style="background-color:#333;color:white;border:none;
        padding:8px 16px;border-radius:8px;font-size:14px;cursor:pointer;margin-top:5px;">
        {copy_lbl}
      </button>
    </div>
    <script>
    function startVoice() {{
      if (!('webkitSpeechRecognition' in window)&&!('SpeechRecognition' in window)) {{
        document.getElementById('status').innerText='{err_lbl}'; return;
      }}
      const r=new(window.SpeechRecognition||window.webkitSpeechRecognition)();
      r.lang='{lang_code}'; r.interimResults=false;
      document.getElementById('status').innerText='{listen_lbl}';
      r.start();
      r.onresult=e=>{{
        document.getElementById('result').innerText=e.results[0][0].transcript;
        document.getElementById('status').innerText='{done_lbl}';
      }};
      r.onerror=e=>{{document.getElementById('status').innerText='{err_lbl}'+e.error;}};
    }}
    function copyText() {{
      navigator.clipboard.writeText(document.getElementById('result').innerText)
        .then(()=>{{document.getElementById('status').innerText='{copy_done}';}});
    }}
    </script>
    """, height=200)

    description = st.text_area(t("description"), height=100)

    # ---- IMAGE UPLOAD + AI ANALYSIS ----
    st.markdown(f"### {t('ai_section')}")
    st.caption("ℹ️ Your image is converted to base64 and sent securely to Groq AI — no external hosting needed.")

    photo = st.file_uploader(
        t("photo_label"),
        type=["jpg","jpeg","png","webp"],
        key="photo_uploader",
    )
    if photo:
        st.image(photo, caption="Uploaded image preview", use_container_width=True)

    if st.button(t("analyse_btn")):
        if not photo and not description.strip():
            st.warning("⚠️ Please upload an image or add a description first.")
        else:
            with st.spinner("🤖 Groq AI is analysing your image..."):
                analysis = get_ai_analysis(issue_type, description, photo)
                st.session_state.ai_analysis = analysis
                st.session_state.ai_suggested_urgency = suggest_severity_from_analysis(
                    analysis, st.session_state.language
                )

    if st.session_state.ai_analysis:
        if st.session_state.ai_analysis.startswith("Error:"):
            st.error(st.session_state.ai_analysis)
        else:
            st.info(st.session_state.ai_analysis)
            if st.session_state.ai_suggested_urgency:
                st.success(f"🤖 Suggested severity: {st.session_state.ai_suggested_urgency}")

    urgency_options = t("urgencies")
    urgency = st.selectbox(
        t("change_urgency"),
        urgency_options,
        index=urgency_options.index(st.session_state.ai_suggested_urgency)
        if st.session_state.ai_suggested_urgency in urgency_options else 1
    )

    # ---- SUBMIT ----
    if st.button(t("submit")):
        if not street.strip() or not st.session_state.selected_issue:
            st.warning(t("fill_fields"))
        else:
            location  = f"{street.strip()}, {area}, Trichy"
            auto_dept = dept_map.get(issue_type, "General Department")

            with st.spinner("🤖 AI is writing your complaint letter..."):
                letter = generate_letter_ai(
                    user["name"], user["age"], user["address"],
                    user["phone"], user.get("email",""),
                    area, street.strip(), issue_type, urgency,
                    description, st.session_state.language,
                    st.session_state.ai_analysis,
                )
            st.session_state.generated_letter = letter
            st.session_state.report_submitted  = True
            st.session_state["_last_location"] = location
            st.session_state["_last_issue"]    = issue_type

            with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([
                    datetime.now().strftime("%d-%m-%Y %H:%M"),
                    user["name"], user["phone"], user["age"],
                    user["address"], user.get("email",""),
                    location, issue_type, urgency,
                    description, "Submitted", auto_dept,
                ])

            st.success(t("success"))
            if   urgency in ["Critical","மிக அவசரம்"]:
                st.error(f"🚨 {urgency} — Immediate action required!")
            elif urgency in ["High","அதிக"]:
                st.warning(f"⚠️ {urgency} — Action needed urgently!")
            elif urgency in ["Medium","நடுத்தர"]:
                st.info(f"🔔 {urgency} — Please attend at earliest!")
            else:
                st.success(f"✅ {urgency} — Can be scheduled!")

    # ---- COMPLAINT LETTER ----
    if st.session_state.report_submitted and st.session_state.generated_letter:
        letter   = st.session_state.generated_letter
        location = st.session_state.get("_last_location","")
        _issue   = st.session_state.get("_last_issue", issue_type)

        st.markdown(f"### {t('letter_title')}")
        st.info(f"🤖 Written by Groq AI ({TEXT_MODEL})")
        st.text_area("", letter, height=350)

        authority_email = "commissioner@trichycorporation.gov.in"
        authority_phone = "919445812345"
        subject = urllib.parse.quote(f"Civic Issue: {_issue} at {location}")
        body    = urllib.parse.quote(letter)

        gmail_url = (
            f"https://mail.google.com/mail/?view=cm&fs=1"
            f"&to={authority_email}&su={subject}&body={body}"
        )
        wa_url = f"https://wa.me/{authority_phone}?text={body}"

        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                f'<a href="{gmail_url}" target="_blank">'
                f'<button style="background-color:#FF6600;color:white;border:none;'
                f'padding:12px;border-radius:10px;width:100%;font-size:16px;cursor:pointer;">'
                f'📧 {t("send_gmail")}</button></a>',
                unsafe_allow_html=True,
            )
        with c2:
            st.markdown(
                f'<a href="{wa_url}" target="_blank">'
                f'<button style="background-color:#25D366;color:white;border:none;'
                f'padding:12px;border-radius:10px;width:100%;font-size:16px;cursor:pointer;">'
                f'💬 {t("send_whatsapp")}</button></a>',
                unsafe_allow_html=True,
            )

    # ---- MAP ----
    st.markdown("---")
    st.markdown(f"## {t('map_title')}")
    map_loc = city_coords.get(area, [10.8231, 78.6950])
    m = folium.Map(location=map_loc, zoom_start=15)
    folium.Marker(
        map_loc,
        popup=f"{street}, {area} — {issue_type}" if street else area,
        tooltip="📍 Reported Issue",
        icon=folium.Icon(color="red", icon="info-sign"),
    ).add_to(m)
    st_folium(m, width=700, height=400, returned_objects=[])

    # ---- PAST REPORTS ----
    st.markdown("---")
    st.markdown(f"## {t('past_title')}")
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE,"r",encoding="utf-8") as f:
            all_reports = list(csv.DictReader(f))

    user_reports = [r for r in all_reports if r.get("Phone","") == user.get("phone","")]
    if user_reports:
        for report in reversed(user_reports):
            status = report.get("Status","Submitted")
            dept   = report.get("Department","")
            dot    = "🟢" if status=="Resolved" else "🟡" if status=="In Progress" else "🔴"
            st.markdown(
                f"{dot} **{report.get('Issue Type','')}** at "
                f"{report.get('Location','')} — **{status}**"
                f"{(' | '+dept) if dept else ''} — {report.get('Timestamp','')}"
            )
    else:
        st.info(t("no_reports"))

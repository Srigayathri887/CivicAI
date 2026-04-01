import streamlit as st
import csv
import os
from datetime import datetime
import folium
from streamlit_folium import st_folium
import urllib.parse
import requests

# ---- GROQ SETUP ----
GROQ_API_KEY = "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"

def call_groq(prompt):
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    data = {
        "model": "llama-3.3-70b-versatile",
        "messages": [{"role": "user", "content": prompt}],
        "max_tokens": 1000
    }
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=data
        )
        result = response.json()
        if "choices" in result:
            return result["choices"][0]["message"]["content"]
        elif "error" in result:
            return f"API Error: {result['error']['message']}"
        else:
            return f"Unexpected: {result}"
    except Exception as e:
        return f"Error: {str(e)}"

def get_ai_urgency(issue_type, description, lang):
    if not description:
        return "Medium" if lang == "English" else "நடுத்தர"
    if lang == "English":
        prompt = f"""Based on this civic issue, suggest ONE urgency level only.
Issue: {issue_type}
Description: {description}
Reply with ONLY one word from: Low, Medium, High, Critical
Nothing else."""
    else:
        prompt = f"""இந்த குடிமை பிரச்சனையின் அவசர நிலையை மட்டும் சொல்லுங்கள்.
பிரச்சனை: {issue_type}
விவரம்: {description}
இந்த நான்கில் ஒன்று மட்டும் பதில் சொல்லுங்கள்: குறைந்த, நடுத்தர, அதிக, மிக அவசரம்
வேறு எதுவும் வேண்டாம்."""
    result = call_groq(prompt).strip()
    valid_en = ["Low", "Medium", "High", "Critical"]
    valid_ta = ["குறைந்த", "நடுத்தர", "அதிக", "மிக அவசரம்"]
    if lang == "English":
        return result if result in valid_en else "Medium"
    else:
        return result if result in valid_ta else "நடுத்தர"

def generate_letter_ai(name, age, address, phone,
                        email, area, street,
                        issue_type, urgency, description, lang):
    if lang == "English":
        prompt = f"""Write a formal complaint letter to the Municipal Commissioner,
Trichy Municipal Corporation about {issue_type} at {street}, {area}, Trichy.
Details:
- Name: {name}, Age: {age}
- Address: {address}
- Contact: {phone}{(' | Email: ' + email) if email else ''}
- Issue: {issue_type}
- Location: {street}, {area}, Trichy
- Urgency: {urgency}
- Description: {description if description else f'There is a {issue_type} that needs attention.'}
Write a professional 3 paragraph formal letter.
Include proper salutation, subject line, body and closing.
Just the letter, no extra commentary."""
    else:
        prompt = f"""திருச்சிராப்பள்ளி மாநகராட்சி ஆணையருக்கு {street}, {area}, திருச்சி இல் உள்ள {issue_type} பற்றி தமிழில் முறையான புகார் கடிதம் எழுதவும்.
விவரங்கள்:
- பெயர்: {name}, வயது: {age}
- முகவரி: {address}
- தொடர்பு: {phone}{(' | மின்னஞ்சல்: ' + email) if email else ''}
- பிரச்சனை: {issue_type}
- இடம்: {street}, {area}, திருச்சி
- அவசரம்: {urgency}
- விவரம்: {description if description else f'{issue_type} உடனடி கவனம் தேவை.'}
3 பத்திகளில் முறையான கடிதம் மட்டும் எழுதவும்."""
    return call_groq(prompt)

# ---- THEME ----
st.markdown("""
<style>
    .stApp {
        background-color: #ffffff !important;
        color: black !important;
    }
    .stButton>button {
        background-color: #FF6600;
        color: white;
        border-radius: 10px;
        padding: 10px 20px;
        font-size: 16px;
        border: none;
        width: 100%;
    }
    .stButton>button:hover { background-color: #cc5200; }
    h1, h2, h3 { color: #FF6600; }
    .stTextInput>div>div>input {
        border: 2px solid #FF6600;
        border-radius: 8px;
        padding: 8px;
        color: black !important;
        background-color: white !important;
    }
    .stTextArea>div>div>textarea {
        border: 2px solid #FF6600;
        border-radius: 8px;
        color: black !important;
        background-color: white !important;
    }
    .stSelectbox>div>div {
        border: 2px solid #FF6600;
        border-radius: 8px;
        color: black !important;
        background-color: white !important;
    }
    label {
        color: black !important;
        font-weight: 500 !important;
    }
    .header-box {
        background-color: #FF6600;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
        margin-bottom: 20px;
    }
    .header-box h1 { color: white !important; }
    .header-box p { color: white; font-size: 16px; }
    .issue-btn {
        background-color: #fff3e6;
        border: 2px solid #FF6600;
        border-radius: 12px;
        padding: 15px;
        text-align: center;
        cursor: pointer;
        font-size: 18px;
        margin: 5px;
    }
    .stFileUploader>div {
        background-color: #fff3e6 !important;
        border: 2px dashed #FF6600 !important;
        border-radius: 10px !important;
        color: black !important;
    }
    .stFileUploader>div>div { color: black !important; }
    input, textarea {
        caret-color: #FF6600 !important;
        color: black !important;
    }
    .stFileUploader button {
        background-color: #FF6600 !important;
        color: white !important;
        border-radius: 8px !important;
    }
    .stFileUploader small { color: #333333 !important; }
    [data-testid="metric-container"] {
        background-color: #fff3e6 !important;
        border: 2px solid #FF6600 !important;
        border-radius: 10px !important;
        padding: 15px !important;
    }
    [data-testid="metric-container"] * { color: black !important; }
    [data-testid="stMetricValue"] {
        color: #FF6600 !important;
        font-size: 40px !important;
        font-weight: 900 !important;
        opacity: 1 !important;
    }
    [data-testid="stMetricLabel"] {
        color: black !important;
        font-size: 16px !important;
        font-weight: bold !important;
        opacity: 1 !important;
    }
    div[data-testid="stAlert"] { color: black !important; }
    div[data-testid="stAlert"] * {
        color: black !important;
        font-weight: bold !important;
    }
</style>
""", unsafe_allow_html=True)

# ---- FILES ----
CSV_FILE = "reports.csv"
if not os.path.exists(CSV_FILE):
    with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["Timestamp", "Name", "Phone", "Age",
                         "Address", "Email", "Location",
                         "Issue Type", "Urgency", "Description",
                         "Status", "Department"])

# ---- SESSION STATE ----
for key, val in {
    "page": "language",
    "language": "English",
    "user": {},
    "otp_sent": False,
    "report_submitted": False,
    "generated_letter": "",
    "selected_issue": "",
    "ai_urgency": "",
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ---- TRANSLATIONS ----
T = {
    "English": {
        "title": "🏙️ CivicAI - Smart Civic Issue Reporter",
        "subtitle": "Report civic issues easily and track their resolution",
        "login_title": "👤 Login Details",
        "name": "Full Name *",
        "phone": "Phone Number *",
        "age": "Age *",
        "address": "Your Address *",
        "email": "Email Address (if available)",
        "send_otp": "Send OTP",
        "enter_otp": "Enter OTP",
        "verify": "Verify & Continue",
        "otp_hint": "💡 Enter 1234 for demo",
        "wrong_otp": "❌ Wrong OTP! Try 1234",
        "fill_fields": "⚠️ Please fill all required fields!",
        "complaint_title": "📝 Report an Issue",
        "select_issue": "Select Issue Type",
        "select_city": "Select Your Area in Trichy *",
        "enter_area": "Enter Specific Street / Landmark *",
        "urgency": "Urgency Level",
        "ai_urgency_label": "🤖 AI Suggested Urgency",
        "change_urgency": "Change if needed",
        "description": "Describe the Issue (or use Voice below)",
        "voice_label": "🎤 Voice Input",
        "photo": "Upload Photo (Optional)",
        "submit": "Submit Report",
        "success": "✅ Report submitted successfully!",
        "letter_title": "📬 AI Generated Complaint Letter",
        "send_gmail": "📧 Send via Gmail",
        "send_whatsapp": "💬 Send via WhatsApp",
        "map_title": "🗺️ Reported Issues Map",
        "past_title": "📋 My Reports & Status",
        "stats_title": "📊 Statistics",
        "total": "Total",
        "resolved": "Resolved",
        "progress": "In Progress",
        "submitted": "Submitted",
        "no_reports": "No reports yet!",
        "logout": "🚪 Logout",
        "welcome": "Welcome",
        "urgencies": ["Low", "Medium", "High", "Critical"],
        "admin_title": "🔐 Admin Panel",
        "admin_pass": "Enter Admin Password",
        "admin_login": "Login as Admin",
        "admin_wrong": "❌ Wrong password!",
        "update_status": "Update Status",
        "assign_dept": "Assign Department",
        "all_reports": "All Reported Issues",
        "dept_label": "Department",
        "issues_en": {
            "🕳️ Pothole": "Pothole",
            "🗑️ Garbage": "Garbage",
            "💡 Broken Streetlight": "Broken Streetlight",
            "💧 Waterlogging": "Waterlogging",
            "🚧 Damaged Road": "Damaged Road",
            "📋 Other": "Other",
        },
        "departments": [
            "Roads Department",
            "Sanitation Department",
            "Electricity Department",
            "Drainage Department",
            "General Department"
        ],
    },
    "Tamil": {
        "title": "🏙️ CivicAI - குடிமை பிரச்சனை அறிக்கையாளர்",
        "subtitle": "குடிமை பிரச்சனைகளை எளிதாக புகாரளிக்கவும்",
        "login_title": "👤 உள்நுழைவு விவரங்கள்",
        "name": "முழு பெயர் *",
        "phone": "தொலைபேசி எண் *",
        "age": "வயது *",
        "address": "உங்கள் முகவரி *",
        "email": "மின்னஞ்சல் முகவரி (இருந்தால்)",
        "send_otp": "OTP அனுப்பவும்",
        "enter_otp": "OTP உள்ளிடவும்",
        "verify": "சரிபார்த்து தொடரவும்",
        "otp_hint": "💡 டெமோவிற்கு 1234 உள்ளிடவும்",
        "wrong_otp": "❌ தவறான OTP! 1234 முயற்சிக்கவும்",
        "fill_fields": "⚠️ அனைத்து கட்டாய புலங்களையும் நிரப்பவும்!",
        "complaint_title": "📝 பிரச்சனையை புகாரளிக்கவும்",
        "select_issue": "பிரச்சனை வகையை தேர்வு செய்யுங்கள்",
        "select_city": "திருச்சியில் உங்கள் பகுதியை தேர்வு செய்யுங்கள் *",
        "enter_area": "குறிப்பிட்ட தெரு / அடையாளம் *",
        "urgency": "அவசர நிலை",
        "ai_urgency_label": "🤖 AI பரிந்துரைத்த அவசர நிலை",
        "change_urgency": "தேவைப்பட்டால் மாற்றவும்",
        "description": "பிரச்சனையை விவரிக்கவும்",
        "voice_label": "🎤 குரல் உள்ளீடு",
        "photo": "புகைப்படம் பதிவேற்றவும் (விருப்பமானது)",
        "submit": "புகார் சமர்ப்பிக்கவும்",
        "success": "✅ புகார் வெற்றிகரமாக சமர்ப்பிக்கப்பட்டது!",
        "letter_title": "📬 AI உருவாக்கிய புகார் கடிதம்",
        "send_gmail": "📧 Gmail மூலம் அனுப்பவும்",
        "send_whatsapp": "💬 WhatsApp மூலம் அனுப்பவும்",
        "map_title": "🗺️ புகாரளிக்கப்பட்ட பிரச்சனைகள் வரைபடம்",
        "past_title": "📋 என் புகார்கள் & நிலை",
        "stats_title": "📊 புள்ளிவிவரங்கள்",
        "total": "மொத்தம்",
        "resolved": "தீர்க்கப்பட்டவை",
        "progress": "நடவடிக்கையில்",
        "submitted": "சமர்ப்பிக்கப்பட்டவை",
        "no_reports": "இன்னும் புகார்கள் இல்லை!",
        "logout": "🚪 வெளியேறு",
        "welcome": "வரவேற்கிறோம்",
        "urgencies": ["குறைந்த", "நடுத்தர", "அதிக", "மிக அவசரம்"],
        "admin_title": "🔐 நிர்வாக பலகை",
        "admin_pass": "நிர்வாக கடவுச்சொல் உள்ளிடவும்",
        "admin_login": "நிர்வாகியாக உள்நுழையவும்",
        "admin_wrong": "❌ தவறான கடவுச்சொல்!",
        "update_status": "நிலையை புதுப்பிக்கவும்",
        "assign_dept": "துறையை நியமிக்கவும்",
        "all_reports": "அனைத்து புகார்களும்",
        "dept_label": "துறை",
        "issues_en": {
            "🕳️ பள்ளம்": "பள்ளம்",
            "🗑️ குப்பை": "குப்பை",
            "💡 தெரு விளக்கு பழுது": "தெரு விளக்கு பழுது",
            "💧 நீர் தேக்கம்": "நீர் தேக்கம்",
            "🚧 சேதமடைந்த சாலை": "சேதமடைந்த சாலை",
            "📋 மற்றவை": "மற்றவை",
        },
        "departments": [
            "சாலைத் துறை",
            "சுகாதாரத் துறை",
            "மின்சாரத் துறை",
            "வடிகால் துறை",
            "பொது துறை"
        ],
    }
}

def t(key):
    return T[st.session_state.language][key]

# ---- TRICHY AREAS ----
city_coords = {
    "Srirangam / ஸ்ரீரங்கம்":       [10.8622, 78.6934],
    "Thillai Nagar / தில்லை நகர்":   [10.8231, 78.6950],
    "Woraiyur / வோராியூர்":           [10.8402, 78.7056],
    "Ariyamangalam / ஆரியமங்கலம்":   [10.7732, 78.7431],
    "Mannarpuram / மண்ணார்புரம்":     [10.7987, 78.7102],
    "Cantonment / கன்டோன்மென்ட்":    [10.8183, 78.6857],
    "KK Nagar / கே.கே நகர்":         [10.8102, 78.7023],
    "Ponmalai / பொன்மலை":            [10.8072, 78.7289],
    "Karumandapam / கரும்மண்டபம்":   [10.8299, 78.6762],
    "Tennur / டென்னூர்":              [10.8364, 78.7013],
    "Kattur / கட்டூர்":               [10.8501, 78.6823],
    "Puthur / புதூர்":                [10.7865, 78.6923],
    "Vayalur Road / வயலூர் சாலை":    [10.7723, 78.7056],
    "Samayapuram / சமயபுரம்":         [10.9372, 78.6845],
    "Golden Rock / கோல்டன் ராக்":    [10.8065, 78.7301],
}
city_list = list(city_coords.keys())

# ---- DEPARTMENT MAPPING ----
dept_map = {
    "Pothole": "Roads Department",
    "Damaged Road": "Roads Department",
    "Garbage": "Sanitation Department",
    "Broken Streetlight": "Electricity Department",
    "Waterlogging": "Drainage Department",
    "Other": "General Department",
    "பள்ளம்": "சாலைத் துறை",
    "சேதமடைந்த சாலை": "சாலைத் துறை",
    "குப்பை": "சுகாதாரத் துறை",
    "தெரு விளக்கு பழுது": "மின்சாரத் துறை",
    "நீர் தேக்கம்": "வடிகால் துறை",
    "மற்றவை": "பொது துறை",
}

# ---- CHECK ADMIN ----
query_params = st.query_params
is_admin = "admin" in query_params

# ============================================================
# ADMIN PAGE
# ============================================================
if is_admin:
    st.markdown(f"""
    <div class='header-box'>
        <h1>🔐 Admin Panel</h1>
        <p>Trichy Municipal Corporation — Authority Dashboard</p>
    </div>
    """, unsafe_allow_html=True)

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
        c1.metric("Total",      total)
        c2.metric("Submitted",  submitted)
        c3.metric("In Progress",progress)
        c4.metric("Resolved",   resolved)

        st.markdown("---")
        st.markdown("## 📋 All Reported Issues")

        if not reports:
            st.info("No reports yet!")
        else:
            for i, report in enumerate(reports):
                status = report.get("Status", "Submitted")
                dept   = report.get("Department", "Not Assigned")
                dot    = "🟢" if status == "Resolved" else \
                         "🟡" if status == "In Progress" else "🔴"
                with st.expander(
                    f"{dot} {report.get('Issue Type','')} — "
                    f"{report.get('Location','')} — "
                    f"{report.get('Timestamp','')}"
                ):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**Name:** {report.get('Name','')}")
                        st.write(f"**Phone:** {report.get('Phone','')}")
                        st.write(f"**Age:** {report.get('Age','')}")
                        st.write(f"**Urgency:** {report.get('Urgency','')}")
                    with col2:
                        st.write(f"**Location:** {report.get('Location','')}")
                        st.write(f"**Issue:** {report.get('Issue Type','')}")
                        st.write(f"**Current Status:** {status}")
                        st.write(f"**Department:** {dept}")

                    st.write(f"**Description:** {report.get('Description','')}")

                    col3, col4 = st.columns(2)
                    with col3:
                        new_status = st.selectbox(
                            "Update Status",
                            ["Submitted", "In Progress", "Resolved"],
                            index=["Submitted","In Progress","Resolved"].index(
                                report.get("Status","Submitted")),
                            key=f"status_{i}"
                        )
                    with col4:
                        departments = [
                            "Roads Department",
                            "Sanitation Department",
                            "Electricity Department",
                            "Drainage Department",
                            "General Department"
                        ]
                        curr_dept = report.get("Department","General Department")
                        if curr_dept not in departments:
                            curr_dept = "General Department"
                        new_dept = st.selectbox(
                            "Assign Department",
                            departments,
                            index=departments.index(curr_dept),
                            key=f"dept_{i}"
                        )

                    if st.button(f"✅ Update", key=f"update_{i}"):
                        reports[i]["Status"]     = new_status
                        reports[i]["Department"] = new_dept
                        with open(CSV_FILE, "w", newline="", encoding="utf-8") as f:
                            writer = csv.DictWriter(f, fieldnames=[
                                "Timestamp","Name","Phone","Age",
                                "Address","Email","Location",
                                "Issue Type","Urgency","Description",
                                "Status","Department"
                            ])
                            writer.writeheader()
                            writer.writerows(reports)
                        st.success(f"✅ Updated! Status: {new_status} | Dept: {new_dept}")
                        st.rerun()

        if st.button("🚪 Admin Logout"):
            st.session_state.admin_logged_in = False
            st.rerun()

# ============================================================
# PAGE 1 — LANGUAGE
# ============================================================
elif st.session_state.page == "language":
    st.markdown("""
    <div class='header-box'>
        <h1>🏙️ CivicAI</h1>
        <p>Smart Civic Issue Reporter | குடிமை பிரச்சனை அறிக்கையாளர்</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### Choose your language | உங்கள் மொழியை தேர்வு செய்யுங்கள்")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🇬🇧 English"):
            st.session_state.language = "English"
            st.session_state.page = "login"
            st.rerun()
    with col2:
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
        <h1>{t('title')}</h1>
        <p>{t('subtitle')}</p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"## {t('login_title')}")

    name    = st.text_input(t("name"))
    phone   = st.text_input(t("phone"), max_chars=10)
    age     = st.text_input(t("age"))
    address = st.text_area(t("address"))
    email   = st.text_input(t("email"))

    if st.button(t("send_otp")):
        if not name or not phone or not age or not address:
            st.warning(t("fill_fields"))
        else:
            st.session_state.user = {
                "name": name, "phone": phone,
                "age": age, "address": address,
                "email": email
            }
            st.session_state.otp_sent = True
            if st.session_state.language == "Tamil":
                if email:
                    st.success(f"✅ OTP உங்கள் மின்னஞ்சலுக்கு அனுப்பப்பட்டது: {email}!")
                else:
                    st.success(f"✅ OTP உங்கள் தொலைபேசிக்கு அனுப்பப்பட்டது: {phone}!")
            else:
                if email:
                    st.success(f"✅ OTP sent to {email}!")
                else:
                    st.success(f"✅ OTP sent to {phone}!")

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
# PAGE 3 — COMPLAINT
# ============================================================
elif st.session_state.page == "complaint":
    user = st.session_state.user

    st.markdown(f"""
    <div class='header-box'>
        <h1>{t('title')}</h1>
        <p>{t('welcome')}, {user['name']}! 👋</p>
    </div>
    """, unsafe_allow_html=True)

    if st.button(t("logout")):
        for key in ["page","otp_sent","user",
                    "report_submitted","generated_letter",
                    "selected_issue","ai_urgency"]:
            if key in st.session_state:
                del st.session_state[key]
        st.rerun()

    # ---- STATISTICS ----
    st.markdown(f"## {t('stats_title')}")
    reports = []
    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, "r", encoding="utf-8") as f:
            reports = list(csv.DictReader(f))

    total     = len(reports)
    resolved  = sum(1 for r in reports if r.get("Status") == "Resolved")
    progress  = sum(1 for r in reports if r.get("Status") == "In Progress")
    submitted = sum(1 for r in reports if r.get("Status") == "Submitted")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric(t("total"),     total)
    c2.metric(t("submitted"), submitted)
    c3.metric(t("progress"),  progress)
    c4.metric(t("resolved"),  resolved)

    st.markdown("---")
    st.markdown(f"## {t('complaint_title')}")

    # ---- PICTURE BUTTONS FOR ISSUE TYPE ----
    st.markdown(f"### {t('select_issue')}")
    issues_dict = t("issues_en")
    issue_keys  = list(issues_dict.keys())

    col1, col2, col3 = st.columns(3)
    cols = [col1, col2, col3, col1, col2, col3]

    for idx, issue_label in enumerate(issue_keys):
        with cols[idx]:
            if st.button(issue_label, key=f"issue_{idx}"):
                st.session_state.selected_issue = issues_dict[issue_label]

    if st.session_state.selected_issue:
        st.success(f"✅ Selected: {st.session_state.selected_issue}")

    issue_type = st.session_state.selected_issue or list(issues_dict.values())[0]

    # ---- LOCATION ----
    area   = st.selectbox(t("select_city"), city_list)
    street = st.text_input(t("enter_area"))

    # ---- VOICE INPUT ----
    st.markdown(f"### {t('voice_label')}")
    
    if st.session_state.language == "Tamil":
        speak_btn = "🎤 பேசுவதற்கு கிளிக் செய்யுங்கள்"
        copy_btn  = "📋 நகலெடு → கீழே உள்ள விவரண பெட்டியில் ஒட்டவும்"
        listening = "🎙️ கேட்கிறது..."
        done_msg  = "✅ முடிந்தது! நகலெடுத்து கீழே ஒட்டவும்."
        copied    = "📋 நகலெடுக்கப்பட்டது! கீழே ஒட்டவும்."
        error_msg = "❌ Chrome browser பயன்படுத்தவும்!"
        lang_code = "ta-IN"
    else:
        speak_btn = "🎤 Click to Speak"
        copy_btn  = "📋 Copy → Paste in Description below"
        listening = "🎙️ Listening..."
        done_msg  = "✅ Done! Click Copy then paste below."
        copied    = "📋 Copied! Paste in description box below."
        error_msg = "❌ Use Chrome browser for voice!"
        lang_code = "en-IN"

    st.components.v1.html(f"""
    <div style="text-align:center; margin:10px 0;">
        <button onclick="startVoice()" style="
            background-color:#FF6600;color:white;border:none;
            padding:12px 24px;border-radius:10px;font-size:16px;
            cursor:pointer;">
            {speak_btn}
        </button>
        <p id="status" style="color:#FF6600;margin-top:8px;font-weight:bold;"></p>
        <p id="result" style="color:black;background:#fff3e6;
           padding:10px;border-radius:8px;margin-top:5px;
           border:1px solid #FF6600;min-height:40px;"></p>
        <button onclick="copyText()" style="
            background-color:#333;color:white;border:none;
            padding:8px 16px;border-radius:8px;font-size:14px;
            cursor:pointer;margin-top:5px;">
            {copy_btn}
        </button>
    </div>
    <script>
    function startVoice() {{
        if (!('webkitSpeechRecognition' in window) &&
            !('SpeechRecognition' in window)) {{
            document.getElementById('status').innerText = '{error_msg}';
            return;
        }}
        const recognition = new (window.SpeechRecognition ||
                                  window.webkitSpeechRecognition)();
        recognition.lang = '{lang_code}';
        recognition.interimResults = false;
        document.getElementById('status').innerText = '{listening}';
        recognition.start();
        recognition.onresult = function(event) {{
            const text = event.results[0][0].transcript;
            document.getElementById('result').innerText = text;
            document.getElementById('status').innerText = '{done_msg}';
        }};
        recognition.onerror = function(event) {{
            document.getElementById('status').innerText =
                '{error_msg}' + event.error;
        }};
    }}
    function copyText() {{
        const text = document.getElementById('result').innerText;
        navigator.clipboard.writeText(text).then(function() {{
            document.getElementById('status').innerText = '{copied}';
        }});
    }}
    </script>
    """, height=200)

    description = st.text_area(t("description"), height=100)

    # ---- AI URGENCY ----
    st.markdown(f"### {t('ai_urgency_label')}")
    if st.button("🤖 Get AI Urgency Suggestion"):
        with st.spinner("AI is analyzing..."):
            suggested = get_ai_urgency(
                issue_type, description,
                st.session_state.language
            )
            st.session_state.ai_urgency = suggested

    if st.session_state.ai_urgency:
        st.info(f"🤖 AI Suggests: **{st.session_state.ai_urgency}**")

    urgency = st.selectbox(
        t("change_urgency"),
        t("urgencies"),
        index=t("urgencies").index(st.session_state.ai_urgency)
        if st.session_state.ai_urgency in t("urgencies") else 1
    )

    photo = st.file_uploader(t("photo"), type=["jpg","jpeg","png"])

    if st.button(t("submit")):
        if not street or not st.session_state.selected_issue:
            st.warning(t("fill_fields"))
        else:
            location = f"{street}, {area}, Trichy"
            auto_dept = dept_map.get(issue_type, "General Department")

            with st.spinner("🤖 AI is writing your complaint letter..."):
                letter = generate_letter_ai(
                    user["name"], user["age"], user["address"],
                    user["phone"], user["email"],
                    area, street, issue_type, urgency,
                    description, st.session_state.language
                )
            st.session_state.generated_letter = letter

            with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
                csv.writer(f).writerow([
                    datetime.now().strftime("%d-%m-%Y %H:%M"),
                    user["name"], user["phone"], user["age"],
                    user["address"], user["email"],
                    location, issue_type, urgency,
                    description, "Submitted", auto_dept
                ])

            st.session_state.report_submitted = True
            st.success(t("success"))

            if urgency in ["Critical", "மிக அவசரம்"]:
                st.error(f"🚨 {urgency} — Immediate action required!")
            elif urgency in ["High", "அதிக"]:
                st.warning(f"⚠️ {urgency} — Action needed urgently!")
            elif urgency in ["Medium", "நடுத்தர"]:
                st.info(f"🔔 {urgency} — Please attend at earliest!")
            else:
                st.success(f"✅ {urgency} — Can be scheduled!")

    # ---- SHOW LETTER ----
    if st.session_state.report_submitted and st.session_state.generated_letter:
        letter   = st.session_state.generated_letter
        location = f"{street if 'street' in dir() else ''}, {area}, Trichy"

        st.markdown(f"### {t('letter_title')}")
        st.info("🤖 This letter was written by Groq AI (Llama 3)")
        st.text_area("", letter, height=350)

        authority_email = "commissioner@trichycorporation.gov.in"
        authority_phone = "919445812345"

        col1, col2 = st.columns(2)
        if user["email"]:
            gmail_url = (
                "https://mail.google.com/mail/?view=cm&fs=1"
                f"&to={authority_email}"
                f"&su={urllib.parse.quote('Civic Issue: ' + issue_type + ' at ' + location)}"
                f"&body={urllib.parse.quote(letter)}"
            )
            with col1:
                st.markdown(f"""
                <a href="{gmail_url}" target="_blank">
                    <button style="background-color:#FF6600;color:white;
                    border:none;padding:12px;border-radius:10px;
                    width:100%;font-size:16px;cursor:pointer;">
                    📧 {t('send_gmail')}
                    </button>
                </a>""", unsafe_allow_html=True)
        else:
            wa_url = (
                f"https://wa.me/{authority_phone}"
                f"?text={urllib.parse.quote(letter)}"
            )
            with col2:
                st.markdown(f"""
                <a href="{wa_url}" target="_blank">
                    <button style="background-color:#25D366;color:white;
                    border:none;padding:12px;border-radius:10px;
                    width:100%;font-size:16px;cursor:pointer;">
                    💬 {t('send_whatsapp')}
                    </button>
                </a>""", unsafe_allow_html=True)

    # ---- MAP ----
    st.markdown("---")
    st.markdown(f"## {t('map_title')}")
    map_location = city_coords.get(area, [10.8231, 78.6950])
    m = folium.Map(location=map_location, zoom_start=15)
    folium.Marker(
        map_location,
        popup=f"{street}, {area} — {issue_type}" if street else area,
        tooltip="📍 Reported Issue",
        icon=folium.Icon(color="red", icon="info-sign")
    ).add_to(m)
    st_folium(m, width=700, height=400, returned_objects=[])

    # ---- PAST REPORTS ----
    st.markdown("---")
    st.markdown(f"## {t('past_title')}")

    if os.path.exists(CSV_FILE):
        with open(CSV_FILE, "r", encoding="utf-8") as f:
            reports = list(csv.DictReader(f))

    user_reports = [r for r in reports
                    if r.get("Phone","") == user["phone"]]

    if user_reports:
        for report in reversed(user_reports):
            status = report.get("Status", "Submitted")
            dept   = report.get("Department", "")
            dot    = "🟢" if status == "Resolved" else \
                     "🟡" if status == "In Progress" else "🔴"
            st.markdown(
                f"{dot} **{report.get('Issue Type','')}** at "
                f"{report.get('Location','')} — "
                f"**{status}**"
                f"{(' | ' + dept) if dept else ''} — "
                f"{report.get('Timestamp','')}"
            )
    else:
        st.info(t("no_reports"))
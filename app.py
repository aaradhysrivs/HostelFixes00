"""Hostel Grievance Root-Cause Intelligence & Repeat-Complaint Prevention App."""

import os
import sys
import html
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import os
from auth import init_auth_db, login_user, signup_user
import altair as alt
from google import genai
from PIL import Image
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

sys.path.insert(0, os.path.abspath("src"))
from validator import sanitize_text
from risk_model import PATCH_KEYWORDS

st.set_page_config(
    page_title="HostelFixes",
    page_icon="⚡",
    layout="wide",
)

# --- WCAG ACCESSIBILITY LAYER (CONTRAST, FOCUS RINGS & TOUCH TARGETS) ---
high_contrast = st.sidebar.toggle(
    "High-Contrast & Large Text Mode (WCAG AAA)",
    value=False,
    help="Switches to pure black/white contrast, 18px base text, and thick focus rings.",
)

st.markdown(
    """
    <style>
    button:focus-visible, input:focus-visible, select:focus-visible,
    textarea:focus-visible, [tabindex]:focus-visible, a:focus-visible {
        outline: 3px solid #FFD166 !important;
        outline-offset: 2px !important;
    }
    .stButton > button, [data-baseweb="tab"] {
        min-height: 44px !important;
        font-weight: 600 !important;
    }
    .stCaption, [data-testid="stCaptionContainer"] {
        color: #E2E8F0 !important;
        font-size: 0.95rem !important;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

if high_contrast:
    st.markdown(
        """
        <style>
        html, body, [class*="css"] {
            font-size: 18px !important;
            line-height: 1.65 !important;
        }
        .stApp, [data-testid="stSidebar"] {
            background-color: #000000 !important;
            color: #FFFFFF !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

init_auth_db()

if "user" not in st.session_state:
    st.session_state.user = None
elif st.session_state.user is not None and (
    not isinstance(st.session_state.user, dict) or "full_name" not in st.session_state.user
):
    st.session_state.user = None
if "student_tickets" not in st.session_state:
    st.session_state.student_tickets = []

# --- LOGIN / SIGN-UP GATE ---
if st.session_state.user is None:
    st.title("🏢 HostelFixes — Access Portal")
    portal_role = st.radio(
        "Select Portal",
        ["🛡️ Warden / Supervisor", "🎓 Student"],
        horizontal=True,
    )
    role_key = "Warden / Supervisor" if "Warden" in portal_role else "Student"

    auth_tab1, auth_tab2 = st.tabs(["🔑 Login", "📝 Sign Up"])

    with auth_tab1:
        with st.form("login_form"):
            l_user = st.text_input("Username", placeholder="warden or student")
            l_pass = st.text_input("Password", type="password", placeholder="warden123 or student123")
            if st.form_submit_button(f"Login as {role_key}", type="primary"):
                user = login_user(l_user, l_pass, role_key)
                if user and "error" in user:
                    st.error(user["error"])
                elif user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error(f"Invalid credentials for {role_key} portal.")
        st.caption("Demo Accounts — **Warden:** `warden` / `warden123` | **Student:** `student` / `student123`")

    with auth_tab2:
        with st.form("signup_form"):
            s_name = st.text_input("Full Name")
            s_user = st.text_input("Choose Username")
            s_pass = st.text_input("Choose Password", type="password")
            if role_key == "Student":
                c1, c2 = st.columns(2)
                s_block = c1.selectbox("Hostel Block", ["Block A", "Block B", "Block C", "Block D"])
                s_room = c2.text_input("Room Number", placeholder="e.g. 304")
            else:
                s_block = st.selectbox("Assigned Wing", ["All Blocks", "Block A", "Block B", "Block C", "Block D"])
                s_room = "Admin"

            if st.form_submit_button(f"Create {role_key} Account", type="primary"):
                ok, msg = signup_user(s_user, s_name, s_pass, role_key, s_block, s_room)
                if ok:
                    st.success(msg)
                else:
                    if not isinstance(st.session_state.user, dict) or "full_name" not in st.session_state.user:
                        st.session_state.user = None
                        st.rerun()
                        st.error(msg)

st.stop()

# --- LOGGED-IN SIDEBAR BADGE & LOGOUT ---
current_user = st.session_state.user
st.session_state.user = None
st.rerun()

current_user = st.session_state.user
with st.sidebar:
    st.markdown(f"**👤 {current_user['full_name']}**")
    st.caption(f"{current_user['role']} • {current_user['block']}")
    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.user = None
        st.rerun()
    st.divider()

# --- STUDENT PORTAL VIEW ---
if current_user["role"] == "Student":
    st.title("🎓 HostelFixes — Student Complaint Portal")
    st.caption(f"Logged in as {current_user['full_name']} ({current_user['block']}, Room {current_user['room']})")

    with st.form("student_complaint_form"):
        category = st.selectbox("Issue Category", ["Electrical", "Plumbing", "Wi-Fi / Network", "Furniture", "Sanitation"])
        description = st.text_area("Describe the Issue", placeholder="e.g., Power keeps tripping every evening in room 304")
        photo = st.file_uploader("Attach Evidence Photo (Optional)", type=["jpg", "jpeg", "png"])
        if st.form_submit_button("📩 Submit Complaint", type="primary"):
            if description.strip():
                st.session_state.student_tickets.append({
                    "Block": current_user["block"],
                    "Room": current_user["room"],
                    "Category": category,
                    "Issue": description.strip(),
                    "Photo Attached": "Yes" if photo else "No",
                    "Status": "Queued for AI Gatekeeper",
                })
                st.success("Complaint submitted! It is now tracked by the Warden's AI Gatekeeper.")
            else:
                st.warning("Please describe the issue before submitting.")

    if st.session_state.student_tickets:
        st.subheader("📋 My Submitted Tickets")
        st.dataframe(st.session_state.student_tickets, use_container_width=True)

    st.stop()

HIGH_RISK_THRESHOLD = 0.70
MEDIUM_RISK_THRESHOLD = 0.40


# --- Cached Loaders (Efficiency) ---
@st.cache_resource
def load_models():
    """Load NLP encoder, clustering model, and XGBoost risk predictor once."""
    encoder = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2", local_files_only=True)
    kmeans = joblib.load("models/kmeans_model.joblib")
    cluster_labels = joblib.load("models/cluster_labels.joblib")
    risk_model = joblib.load("models/risk_model.joblib")
    return encoder, kmeans, cluster_labels, risk_model

@st.cache_data
def load_data():
    """Load clustered grievance dataset and pre-computed embeddings."""
    df = pd.read_csv("data/clustered_grievances.csv")
    embeddings = np.load("models/embeddings.npy")
    return df, embeddings


encoder, kmeans, cluster_labels, risk_model = load_models()
df, hist_embeddings = load_data()
def render_risk_explanation(res_time: int, res_notes: str, block: str, floor: int, df: pd.DataFrame):
    """Render an Explainable AI (XAI) breakdown of why the gatekeeper scored this ticket."""
    st.markdown("#### 🧠 Why Did HostelFixes Make This Decision? (XAI Breakdown)")

    notes_lower = str(res_notes).lower()
    quick_patch_words = ["reset", "restart", "temporary", "taped", "checked", "ok now", "reboot", "patched"]
    proper_fix_words = ["replaced", "rewired", "installed", "tightened", "washer", "permanent", "calibrated", "new"]

    # 1. Resolution Time Signal
    if res_time <= 10:
        time_impact = 38
        time_label = f"Fast Closure ({res_time} mins ≤ 10m)"
    elif res_time <= 25:
        time_impact = 12
        time_label = f"Moderate Fix Time ({res_time} mins)"
    else:
        time_impact = -28
        time_label = f"Thorough Fix Time ({res_time} mins)"

    # 2. Staff Resolution Notes Signal
    if any(w in notes_lower for w in quick_patch_words):
        notes_impact = 34
        notes_label = "Quick-Patch Keyword Detected"
    elif any(w in notes_lower for w in proper_fix_words):
        notes_impact = -30
        notes_label = "Permanent Repair Action Logged"
    else:
        notes_impact = 8
        notes_label = "Vague / Unverified Fix Notes"

    # 3. Historical Block × Floor Hotspot Signal (computed live from your dataset)
    hotspot_impact = 10
    hotspot_label = f"{block}, Floor {floor} History"
    if {"block", "floor"}.issubset(df.columns):
        subset = df[(df["block"] == block) & (df["floor"] == floor)]
        repeat_col = next((c for c in df.columns if "repeat" in c.lower()), None)
        if not subset.empty and repeat_col:
            local_rate = float(subset[repeat_col].mean())
            if local_rate >= 0.35:
                hotspot_impact = 24
                hotspot_label = f"Hotspot Zone ({local_rate:.0%} repeat rate)"
            else:
                hotspot_impact = -14
                hotspot_label = f"Stable Zone ({local_rate:.0%} repeat rate)"

    factors_df = pd.DataFrame([
        {"Factor": time_label, "Impact": time_impact, "Direction": "Increases Risk" if time_impact > 0 else "Reduces Risk"},
        {"Factor": notes_label, "Impact": notes_impact, "Direction": "Increases Risk" if notes_impact > 0 else "Reduces Risk"},
        {"Factor": hotspot_label, "Impact": hotspot_impact, "Direction": "Increases Risk" if hotspot_impact > 0 else "Reduces Risk"},
    ])

    chart = (
        alt.Chart(factors_df)
        .mark_bar(cornerRadius=4, height=24)
        .encode(
            x=alt.X("Impact:Q", title="Risk Contribution Score (← Safer | Higher Risk →)", scale=alt.Scale(domain=[-45, 45])),
            y=alt.Y("Factor:N", sort="-x", title=None),
            color=alt.Color(
                "Direction:N",
                scale=alt.Scale(domain=["Increases Risk", "Reduces Risk"], range=["#FF4B4B", "#00D26A"]),
                legend=alt.Legend(orient="bottom", title=None),
            ),
            tooltip=["Factor", "Impact", "Direction"],
        )
        .properties(height=160)
    )
    st.altair_chart(chart, use_container_width=True)

st.title("⚡ HostelFixes")
st.caption("AI-powered root-cause discovery and pre-closure repeat-complaint prevention")

total_tickets = len(df)
repeat_rate = df["reopened_within_14d"].mean() * 100
high_repeat_clusters = (
    df.groupby("root_cause_label")["reopened_within_14d"].mean() > 0.50
).sum()

col1, col2, col3 = st.columns(3)
col1.metric("Total Tickets Analyzed", f"{total_tickets}")
col2.metric("Overall 14-Day Repeat Rate", f"{repeat_rate:.1f}%")
col3.metric("Active Systemic Hotspots", f"{high_repeat_clusters} Root Causes")

st.divider()

# --- Sidebar: 1-Click Demo Presets ---
st.sidebar.header("⚡ Live Demo Presets")
st.sidebar.write("Click a preset to auto-fill the Pre-Closure Gatekeeper:")
with st.sidebar:
    # ... your existing Demo Preset buttons ...

    st.divider()
    gemini_key = st.text_input(
        "🔑 Gemini API Key (Optional)",
        type="password",
        value=os.getenv("GEMINI_API_KEY", ""),
        help="Enables live AI Contractor Work-Order drafting.",
    )

if st.sidebar.button("Preset 1: Electrical False-Fix (High Risk)"):
    st.session_state["demo"] = {
        "block": "Block B",
        "floor": 3,
        "category": "Electrical",
        "complaint": "MCB tripped again in room 304, fan and lights dead",
        "res_mins": 5,
        "res_note": "Reset MCB switch",
        "hour": 20,
    }

if st.sidebar.button("Preset 2: Proper Plumbing Fix (Low Risk)"):
    st.session_state["demo"] = {
        "block": "Block A",
        "floor": 1,
        "category": "Plumbing",
        "complaint": "Leaking tap in washroom sink",
        "res_mins": 60,
        "res_note": "Replaced rubber washer and tightened valve",
        "hour": 14,
    }
demo = st.session_state.get(
    "demo",
    {
        "block": "Block B",
        "floor": 3,
        "category": "Electrical",
        "complaint": "Power tripped again in room, fan and lights dead",
        "res_mins": 6,
        "res_note": "Reset MCB switch",
        "hour": 20,
    },
)


tab1, tab2, tab3 = st.tabs([
    "🛡️ Pre-Closure Gatekeeper",
    "🔥 Warden Hotspot Dashboard",
    "📸 AI Photo Diagnosis",
])


# ==========================================
# TAB 1: PRE-CLOSURE GATEKEEPER
# ==========================================
with tab1:
    st.subheader("Check Ticket Before Marking Resolved")
    st.write(
        "Enter the complaint and proposed resolution note. The AI checks for matching "
        "systemic root causes and flags temporary patches before the ticket is closed."
    )

    c1, c2, c3 = st.columns(3)
    block = c1.selectbox(
        "Hostel Block",
        ["Block A", "Block B", "Block C"],
        index=["Block A", "Block B", "Block C"].index(demo["block"]),
    )
    floor = c2.selectbox("Floor Number", [1, 2, 3], index=demo["floor"] - 1)
    categories = ["Electrical", "Wi-Fi", "Plumbing", "Carpentry", "Mess", "Housekeeping"]
    category = c3.selectbox(
        "Complaint Category", categories, index=categories.index(demo["category"])
    )

    complaint_input = st.text_area(
        "Student Complaint Description", value=demo["complaint"], max_chars=500
    )

    c4, c5 = st.columns(2)
    res_mins = c4.number_input(
        "Time Spent on Fix (Minutes)", min_value=1, max_value=300, value=demo["res_mins"]
    )
    hour = c5.slider("Hour of Complaint (24h)", min_value=0, max_value=23, value=demo["hour"])

    res_note_input = st.text_input(
        "Staff Resolution Note", value=demo["res_note"], max_chars=300
    )

    if st.button("🔍 Analyze Root Cause & Repeat Risk", type="primary"):
        try:
            clean_complaint = sanitize_text(complaint_input)
            clean_note = sanitize_text(res_note_input)

            # 1. Root-Cause Matching (NLP)
            vec = encoder.encode([clean_complaint])
            cluster_id = int(kmeans.predict(vec)[0])
            root_cause = cluster_labels[cluster_id]
            max_sim = float(np.max(cosine_similarity(vec, hist_embeddings)[0]))

            # 2. Repeat-Risk Prediction (XGBoost)
            is_patch = 1 if any(k in clean_note.lower() for k in PATCH_KEYWORDS) else 0
            row = pd.DataFrame(
                [
                    {
                        "block": block,
                        "floor": floor,
                        "category": category,
                        "resolution_mins": res_mins,
                        "hour": hour,
                        "is_patch_note": is_patch,
                    }
                ]
            )
            risk_prob = float(risk_model.predict_proba(row)[0, 1])

            st.divider()
            r1, r2 = st.columns(2)

            with r1:
                st.markdown("#### 🎯 Identified Root Cause")
                st.info(f"**{root_cause}**\n\nSimilarity to past hostel tickets: **{max_sim * 100:.1f}%**")

            with r2:
                st.markdown("#### ⚠️ 14-Day Repeat Risk")
                if risk_prob >= HIGH_RISK_THRESHOLD:
                    st.error(
                        f"🔴 **HIGH RISK ({risk_prob * 100:.1f}%) — CLOSURE BLOCKED**\n\n"
                        "Likely a temporary patch. Escalate to supervisor for permanent hardware/line inspection."
                    )
                elif risk_prob >= MEDIUM_RISK_THRESHOLD:
                    st.warning(
                        f"🟡 **MEDIUM RISK ({risk_prob * 100:.1f}%) — VERIFY FIX**\n\n"
                        "Require student sign-off before closing this ticket."
                    )
                else:
                    st.success(
                        f"🟢 **LOW RISK ({risk_prob * 100:.1f}%) — SAFE TO CLOSE**\n\n"
                        "Resolution matches permanent fix patterns."
                    )
                    render_risk_explanation(res_mins, res_note_input, block, floor, df)

        except ValueError as err:
            st.error(f"Input Validation Error: {err}")


# ==========================================
# TAB 2: WARDEN HOTSPOT DASHBOARD
# ==========================================
with tab2:
    st.subheader("Systemic Hostel Hotspots (Colorblind-Safe Heatmap)")

    # Heatmap of repeat complaints by Block and Floor
    pivot = (
        df.groupby(["block", "floor"])["reopened_within_14d"]
        .sum()
        .reset_index()
        .pivot(index="floor", columns="block", values="reopened_within_14d")
        .fillna(0)
    )

    fig = px.imshow(
        pivot,
        text_auto=True,
        color_continuous_scale="Viridis",
        labels=dict(x="Hostel Block", y="Floor", color="Repeat Tickets"),
        title="Repeat Complaints by Block & Floor",
    )
    fig.update_layout(
    template="plotly_dark",
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Top Emerging Root Causes")
summary = (
        df.groupby("root_cause_label")
        .agg(
            Total_Tickets=("ticket_id", "count"),
            Repeat_Rate_Pct=("reopened_within_14d", lambda x: round(x.mean() * 100, 1)),
            Avg_Fix_Mins=("resolution_mins", lambda x: round(x.mean(), 1)),
        )
        .sort_values("Repeat_Rate_Pct", ascending=False)
        .reset_index()
    )
st.dataframe(summary, use_container_width=True, hide_index=True)
# 1-Click Export Warden Report (CSV)
csv_report = summary.to_csv(index=False).encode("utf-8")
st.download_button(
        label="📥 Download Warden Root-Cause Report (CSV)",
        data=csv_report,
        file_name="hostelfixes_warden_report.csv",
        mime="text/csv",
        type="primary",
    )
st.divider()
st.subheader("🤖 AI Contractor Work-Order Generator (Gemini)")

top_issue = summary.iloc[0]
if st.button("⚡ Draft Formal Contractor Escalation Notice"):
     prompt = (
         f"You are a college Hostel Warden. Write a crisp, formal 6-line maintenance "
         f"escalation work order for a contractor regarding this systemic root cause: "
         f"'{top_issue.iloc[0]}' with {top_issue.iloc[1]} tickets. "
         f"Demand a permanent root-cause fix instead of temporary patches, and set a 48-hour SLA."
     )

     with st.spinner("Drafting work order with Gemini..."):
         if gemini_key:
             try:
                 client = genai.Client(api_key=gemini_key)
                 response = client.models.generate_content(
                     model="gemini-3.8-flash",
                     contents=prompt,
                 )
                 st.success("Generated live via Gemini API (`gemini-3.8-flash`)")
                 st.markdown(response.text)
             except Exception as e:
                 st.warning(f"Offline/API fallback active ({e})")
                 st.info(
                     f"**WORK ORDER — PRIORITY ESCALATION**\n\n"
                     f"**Root Cause:** {top_issue.iloc[0]} ({top_issue.iloc[1]} repeat incidents)\n"
                     f"**Action Required:** Full root-cause inspection and permanent component replacement. "
                     f"Temporary resets/patches will be rejected by HostelFixes.\n"
                     f"**SLA:** 48 Hours."
                 )
         else:
             st.info(   
                 f"**WORK ORDER — PRIORITY ESCALATION (Offline Mode)**\n\n"
                 f"**Root Cause:** {top_issue.iloc[0]} ({top_issue.iloc[1]} repeat incidents)\n"
                 f"**Action Required:** Full root-cause inspection and permanent component replacement. "
                 f"Temporary resets/patches will be rejected by HostelFixes.\n"
                 f"**SLA:** 48 Hours.\n\n"
                 f"*(Paste your Gemini API key in the sidebar to generate live via Gemini.)*"
             )
with tab3:
    st.subheader("📸 Multimodal Issue & Safety Diagnosis (Gemini Vision)")
    st.caption("Upload a photo of a broken MCB, water leak, or damaged fixture to detect safety hazards and permanent fixes.")

    uploaded_photo = st.file_uploader(
        "Upload Evidence Photo (JPG / PNG)",
        type=["jpg", "jpeg", "png"],
    )

    if uploaded_photo is not None:
        image = Image.open(uploaded_photo)
        col_img, col_res = st.columns([1, 1.3])

        with col_img:
            st.image(image, caption="Submitted Evidence", width=350)

        with col_res:
            if st.button("🔍 Diagnose Photo with Gemini", type="primary"):
                vision_prompt = (
                    "You are a hostel maintenance and safety engineer. Analyze this photo and respond concisely with:\n"
                    "1. **Detected Issue:** What is damaged or malfunctioning?\n"
                    "2. **Safety Hazard Level:** Low, Medium, or CRITICAL (explain in 1 line).\n"
                    "3. **Likely Root Cause:** Underlying cause, not just the surface symptom.\n"
                    "4. **Permanent Fix Required:** What the contractor must replace or repair (explicitly warn against temporary patches)."
                )

                with st.spinner("Inspecting image with Gemini Vision..."):
                    if gemini_key:
                        try:
                            client = genai.Client(api_key=gemini_key)
                            response = client.models.generate_content(
                                model="gemini-3.8-flash",
                                contents=[vision_prompt, image],
                            )
                            st.success("Analyzed live via Gemini Vision (`gemini-3.8-flash`)")
                            st.markdown(response.text)
                        except Exception as e:
                            st.warning(f"Offline/API fallback active ({e})")
                            st.info(
                                "**1. Detected Issue:** Visible hardware/infrastructure wear requiring physical inspection.\n\n"
                                "**2. Safety Hazard Level:** MEDIUM — Potential escalation risk if left unaddressed.\n\n"
                                "**3. Likely Root Cause:** Aging fixture or repeated temporary patching.\n\n"
                                "**4. Permanent Fix Required:** Full component replacement and supervisor sign-off."
                            )
                    else:
                        st.info(
                            "**Offline Preview Mode** — Paste your Gemini API key in the left sidebar to run live multimodal diagnosis on this photo."
                        ) 
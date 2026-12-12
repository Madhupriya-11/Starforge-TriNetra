"""
app.py  -  Streamlit demo: village map, ranked alert preview, simulated basic phone (Person 3)

Run:  streamlit run app.py
Reads data/village_latest.csv and data/village_anomalies.csv (made by pipeline.py).
"""
from io import BytesIO
import os

from gtts import gTTS
import pandas as pd
import streamlit as st

from risk import (
    SMS_MESSAGES,
    STATUS_LABEL,
    SYMPTOM_OPTIONS,
    VOICE_MESSAGES,
    build_table,
)

st.set_page_config(page_title="Village Crop Alert", layout="wide")

DATA_FILE = "data/village_latest.csv"
ANOMALIES_FILE = "data/village_anomalies.csv"
LANGUAGES = ["Kannada", "English", "Hindi", "Telugu"]
LANG_CODES = {"Kannada": "kn", "English": "en", "Hindi": "hi", "Telugu": "te"}

DEMO = pd.DataFrame([
    ("Mandya",        12.5218, 76.8951, -0.3,  0.1),
    ("Maddur",        12.5846, 77.0450, -2.1,  0.4),
    ("Malavalli",     12.3860, 77.0610, -1.9, -1.6),
    ("Srirangapatna", 12.4180, 76.6930,  0.2,  0.3),
    ("Pandavapura",   12.4930, 76.6700, -1.2,  0.0),
], columns=["name", "lat", "lon", "NDVI_z", "NDMI_z"])


@st.cache_data
def load():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE), "Real satellite data"
    return DEMO.copy(), "DEMO data (data/village_latest.csv not found)"


@st.cache_data
def load_history():
    if os.path.exists(ANOMALIES_FILE):
        return pd.read_csv(ANOMALIES_FILE)
    return pd.DataFrame()


@st.cache_data
def make_voice_audio(text, lang_code):
    tts = gTTS(text=text, lang=lang_code)
    buf = BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read()


data, source = load()
history_df = load_history()

if "replies" not in st.session_state:
    st.session_state.replies = {}
if "sent" not in st.session_state:
    st.session_state.sent = set()

with st.sidebar:
    st.subheader("What-If Simulator")
    sim_mode = st.checkbox("Simulate satellite values (demo mode)", value=False)
    if sim_mode:
        st.caption("Simulation for live demonstration")
        sim_village = st.selectbox("Target village", data["name"].tolist())
        sim_ndvi = st.slider("Greenness anomaly (NDVI_z)", -3.5, 1.0, -2.4, 0.1)
        sim_ndmi = st.slider("Moisture anomaly (NDMI_z)", -3.5, 1.0, -0.3, 0.1)
        sim_stage = st.selectbox("Crop stage", ["Vulnerable stage (May)", "Current stage (Nov)"])

        mask = data["name"] == sim_village
        data.loc[mask, "NDVI_z"] = sim_ndvi
        data.loc[mask, "NDMI_z"] = sim_ndmi
        if "window_start" in data.columns:
            data.loc[mask, "window_start"] = "2026-05-15" if "May" in sim_stage else "2026-11-30"

table = build_table(data, st.session_state.replies)

st.title("Village Crop Alert - prototype")
latest_date = str(data["window_start"].max())[:10] if "window_start" in data.columns else "2026-11-30"
st.caption(
    f"Pilot area: Mandya district, Karnataka | Source: {source} (as of {latest_date}) | Confidence: High (7-yr baseline)"
)

tab_map, tab_alert, tab_phone = st.tabs(["Village map", "Alert preview", "Basic phone (simulated)"])

# ------------------------------------------------------------------ TAB 1: MAP
with tab_map:
    left, right = st.columns([3, 2])
    with left:
        st.map(table, latitude="lat", longitude="lon", color="color", size=2200)
        st.caption("Red: possible pest risk | Orange: water stress likely | Yellow: watch | Green: normal")
    with right:
        view = table[["Village", "Status", "Top candidate", "Risk score", "Symptom reports (1-4 / 5)"]].copy()
        view["Status"] = view["Status"].map(STATUS_LABEL)
        st.dataframe(view.sort_values("Risk score", ascending=False), hide_index=True, width="stretch")

# -------------------------------------------------------- TAB 2: ALERT PREVIEW
with tab_alert:
    flagged = table["Village"].tolist()
    if not flagged:
        st.info("No village needs an alert right now.")
    else:
        village = st.selectbox("Village", flagged)
        lang = st.radio("Language", LANGUAGES, horizontal=True)
        row = table[table["Village"] == village].iloc[0]

        st.subheader(f"{village}: {STATUS_LABEL[row['Status']]}")
        st.write("**Satellite summary:**", row["Why"])

        # Ranked Candidates with Reasons
        st.write("### Ranked Cause Candidates")
        for cand in row["Ranked"]:
            with st.container(border=True):
                c_left, c_right = st.columns([3, 1])
                c_left.markdown(f"**#{cand['rank']} {cand['name']}** — *{cand['symptom_match']}*")
                c_right.markdown(f"Score: **{cand['score']:.2f}**")
                st.caption(cand["reason"])

        st.divider()

        # Side-by-side SMS (short, top 2-3 options) vs Voice Call (full 5-option menu)
        col_sms, col_voice = st.columns(2)
        with col_sms:
            st.write("**SMS Preview (Short — Top Options Only)**")
            if row["Status"] in SMS_MESSAGES:
                sms_text = SMS_MESSAGES[row["Status"]][lang]
                st.success(sms_text)
                st.caption(f"Character count: {len(sms_text)} chars (kept concise for basic SMS; top 2–3 options included).")
            else:
                st.info("No active stress alert needed — crop conditions are within normal or watch range.")

        with col_voice:
            st.write("**Voice Call IVR Script (Full 5-Option Symptom Menu)**")
            voice_text = VOICE_MESSAGES[lang]
            st.warning(voice_text)
            st.caption("Full 5-option symptom menu delivered via automated voice call for non-literate farmers.")

        st.caption("Possible risk at village level, not a confirmed diagnosis. Please check the field.")
        if st.button("Send alert (simulated)"):
            st.session_state.sent.add(village)
            st.toast(f"SMS & Voice alert sent to farmers in {village}")

        if not history_df.empty and "name" in history_df.columns:
            vhist = history_df[history_df["name"] == village].sort_values("window_start")
            chart_cols = [c for c in ["NDVI_z", "NDMI_z", "rain_mm_z"] if c in vhist.columns]
            if not vhist.empty and chart_cols:
                st.divider()
                st.write(f"**2026 Crop & Rainfall Anomaly Trend ({village})**")
                st.caption("Values below -1.0 show a drop compared to the 2019–2025 normal baseline.")
                st.line_chart(vhist.set_index("window_start")[chart_cols])

# ---------------------------------------------------- TAB 3: SIMULATED PHONE
with tab_phone:
    sent = sorted(st.session_state.sent)
    if not sent:
        st.info("Send an alert from the 'Alert preview' tab first.")
    else:
        pv = st.selectbox("Farmer's village", sent, key="pv")
        plang = st.radio("Phone language", LANGUAGES, horizontal=True, key="pl")
        status = table[table["Village"] == pv].iloc[0]["Status"]
        sms_msg = SMS_MESSAGES[status][plang] if status in SMS_MESSAGES else SMS_MESSAGES["pest"][plang]
        voice_msg = VOICE_MESSAGES[plang]

        phone_col, menu_col = st.columns([1, 1])

        with phone_col:
            st.markdown(
                f"""<div style="max-width:330px;margin:auto;border:6px solid #222;border-radius:24px;
                padding:18px;background:#f4f4f4;color:#111;">
                <div style="text-align:center;font-size:12px;color:#666;">SMS (Top options — length limited)</div>
                <div style="background:#dff0d8;border-radius:12px;padding:12px;margin-top:10px;
                font-size:14px;line-height:1.4;">{sms_msg}</div>
                <div style="text-align:center;font-size:11px;color:#888;margin-top:8px;">
                no internet or app needed</div></div>""",
                unsafe_allow_html=True,
            )

        with menu_col:
            st.write("**Automated IVR Voice Call (Full 5-Option Menu):**")
            try:
                audio_bytes = make_voice_audio(voice_msg, LANG_CODES[plang])
                st.audio(audio_bytes, format="audio/mp3")
            except Exception:
                st.caption("Voice audio requires an active internet connection.")

            st.write("**Symptom Menu (Press 1–5 on keypad):**")
            opts = SYMPTOM_OPTIONS[plang]
            for key_num in ["1", "2", "3", "4", "5"]:
                if st.button(opts[key_num], key=f"btn_{pv}_{plang}_{key_num}", width="stretch"):
                    st.session_state.replies.setdefault(pv, []).append(key_num)
                    st.rerun()

        votes = st.session_state.replies.get(pv, [])
        breakdown = ", ".join([f"Option {k}: {votes.count(k)}" for k in ["1", "2", "3", "4", "5"]])
        st.divider()
        st.caption(f"Replies from {pv} ({len(votes)} total) → {breakdown}. See the Village map tab for updated risk.")

if st.sidebar.button("Reset replies and alerts"):
    st.session_state.replies = {}
    st.session_state.sent = set()
    st.rerun()
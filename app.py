"""
app.py  -  Streamlit demo: village map, alert preview, simulated basic phone (Person 3)

Run:  streamlit run app.py
Reads data/village_latest.csv and data/village_anomalies.csv (made by pipeline.py).
"""
from io import BytesIO
import os

from gtts import gTTS
import pandas as pd
import streamlit as st

from risk import (
    MESSAGES,
    OPTION_TO_PEST,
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
    ("Mandya",        12.5393, 76.9131, -0.3,  0.1, 27.5, 68.0),
    ("Maddur",        12.5811, 77.0579, -2.1,  0.4, 30.2, 55.0),
    ("Malavalli",     12.3773, 77.0510, -1.9, -1.6, 31.0, 50.0),
    ("Srirangapatna", 12.4043, 76.7004,  0.2,  0.3, 26.8, 72.0),
    ("Pandavapura",   12.4946, 76.6690, -1.2,  0.0, 28.4, 76.0),
    ("K R Pete",      12.6600, 76.4900, -0.6, -0.2, 27.9, 64.0),
    ("Nagamangala",   12.8234, 76.7611, -1.7, -0.2, 29.8, 58.0),
], columns=["name", "lat", "lon", "NDVI_z", "NDMI_z", "temp_c", "rh_pct"])


@st.cache_data
def load():
    if os.path.exists(DATA_FILE):
        return pd.read_csv(DATA_FILE), "Real satellite + ERA5-Land data"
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
data = data.copy()
history_df = load_history()

if "replies" not in st.session_state:
    st.session_state.replies = {}
if "sent" not in st.session_state:
    st.session_state.sent = set()

with st.sidebar:
    st.subheader("What-If Simulator")
    sim_mode = st.checkbox("Simulate satellite values (demo mode)", value=False)
    if sim_mode:
        st.warning("SIMULATED MODE ACTIVE — showing synthetic values for demo")
        sim_village = st.selectbox("Target village", data["name"].tolist())
        sim_ndvi = st.slider("Greenness anomaly (NDVI_z)", -3.5, 1.0, -2.4, 0.1)
        sim_ndmi = st.slider("Moisture anomaly (NDMI_z)", -3.5, 1.0, -0.3, 0.1)
        sim_temp = st.slider("Temperature (°C)", 20.0, 38.0, 30.5, 0.5)
        sim_rh = st.slider("Relative humidity (%)", 30.0, 95.0, 56.0, 1.0)
        sim_stage = st.selectbox("Crop stage", ["Vulnerable stage (May)", "Current stage (Nov)"])

        mask = data["name"] == sim_village
        data.loc[mask, "NDVI_z"] = sim_ndvi
        data.loc[mask, "NDMI_z"] = sim_ndmi
        data.loc[mask, "temp_c"] = sim_temp
        data.loc[mask, "rh_pct"] = sim_rh
        if "window_start" in data.columns:
            data.loc[mask, "window_start"] = "2026-05-15" if "May" in sim_stage else "2026-11-30"

table = build_table(data, st.session_state.replies)

st.title("Village Crop Alert - prototype")
if sim_mode:
    st.error("SIMULATED DATA VIEW — Demo sliders are overriding satellite/weather readings for live demonstration.")

latest_date = str(data["window_start"].max())[:10] if "window_start" in data.columns else "2026-11-30"
active_source = f"SIMULATED ({sim_village})" if sim_mode else source
st.caption(
    f"Pilot area: Mandya district, Karnataka | Source: {active_source} (as of {latest_date}) "
    f"| Baseline: 2019–2025 (7 yrs)"
)

tab_map, tab_alert, tab_phone = st.tabs(["Village map", "Alert preview", "Basic phone (simulated)"])

with tab_map:
    left, right = st.columns([3, 2])
    with left:
        st.map(table, latitude="lat", longitude="lon", color="color", size=2200)
        badge = " [SIMULATED]" if sim_mode else ""
        st.caption(
            f"Red: possible pest risk | Orange: water stress likely | "
            f"Yellow: watch | Green: normal{badge}"
        )
    with right:
        view = table[["Village", "Status", "Top candidate", "Risk score", "Symptom reports (1-4 / 5)"]].copy()
        view["Status"] = view["Status"].map(STATUS_LABEL)
        st.dataframe(view.sort_values("Risk score", ascending=False),
                     hide_index=True, width="stretch")

with tab_alert:
    flagged = table["Village"].tolist()
    if not flagged:
        st.info("No village needs an alert right now.")
    else:
        village = st.selectbox("Village", flagged)
        lang = st.radio("Language", LANGUAGES, horizontal=True)
        row = table[table["Village"] == village].iloc[0]
        vdata = data[data["name"] == village].iloc[0]

        st.subheader(f"{village}: {STATUS_LABEL[row['Status']]}" + (" [SIMULATED]" if sim_mode and village == sim_village else ""))
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Greenness (NDVI_z)", f"{vdata.get('NDVI_z', 0):.2f}")
        m2.metric("Moisture (NDMI_z)", f"{vdata.get('NDMI_z', 0):.2f}")
        if "temp_c" in vdata and not pd.isna(vdata["temp_c"]):
            m3.metric("Temp (ERA5-Land)", f"{vdata['temp_c']:.1f} °C")
        if "rh_pct" in vdata and not pd.isna(vdata["rh_pct"]):
            m4.metric("Humidity (ERA5-Land)", f"{vdata['rh_pct']:.0f}%")

        st.write("**Why we flagged it:**", row["Why"])

        st.write("**Top Ranked Pest / Stress Candidates:**")
        for cand in row["Ranked"][:3]:
            with st.expander(f"#{cand['rank']} {cand['name']} (Score: {cand['score']}) — {cand['symptom_match']}", expanded=(cand["rank"] == 1)):
                st.write("**Evidence:**", cand["reason"])
                st.write("**KVK-Safe Field Action:**", cand["advice"])

        st.write("**SMS the farmer receives:**")
        if row["Status"] in MESSAGES:
            st.success(MESSAGES[row["Status"]][lang])
        else:
            st.info("No active stress alert needed — crop conditions are within normal or watch range.")
        st.caption("Possible risk at village level, not a confirmed diagnosis. Please check the field.")
        if st.button("Send alert (simulated)"):
            st.session_state.sent.add(village)
            st.toast(f"Alert sent to farmers in {village}")

        if not history_df.empty and "name" in history_df.columns:
            vhist = history_df[history_df["name"] == village].sort_values("window_start")
            chart_cols = [c for c in ["NDVI_z", "NDMI_z", "rain_mm_z"] if c in vhist.columns]
            if not vhist.empty and chart_cols:
                st.divider()
                st.write(f"**2026 Crop & Rainfall Anomaly Trend ({village})**")
                st.caption("Values below -1.0 show a drop compared to the 2019–2025 normal baseline.")
                st.line_chart(vhist.set_index("window_start")[chart_cols])

with tab_phone:
    sent = sorted(st.session_state.sent)
    if not sent:
        st.info("Send an alert from the 'Alert preview' tab first.")
    else:
        pv = st.selectbox("Farmer's village", sent, key="pv")
        plang = st.radio("Phone language", LANGUAGES, horizontal=True, key="pl")
        status = table[table["Village"] == pv].iloc[0]["Status"]
        msg = MESSAGES[status][plang] if status in MESSAGES else MESSAGES["pest"][plang]

        phone_col, menu_col = st.columns([1, 1])
        with phone_col:
            st.markdown(
                f"""<div style="max-width:320px;margin:auto;border:6px solid #222;border-radius:24px;
                padding:18px;background:#f4f4f4;color:#111;">
                <div style="text-align:center;font-size:12px;color:#666;">2G SMS (Top Options)</div>
                <div style="background:#dff0d8;border-radius:12px;padding:12px;margin-top:10px;
                font-size:15px;line-height:1.4;">{msg}</div>
                <div style="text-align:center;font-size:11px;color:#888;margin-top:8px;">
                no internet or smartphone app needed</div></div>""",
                unsafe_allow_html=True)

        with menu_col:
            st.write("**Automated IVR Voice Call (Full 1–5 Symptom Menu):**")
            local_audio = f"audio/ivr_{plang}.mp3"
            if os.path.exists(local_audio):
                st.audio(local_audio, format="audio/mp3")
            else:
                try:
                    audio_bytes = make_voice_audio(VOICE_MESSAGES[plang], LANG_CODES[plang])
                    st.audio(audio_bytes, format="audio/mp3")
                except Exception:
                    st.caption("Voice audio requires an active internet connection.")

            st.write("**Farmer Keypad Reply (Press 1–5):**")
            opts = SYMPTOM_OPTIONS[plang]
            for key_num in ["1", "2", "3", "4", "5"]:
                if st.button(opts[key_num], key=f"btn_{pv}_{plang}_{key_num}", width="stretch"):
                    st.session_state.replies.setdefault(pv, []).append(key_num)
                    st.rerun()

            votes = st.session_state.replies.get(pv, [])
            confirmed_pests = [OPTION_TO_PEST[v] for v in votes if v in OPTION_TO_PEST]
            st.divider()
            st.caption(
                f"Replies from {pv} ({len(votes)} total): "
                + ", ".join([f"Option {k}: {votes.count(k)}" for k in ["1", "2", "3", "4", "5"]])
            )
            if confirmed_pests:
                st.success(f"Confirmed field symptoms in {pv}: {', '.join(dict.fromkeys(confirmed_pests))}")

if st.sidebar.button("Reset replies and alerts"):
    st.session_state.replies = {}
    st.session_state.sent = set()
    st.rerun()
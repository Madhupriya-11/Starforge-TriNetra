"""
app.py  -  Streamlit demo: village map, alert preview, simulated basic phone

Run:  streamlit run app.py
Reads data/village_latest.csv and data/village_anomalies.csv (made by pipeline.py).
"""
from io import BytesIO
import os

from gtts import gTTS
import pandas as pd
import streamlit as st

from risk import ALERT_T, WATCH_T, build_table
from triage_fixes import (
    KEY_FROM_OPTION,
    NAME_EN,
    NONE_OPTION,
    anomaly_chart,
    build_sms,
    build_voice_text,
    menu_for,
    option_text,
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
    ("Nagamangala",   12.8234, 76.7611, -0.4, -2.2, 28.5, 62.0),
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
        st.warning("SIMULATED MODE ACTIVE — demo sliders override real readings")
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
        view = table[["Village", "Status label", "Top candidate", "Risk score", "Replies (1-5 / 0)"]].copy()
        view = view.rename(columns={"Status label": "Status"})
        st.dataframe(view.sort_values("Risk score", ascending=False),
                     hide_index=True, width="stretch")

with tab_alert:
    flagged = table["Village"].tolist()
    if not flagged:
        st.info("No village needs an alert right now.")
    else:
        village = st.selectbox("Village", flagged)
        lang = st.radio("Language", LANGUAGES, horizontal=True)
        lang_code = LANG_CODES[lang]
        row = table[table["Village"] == village].iloc[0]
        decision = row["Decision"]
        vdata = data[data["name"] == village].iloc[0]

        sim_tag = " [SIMULATED]" if sim_mode and village == sim_village else ""
        st.subheader(f"{village}: {row['Status label']}{sim_tag}")

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Greenness (NDVI_z)", f"{vdata.get('NDVI_z', 0):.2f}")
        m2.metric("Moisture (NDMI_z)", f"{vdata.get('NDMI_z', 0):.2f}")
        if "temp_c" in vdata and not pd.isna(vdata["temp_c"]):
            m3.metric("Temp (ERA5-Land)", f"{vdata['temp_c']:.1f} °C")
        hum_val = vdata.get("rh_pct", vdata.get("humidity_pct"))
        if hum_val is not None and not pd.isna(hum_val):
            m4.metric("Humidity (ERA5-Land)", f"{hum_val:.0f}%")

        st.write("**Why we flagged it:**", row["Why"])

        above_watch = [c for c in decision["ranked"] if c["score"] >= WATCH_T]
        if above_watch:
            st.write("**Candidates Above Watch Threshold:**")
            for idx, cand in enumerate(above_watch, start=1):
                with st.expander(
                    f"#{idx} {cand['name']} (Score: {cand['score']:.2f})",
                    expanded=(idx == 1),
                ):
                    st.write("**Evidence:**", cand["evidence"])
                    st.write("**KVK-Safe Field Action:**", cand["advice"])
        else:
            st.info(f"All pest & water stress scores are below the watch threshold ({WATCH_T:.1f}).")

        st.write("**SMS the farmer receives:**")
        sms_text = build_sms(decision, lang=lang_code)
        if sms_text:
            st.success(sms_text)
        else:
            st.info("No alert — crop conditions are within normal or watch range (SMS is only sent for Alert status).")

        st.caption("Possible risk at village level, not a confirmed diagnosis. Please check the field.")
        if st.button("Send alert (simulated)"):
            st.session_state.sent.add(village)
            st.toast(f"Alert sent to farmers in {village}")

        if not history_df.empty and "name" in history_df.columns:
            vhist = history_df[history_df["name"] == village].sort_values("window_start")
            series_map = {}
            if "NDVI_z" in vhist.columns:
                series_map["NDVI_z"] = "Greenness (NDVI_z)"
            if "NDMI_z" in vhist.columns:
                series_map["NDMI_z"] = "Leaf moisture (NDMI_z)"
            if "rain_mm_z" in vhist.columns:
                latest_rain_dt = ""
                if "rain_date" in vdata and not pd.isna(vdata["rain_date"]) and str(vdata["rain_date"]) != "":
                    latest_rain_dt = f" (latest: {str(vdata['rain_date'])[:10]})"
                series_map["rain_mm_z"] = f"Rainfall (rain_mm_z){latest_rain_dt}"

            if not vhist.empty and series_map:
                st.divider()
                st.write(f"**2026 Crop & Rainfall Anomaly Trend ({village})**")
                st.caption(
                    "Dashed line at -1.0 SD marks the watch threshold; values beyond ±3.0 SD are shown at the edge."
                )
                st.altair_chart(anomaly_chart(vhist, "window_start", series_map), use_container_width=True)

with tab_phone:
    sent = sorted(st.session_state.sent)
    if not sent:
        st.info("Send an alert from the 'Alert preview' tab first.")
    else:
        pv = st.selectbox("Farmer's village", sent, key="pv")
        plang = st.radio("Phone language", LANGUAGES, horizontal=True, key="pl")
        plang_code = LANG_CODES[plang]
        row = table[table["Village"] == pv].iloc[0]
        decision = row["Decision"]

        sms_msg = build_sms(decision, lang=plang_code)
        voice_msg = build_voice_text(decision, lang=plang_code)
        menu_opts = menu_for(decision)

        if not sms_msg:
            st.info(f"{pv} is currently '{row['Status label']}' — no active SMS/IVR alert is needed.")
        else:
            phone_col, menu_col = st.columns([1, 1])
            with phone_col:
                st.markdown(
                    f"""<div style="max-width:320px;margin:auto;border:6px solid #222;border-radius:24px;
                    padding:18px;background:#f4f4f4;color:#111;">
                    <div style="text-align:center;font-size:12px;color:#666;">2G SMS</div>
                    <div style="background:#dff0d8;border-radius:12px;padding:12px;margin-top:10px;
                    font-size:15px;line-height:1.4;">{sms_msg}</div>
                    <div style="text-align:center;font-size:11px;color:#888;margin-top:8px;">
                    no internet or smartphone app needed</div></div>""",
                    unsafe_allow_html=True,
                )

            with menu_col:
                st.write("**Automated IVR Voice Call (for non-literate farmers):**")
                try:
                    audio_bytes = make_voice_audio(voice_msg, plang_code)
                    st.audio(audio_bytes, format="audio/mp3")
                except Exception:
                    st.caption("Voice audio requires an active internet connection.")

                st.write("**Farmer Keypad Reply (matches SMS & Voice):**")
                for opt in menu_opts:
                    label = f"{opt} = {option_text(opt, plang_code)}"
                    if st.button(label, key=f"btn_{pv}_{plang_code}_{opt}", width="stretch"):
                        st.session_state.replies.setdefault(pv, []).append(opt)
                        st.rerun()

                votes = [int(v) for v in st.session_state.replies.get(pv, [])]
                confirmed = [NAME_EN[KEY_FROM_OPTION[v]] for v in votes if v in KEY_FROM_OPTION]
                st.divider()
                st.caption(
                    f"Replies from {pv} ({len(votes)} total): "
                    + ", ".join([f"{o}: {votes.count(o)}" for o in menu_opts])
                )
                if confirmed:
                    st.success(f"Confirmed field reports in {pv}: {', '.join(dict.fromkeys(confirmed))}")

if st.sidebar.button("Reset replies and alerts"):
    st.session_state.replies = {}
    st.session_state.sent = set()
    st.rerun()
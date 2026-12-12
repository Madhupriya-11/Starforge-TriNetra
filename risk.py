"""
risk.py  -  Rules, messages and the farmer-reply feedback loop   (Person 2 owns this file)

No Streamlit code here, so it can be tested on its own.
Replace the thresholds and rules below with ones backed by your sources.
"""
import pandas as pd

# ----------------------------------------------------------------- thresholds
# z-scores: how far this season is from the village's own normal (negative = weaker)
T = {
    "weak": -1.0,      # slightly weaker than normal -> "watch"
    "strong": -1.5,    # clearly weaker than normal -> alert
    "dry": -1.0,       # moisture clearly below normal
}

STATUS_LABEL = {"pest": "Possible pest risk", "water": "Water stress likely",
                "watch": "Watch", "normal": "Normal"}
STATUS_COLOR = {"pest": "#d62728", "water": "#ff7f0e", "watch": "#e6c200", "normal": "#2ca02c"}

MESSAGES = {
    "pest": {
        "English": ("Possible pest risk in your village. Please check the underside of crop "
                    "leaves. Reply 1 if you see pests, 2 if not."),
        "Kannada": ("ನಿಮ್ಮ ಹಳ್ಳಿಯಲ್ಲಿ ಕೀಟಬಾಧೆಯ ಸಾಧ್ಯತೆ ಇದೆ. ದಯವಿಟ್ಟು ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ. "
                    "ಕೀಟ ಕಂಡರೆ 1, ಇಲ್ಲದಿದ್ದರೆ 2 ಎಂದು ಉತ್ತರಿಸಿ."),
        "Hindi": ("आपके गाँव में कीट लगने की संभावना है। कृपया फसल के पत्तों के निचले हिस्से की जाँच करें। "
                  "यदि कीट दिखें तो 1, नहीं तो 2 लिखकर जवाब दें।"),
        "Telugu": ("మీ గ్రామంలో పంటకు పురుగుల బెడద వచ్చే అవకాశం ఉంది. దయచేసి ఆకుల అడుగు భాగాన్ని "
                   "పరిశీలించండి. పురుగులు కనిపిస్తే 1 అని, లేకపోతే 2 అని సమాధానం పంపండి."),
    },
    "water": {
        "English": ("Signs of water stress in your village. Please check soil moisture and "
                    "irrigate if needed. Reply 1 if the field is dry, 2 if not."),
        "Kannada": ("ನಿಮ್ಮ ಹಳ್ಳಿಯಲ್ಲಿ ಬೆಳೆಗೆ ನೀರಿನ ಕೊರತೆಯ ಲಕ್ಷಣಗಳಿವೆ. ಮಣ್ಣಿನ ತೇವಾಂಶ ಪರಿಶೀಲಿಸಿ ಮತ್ತು "
                    "ಅಗತ್ಯವಿದ್ದರೆ ನೀರಾವರಿ ಮಾಡಿ. ಹೊಲ ಒಣಗಿದ್ದರೆ 1, ಇಲ್ಲದಿದ್ದರೆ 2 ಎಂದು ಉತ್ತರಿಸಿ."),
        "Hindi": ("आपके गाँव में फसल में पानी की कमी के संकेत हैं। कृपया मिट्टी की नमी की जाँच करें और "
                  "आवश्यकता हो तो सिंचाई करें। यदि खेत सूखा है तो 1, नहीं तो 2 लिखकर जवाब दें।"),
        "Telugu": ("మీ గ్రామంలో పంటకు నీటి కొరత లక్షణాలు కనిపిస్తున్నాయి. దయచేసి నేల తేమను "
                   "పరిశీలించి అవసరమైతే నీరు పెట్టండి. పొలం ఎండిపోయి ఉంటే 1 అని, లేకపోతే 2 అని పంపండి."),
    },
}

REPLY_LABELS = {
    "English": ("Reply 1", "Reply 2"),
    "Kannada": ("ಉತ್ತರ 1", "ಉತ್ತರ 2"),
    "Hindi": ("उत्तर 1", "उत्तर 2"),
    "Telugu": ("సమాధానం 1", "సమాధానం 2"),
}


# ---------------------------------------------------------------------- rules
def classify(row):
    """Return (status, score, why) for one village.
    TODO (Person 2): add crop-stage rules, rainfall (rain_mm_z), and cite sources."""
    ndvi_z, ndmi_z = row.get("NDVI_z"), row.get("NDMI_z")
    if pd.isna(ndvi_z):
        return "normal", 0.0, "Not enough clear satellite data in this period."
    ndmi_z = 0.0 if pd.isna(ndmi_z) else ndmi_z

    if ndvi_z < T["strong"] and ndmi_z < T["dry"]:
        return "water", abs(ndvi_z), (
            f"Crop greenness is {abs(ndvi_z):.1f} units below this village's normal and "
            f"leaf moisture is also low, so water stress is more likely than pests.")
    if ndvi_z < T["strong"]:
        return "pest", abs(ndvi_z), (
            f"Crop greenness is {abs(ndvi_z):.1f} units below normal but moisture is normal, "
            f"so a pest or disease problem is possible.")
    if ndvi_z < T["weak"]:
        return "watch", abs(ndvi_z), "Slightly weaker than normal. We are watching this village."
    return "normal", 0.0, "Crop condition is within the normal range."


def build_table(df, replies):
    """Combine satellite rules with farmer replies. replies = {village: ["1", "2", ...]}"""
    rows = []
    for _, r in df.iterrows():
        status, score, why = classify(r)
        votes = replies.get(r["name"], [])
        yes, no = votes.count("1"), votes.count("2")
        adjusted = max(0.0, score + 0.5 * yes - 0.3 * no)       # the feedback loop
        if status in ("watch", "normal") and yes >= 2:
            status = "pest"
            why += " Several farmers have confirmed pests, so the risk is raised."
        rows.append({"Village": r["name"], "Status": status, "Risk score": round(adjusted, 2),
                     "Replies (1/2)": f"{yes}/{no}", "Why": why,
                     "lat": r["lat"], "lon": r["lon"], "color": STATUS_COLOR[status]})
    return pd.DataFrame(rows)
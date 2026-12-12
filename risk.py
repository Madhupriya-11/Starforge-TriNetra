"""
risk.py  -  Rules, 4-pest ranked candidates, symptom menu, and farmer-reply feedback loop
"""
import pandas as pd

CROP = "Sugarcane"
PEST = "Early shoot borer"

# ----------------------------------------------------------------- thresholds
T = {
    "weak": -1.0,       # slightly weaker than normal -> watch
    "strong": -1.5,     # clearly weaker than normal -> alert
    "dry": -1.0,        # moisture clearly below normal
    "rain_dry": -1.0,   # rainfall at least 1 standard deviation below normal
}
STAGE = {"min_days": 0, "max_days": 90}
VULNERABLE_MONTHS = {4, 5}


def in_vulnerable_stage(row):
    """True if the crop is in the young tillering stage early shoot borer attacks."""
    age = row.get("crop_age_days")
    if age is not None and not pd.isna(age):
        return STAGE["min_days"] <= age <= STAGE["max_days"]
    start = pd.to_datetime(row.get("window_start"), errors="coerce")
    if pd.isna(start):
        return True
    return start.month in VULNERABLE_MONTHS


STATUS_LABEL = {
    "pest": "Possible pest risk",
    "water": "Water stress likely",
    "watch": "Watch",
    "normal": "Normal",
}
STATUS_COLOR = {
    "pest": "#d62728",
    "water": "#ff7f0e",
    "watch": "#e6c200",
    "normal": "#2ca02c",
}

# 5-option symptom menu (shared across phone keypad & voice IVR)
SYMPTOM_OPTIONS = {
    "English": {
        "1": "1 = Central shoot drying (deadheart)",
        "2": "2 = White streaks at the top",
        "3": "3 = Sticky honeydew or black mould",
        "4": "4 = White woolly patches on leaves",
        "5": "5 = None of these",
    },
    "Kannada": {
        "1": "1 = ಮಧ್ಯದ ಸುಳಿ ಒಣಗುತ್ತಿದೆ (Deadheart)",
        "2": "2 = ಮೇಲ್ಭಾಗದಲ್ಲಿ ಬಿಳಿ ಗೆರೆಗಳು",
        "3": "3 = ಅಂಟಾದ ಜೇನುತುಪ್ಪ ಅಥವಾ ಕಪ್ಪು ಬೂಷ್ಟು",
        "4": "4 = ಎಲೆಗಳ ಮೇಲೆ ಬಿಳಿ ಉಣ್ಣೆಯಂತಹ ಮಚ್ಚೆಗಳು",
        "5": "5 = ಇವುಗಳಲ್ಲಿ ಯಾವುದೂ ಇಲ್ಲ",
    },
    "Hindi": {
        "1": "1 = बीच की गोभ सूख रही है",
        "2": "2 = ऊपरी पत्तियों पर सफेद धारियां",
        "3": "3 = चिपचिपा पदार्थ या काली फफूंद",
        "4": "4 = पत्तियों पर सफेद रुई जैसे धब्बे",
        "5": "5 = इनमें से कोई नहीं",
    },
    "Telugu": {
        "1": "1 = మధ్య మొవ్వ ఎండిపోతోంది",
        "2": "2 = పై ఆకులపై తెల్లటి చారలు",
        "3": "3 = జిగురు పదార్థం లేదా నల్ల బూజు",
        "4": "4 = ఆకులపై తెల్లటి ఉన్ని లాంటి మచ్చలు",
        "5": "5 = ఇవేవీ కావు",
    },
}

# Short SMS messages (strictly kept to top options for 2G character limit)
SMS_MESSAGES = {
    "pest": {
        "English": (
            "Crop Alert: Possible borer/pest risk in your village. Check cane leaves & reply: "
            "1 = central shoot drying, 2 = white streaks at top, 5 = none."
        ),
        "Kannada": (
            "ಬೆಳೆ ಎಚ್ಚರಿಕೆ: ಕೀಟಬಾಧೆಯ ಸಾಧ್ಯತೆ ಇದೆ. ಪರಿಶೀಲಿಸಿ ಉತ್ತರಿಸಿ: "
            "1 = ಮಧ್ಯದ ಸುಳಿ ಒಣಗುತ್ತಿದೆ, 2 = ಮೇಲ್ಭಾಗದಲ್ಲಿ ಬಿಳಿ ಗೆರೆಗಳು, 5 = ಯಾವುದೂ ಇಲ್ಲ."
        ),
        "Hindi": (
            "फसल चेतावनी: गांव में कीट का खतरा है। जांच कर जवाब दें: "
            "1 = बीच की गोभ सूख रही है, 2 = ऊपरी पत्तियों पर सफेद धारियां, 5 = कोई नहीं।"
        ),
        "Telugu": (
            "పంట హెచ్చరిక: పురుగుల బెడద అవకాశం ఉంది. పరిశీలించి పంపండి: "
            "1 = మధ్య మొవ్వ ఎండిపోతోంది, 2 = పై ఆకులపై తెల్లటి చారలు, 5 = ఏదీ లేదు."
        ),
    },
    "water": {
        "English": (
            "Crop Alert: Water stress & borer risk in your village. Check field & reply: "
            "1 = central shoot drying, 3 = sticky honeydew/black mould, 5 = none."
        ),
        "Kannada": (
            "ಬೆಳೆ ಎಚ್ಚರಿಕೆ: ನೀರಿನ ಕೊರತೆ ಮತ್ತು ಕೀಟದ ಸಾಧ್ಯತೆ. ಉತ್ತರಿಸಿ: "
            "1 = ಮಧ್ಯದ ಸುಳಿ ಒಣಗುತ್ತಿದೆ, 3 = ಅಂಟಾದ ಜೇನುತುಪ್ಪ/ಕಪ್ಪು ಬೂಷ್ಟು, 5 = ಯಾವುದೂ ಇಲ್ಲ."
        ),
        "Hindi": (
            "फसल चेतावनी: पानी की कमी और कीट का खतरा। जवाब दें: "
            "1 = बीच की गोभ सूख रही है, 3 = चिपचिपा पदार्थ/काली फफूंद, 5 = कोई नहीं।"
        ),
        "Telugu": (
            "పంట హెచ్చరిక: నీటి కొరత మరియు పురుగుల అవకాశం. పంపండి: "
            "1 = మధ్య మొవ్వ ఎండిపోతోంది, 3 = జిగురు/నల్ల బూజు, 5 = ఏదీ లేదు."
        ),
    },
}

# Full Voice Call (IVR) scripts containing all 5 symptom options
VOICE_MESSAGES = {
    "English": (
        "Namaskara. Satellite data shows crop stress in your village. Please check your sugarcane crop and press: "
        "1 for central shoot drying, 2 for white streaks at the top, 3 for sticky honeydew or black mould, "
        "4 for white woolly patches, or 5 for none of these."
    ),
    "Kannada": (
        "ನಮಸ್ಕಾರ. ಉಪಗ್ರಹ ಮಾಹಿತಿಯ ಪ್ರಕಾರ ನಿಮ್ಮ ಹಳ್ಳಿಯಲ್ಲಿ ಬೆಳೆ ಒತ್ತಡ ಕಂಡುಬಂದಿದೆ. ದಯವಿಟ್ಟು ಕಬ್ಬಿನ ಬೆಳೆಯನ್ನು ಪರಿಶೀಲಿಸಿ ಒತ್ತಿರಿ: "
        "ಮಧ್ಯದ ಸುಳಿ ಒಣಗುತ್ತಿದ್ದರೆ 1, ಮೇಲ್ಭಾಗದಲ್ಲಿ ಬಿಳಿ ಗೆರೆಗಳಿದ್ದರೆ 2, ಅಂಟಾದ ಜೇನುತುಪ್ಪ ಅಥವಾ ಕಪ್ಪು ಬೂಷ್ಟು ಇದ್ದರೆ 3, "
        "ಬಿಳಿ ಉಣ್ಣೆಯಂತಹ ಮಚ್ಚೆಗಳಿದ್ದರೆ 4, ಅಥವಾ ಇವುಗಳಲ್ಲಿ ಯಾವುದೂ ಇಲ್ಲದಿದ್ದರೆ 5 ಒತ್ತಿರಿ."
    ),
    "Hindi": (
        "नमस्कार। सैटेलाइट जानकारी के अनुसार आपके गांव में फसल पर तनाव दिखा है। कृपया गन्ने की फसल की जांच करें और दबाएं: "
        "बीच की गोभ सूख रही हो तो 1, ऊपरी पत्तियों पर सफेद धारियां हों तो 2, चिपचिपा पदार्थ या काली फफूंद हो तो 3, "
        "सफेद रुई जैसे धब्बे हों तो 4, या इनमें से कोई नहीं हो तो 5 दबाएं।"
    ),
    "Telugu": (
        "నమస్కారం. ఉపగ్రహ సమాచారం ప్రకారం మీ గ్రామంలో పంట ఒత్తిడి కనిపిస్తోంది. దయచేసి చెరకు పంటను పరిశీలించి నొక్కండి: "
        "మధ్య మొవ్వ ఎండిపోతుంటే 1, పై ఆకులపై తెల్లటి చారలు ఉంటే 2, జిగురు పదార్థం లేదా నల్ల బూజు ఉంటే 3, "
        "తెల్లటి ఉన్ని లాంటి మచ్చలు ఉంటే 4, లేదా ఇవేవీ కాకపోతే 5 నొక్కండి."
    ),
}

MESSAGES = SMS_MESSAGES

OPTION_TO_PEST = {
    "1": "Early shoot borer",
    "2": "Top shoot borer",
    "3": "Pyrilla (leafhopper)",
    "4": "Sugarcane woolly aphid",
}


# ------------------------------------------------------- candidate ranking
def get_ranked_candidates(row, votes=None):
    """Return a ranked list of candidate causes using satellite, ERA5-Land weather, and replies."""
    votes = votes or []
    ndvi_z = row.get("NDVI_z")
    ndmi_z = row.get("NDMI_z")
    rain_z = row.get("rain_mm_z")
    temp_c = row.get("temp_c")
    rh_pct = row.get("rh_pct")

    if pd.isna(ndvi_z):
        return [{
            "rank": 1,
            "name": "Insufficient satellite data",
            "symptom_match": "Option 5 (Monitor field)",
            "score": 0.0,
            "reason": "Cloud cover prevented clear satellite observations in this window.",
            "advice": "Inspect field borders manually and re-check on the next satellite pass.",
        }]

    ndmi_z = 0.0 if pd.isna(ndmi_z) else float(ndmi_z)
    rain_z = 0.0 if (rain_z is None or pd.isna(rain_z)) else float(rain_z)
    temp_c = 28.0 if (temp_c is None or pd.isna(temp_c)) else float(temp_c)
    rh_pct = 65.0 if (rh_pct is None or pd.isna(rh_pct)) else float(rh_pct)

    vuln = in_vulnerable_stage(row)
    green_drop = max(0.0, -float(ndvi_z))
    moist_drop = max(0.0, -ndmi_z)
    rain_drop = max(0.0, -rain_z)

    hot_dry = (temp_c >= 29.0 and rh_pct <= 60.0) or rain_z <= T["rain_dry"]
    humid_warm = rh_pct >= 72.0

    # 1. Early Shoot Borer (hot/dry + young crop + deadheart)
    esb_score = round(
        green_drop * 1.05
        + (0.6 if vuln else 0.0)
        + (0.45 if hot_dry else 0.0)
        + 0.6 * votes.count("1"),
        2,
    )
    esb_reason = (
        f"Greenness dropped {green_drop:.1f} SD below normal"
        + (" during vulnerable young-shoot stage" if vuln else " (outside peak shoot-borer window)")
        + (f"; warm/dry weather ({temp_c:.1f}°C, {rh_pct:.0f}% RH) favours larval survival." if hot_dry else ".")
    )

    # 2. Top Shoot Borer (older cane + white streaks / bunchy top)
    tsb_score = round(
        green_drop * 0.85
        + (0.45 if not vuln else 0.15)
        + (0.35 if humid_warm else 0.0)
        + 0.6 * votes.count("2"),
        2,
    )
    tsb_reason = (
        f"Canopy vigour drop ({green_drop:.1f} SD) with intact leaf moisture ({ndmi_z:.1f} SD) "
        f"at {temp_c:.1f}°C / {rh_pct:.0f}% RH matches upper-canopy top borer feeding."
    )

    # 3. Pyrilla (sticky honeydew / black sooty mould + humid weather)
    pyrilla_score = round(
        green_drop * 0.72
        + (0.45 if humid_warm else 0.1)
        + 0.6 * votes.count("3"),
        2,
    )
    pyrilla_reason = (
        f"Gradual chlorophyll loss without severe leaf dehydration ({ndmi_z:.1f} SD) "
        f"and {rh_pct:.0f}% relative humidity favour Pyrilla leafhoppers."
    )

    # 4. Sugarcane Woolly Aphid (white woolly patches + high humidity)
    aphid_score = round(
        green_drop * 0.70
        + (0.50 if rh_pct >= 75.0 else 0.1)
        + 0.6 * votes.count("4"),
        2,
    )
    aphid_reason = (
        f"Sustained canopy yellowing ({ndvi_z:.1f} SD) under {rh_pct:.0f}% RH matches "
        f"underside woolly aphid colonies."
    )

    # 5. Water Stress / Moisture Deficit
    water_score = round(
        moist_drop * 1.25 + green_drop * 0.55 + rain_drop * 0.4,
        2,
    )
    water_reason = (
        f"Leaf moisture anomaly is {ndmi_z:.1f} SD and rainfall anomaly is {rain_z:.1f} SD; "
        + ("canopy greenness and water content fell together." if ndmi_z < T["dry"] else "leaf water content has not dropped sharply yet.")
    )

    candidates = [
        {
            "name": "Early shoot borer",
            "symptom_match": "Option 1 (Central shoot drying)",
            "score": esb_score,
            "reason": esb_reason,
            "advice": "Pull out deadhearts, detash lower dry leaves, apply light earthing-up, and consult KVK Mandya for Trichogramma release.",
        },
        {
            "name": "Top shoot borer",
            "symptom_match": "Option 2 (White streaks at the top)",
            "score": tsb_score,
            "reason": tsb_reason,
            "advice": "Clip and destroy affected top shoots with egg masses; install pheromone traps as advised by KVK V.C. Farm.",
        },
        {
            "name": "Pyrilla (leafhopper)",
            "symptom_match": "Option 3 (Sticky honeydew / black mould)",
            "score": pyrilla_score,
            "reason": pyrilla_reason,
            "advice": "Avoid excess nitrogen fertilizer, strip lower dried leaves for airflow, and conserve Epiricania parasitoids.",
        },
        {
            "name": "Sugarcane woolly aphid",
            "symptom_match": "Option 4 (White woolly patches on leaves)",
            "score": aphid_score,
            "reason": aphid_reason,
            "advice": "Remove heavily infested lower leaves, avoid broad-spectrum sprays that kill ladybird predators, and contact KVK.",
        },
        {
            "name": "Water stress (soil moisture deficit)",
            "symptom_match": "Option 5 (Check irrigation / soil dryness)",
            "score": water_score,
            "reason": water_reason,
            "advice": "Prioritize protective irrigation and trash mulching to conserve soil moisture before assuming pest damage.",
        },
    ]

    candidates.sort(key=lambda c: c["score"], reverse=True)
    for idx, c in enumerate(candidates, start=1):
        c["rank"] = idx
    return candidates


# ---------------------------------------------------------------------- rules
def classify(row):
    """Return (status, score, why) for one village."""
    ndvi_z, ndmi_z = row.get("NDVI_z"), row.get("NDMI_z")
    rain_z = row.get("rain_mm_z")
    if pd.isna(ndvi_z):
        return "normal", 0.0, "Not enough clear satellite data in this period."
    ndmi_z = 0.0 if pd.isna(ndmi_z) else ndmi_z
    rain_z = 0.0 if (rain_z is None or pd.isna(rain_z)) else rain_z
    rain_low = rain_z <= T["rain_dry"]

    if ndvi_z < T["strong"] and ndmi_z < T["dry"]:
        extra = 0.5 if rain_low else 0.0
        return "water", abs(ndvi_z) + extra, (
            f"Crop greenness is {abs(ndvi_z):.1f} units below this village's normal and "
            f"leaf moisture is also low"
            + (", and rainfall has been below normal" if rain_low else "")
            + ", so water stress is more likely than pests."
        )

    if ndvi_z < T["strong"]:
        if in_vulnerable_stage(row):
            extra = 0.5 if rain_low else 0.0
            return "pest", abs(ndvi_z) + extra, (
                f"Crop greenness is {abs(ndvi_z):.1f} units below normal but moisture is normal, "
                f"and the crop is at the stage {PEST.lower()} attacks"
                + (", with a dry spell that favours it" if rain_low else "")
                + ", so a pest problem is possible."
            )
        return "watch", abs(ndvi_z), (
            f"Greenness is low, but the crop is past the early shoot stage, "
            f"so we are watching for top borer or sap-sucking pests."
        )

    if ndvi_z < T["weak"]:
        return "watch", abs(ndvi_z), "Slightly weaker than normal. We are watching this village."
    return "normal", 0.0, "Crop condition is within the normal range."


def build_table(df, replies):
    """Combine satellite + weather rules with 1-5 farmer symptom replies."""
    rows = []
    for _, r in df.iterrows():
        status, score, why = classify(r)
        votes = replies.get(r["name"], [])
        ranked = get_ranked_candidates(r, votes=votes)

        symptom_yes = sum(1 for v in votes if v in {"1", "2", "3", "4"})
        none_no = votes.count("5")

        adjusted = max(0.0, score + 0.5 * symptom_yes - 0.3 * none_no)
        if status in ("watch", "normal") and symptom_yes >= 1:
            status = "pest"
            confirmed = [OPTION_TO_PEST[v] for v in votes if v in OPTION_TO_PEST]
            why += f" Farmer reply confirmed symptoms ({', '.join(dict.fromkeys(confirmed))}), elevating pest risk."

        rows.append({
            "Village": r["name"],
            "Status": status,
            "Top candidate": ranked[0]["name"],
            "Risk score": round(adjusted, 2),
            "Symptom reports (1-4 / 5)": f"{symptom_yes}/{none_no}",
            "Why": why,
            "Ranked": ranked,
            "lat": r["lat"],
            "lon": r["lon"],
            "color": STATUS_COLOR[status],
        })
    return pd.DataFrame(rows)
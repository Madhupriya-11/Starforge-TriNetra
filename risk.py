"""
risk.py  -  Rules, messages and the farmer-reply feedback loop   (Person 2 owns this file)

No Streamlit code here, so it can be tested on its own.
Replace the thresholds and rules below with ones backed by your sources.
"""
import pandas as pd
CROP = "Sugarcane"
PEST = "Early shoot borer"
# ----------------------------------------------------------------- thresholds
# z-scores: how far this season is from the village's own normal (negative = weaker)
T = {
    "weak": -1.0,       # slightly weaker than normal -> watch
    "strong": -1.5,     # clearly weaker than normal -> alert
    "dry": -1.0,        # moisture clearly below normal
    "rain_dry": -1.0,   # rainfall at least 1 standard deviation below normal
    "rain_wet": 1.0,    # SOURCE: OUR choice: 1 SD above normal counts as wet.
    "temp_hot": 1.0,    # OUR choice: temperature 1 SD above this village's normal counts as hot
    "rh_high": 1.0,     # OUR choice: humidity 1 SD above normal counts as high
}
STAGE = {"min_days": 0, "max_days": 90}
# Months when young cane is exposed to early shoot borer in Mandya.
# SOURCE: UAS Bengaluru & IMD Mandya bulletins (Apr-May 2026).
# NOTE: month is only a stand-in for crop age, because our data has no sowing date.
VULNERABLE_MONTHS = {4, 5}


def in_vulnerable_stage(row):
    """True if the crop is in the stage the pest attacks."""
    age = row.get("crop_age_days")
    if age is not None and not pd.isna(age):
        return STAGE["min_days"] <= age <= STAGE["max_days"]
    start = pd.to_datetime(row.get("window_start"), errors="coerce")
    if pd.isna(start):
        return True   # cannot tell, so do not block the alert
    return start.month in VULNERABLE_MONTHS
# ------------------------------------------------------------ pest profiles
# One entry per pest. Advice stays at field checks, cultural steps and "contact your KVK".
# No pesticide names or doses. "rain": "dry" | "wet" | "any" (uses T["rain_dry"], T["rain_wet"]).
# Kannada lines are DRAFTS: the Kannada-speaking teammate must check every one.
PESTS = {
    "shoot_borer": {
        "crop": "Sugarcane",
        "name": {"English": "Early shoot borer", "Kannada": "ಕಬ್ಬಿನ ಸುಳಿ ಕೊರಕ"},
        # SOURCE: TNAU Agritech sugarcane advisory: dead heart seen in 1-3 month old crop
        "stage_days": (0, 90),
        # SOURCE: UAS Bengaluru & IMD Mandya agro-advisory bulletins, 24.04.2026 and 05.05.2026
        "months": {4, 5},                          # VERIFY March with a named source
        # SOURCE: TNAU advisory: adequate moisture lowers soil temperature and is unfavourable
        # for it. The -1.0 cutoff is OUR choice.
        "rain": "dry",
         # SOURCE: TNAU advisory: adequate moisture lowers soil temperature and is unfavourable for it,
        # so heat and dry spells raise risk. The cutoffs are OUR choice. VERIFY with mentor/KVK.
        "temp": "hot",
        "symptom": {
            "English": "The central shoot of young cane dries up (dead heart) and pulls out easily.",
            "Kannada": "ಎಳೆಯ ಕಬ್ಬಿನ ಮಧ್ಯದ ಸುಳಿ ಒಣಗಿ ಸುಲಭವಾಗಿ ಕಿತ್ತುಬರುತ್ತದೆ.",
        },
        # SOURCE: Vikaspedia sugarcane IPM (govt portal): timely irrigation, collect and destroy
        # dead hearts and egg masses, trash mulching; TNAU: avoid excess nitrogen
        "advice": {
            "English": ("Check young cane for dead hearts. Pull out and destroy affected shoots and "
                        "egg masses, keep the soil moist, and avoid too much nitrogen fertilizer. "
                        "If you see many, contact your KVK."),
            "Kannada": ("ಎಳೆಯ ಕಬ್ಬಿನಲ್ಲಿ ಒಣಗಿದ ಸುಳಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ. ಬಾಧಿತ ಸುಳಿ ಮತ್ತು ಮೊಟ್ಟೆಗಳ ಗುಂಪನ್ನು "
                        "ತೆಗೆದು ನಾಶಮಾಡಿ, ಮಣ್ಣಿನಲ್ಲಿ ತೇವಾಂಶ ಇರಲಿ, ಹೆಚ್ಚು ಸಾರಜನಕ ಗೊಬ್ಬರ ಬೇಡ. "
                        "ಹೆಚ್ಚು ಕಂಡರೆ ನಿಮ್ಮ ಕೆವಿಕೆ ಸಂಪರ್ಕಿಸಿ."),
        },
        "source": "TNAU Agritech; UAS Bengaluru & IMD Mandya bulletins (Apr-May 2026); Vikaspedia sugarcane IPM",
    },
    "pyrilla": {
        "crop": "Sugarcane",
        "name": {"English": "Pyrilla", "Kannada": "ಪೈರಿಲ್ಲಾ"},
        # SOURCE: ICAR-IISR AICRP Entomology report 2017-18 (pest calendar: pyrilla at 60-150 days
        # after planting, and in June-July). Not Mandya-specific: VERIFY with mentor or KVK Mandya.
        "stage_days": (60, 150),
        "months": {6, 7},                          # VERIFY for Mandya
    
        "rain": "any",
        # SOURCE: BigHaat blog (commercial, weak): warm, humid weather favours it. Replace with a
        # KVK/UAS source. The cutoff is OUR choice.
        "humid": "high",
        "symptom": {
            "English": ("Small yellow-brown insects on the underside of leaves, sticky honeydew, "
                        "and black sooty mould on the leaves."),
            "Kannada": ("ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಹಳದಿ-ಕಂದು ಕೀಟಗಳ ಗುಂಪು, ಎಲೆಗಳ ಮೇಲೆ ಅಂಟು ಜೇನು ಹನಿ ಮತ್ತು "
                        "ಕಪ್ಪು ಬೂಷ್ಟು."),
        },
        # SOURCE: Vikaspedia sugarcane IPM: avoid late nitrogen, collect egg masses, remove lower
        # dried leaves. Bund clearing: BigHaat blog (commercial source, replace with KVK/UAS).
        "advice": {
            "English": ("Check the underside of leaves. Remove lower dried leaves, clear grass from "
                        "field bunds, and avoid extra nitrogen fertilizer. If you see many insects, "
                        "contact your KVK."),
            "Kannada": ("ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ. ಕೆಳಗಿನ ಒಣ ಎಲೆಗಳನ್ನು ತೆಗೆಯಿರಿ, ಬದುಗಳಲ್ಲಿನ ಹುಲ್ಲು "
                        "ತೆಗೆಯಿರಿ, ಹೆಚ್ಚುವರಿ ಸಾರಜನಕ ಗೊಬ್ಬರ ಬೇಡ. ಹೆಚ್ಚು ಕೀಟ ಕಂಡರೆ ನಿಮ್ಮ ಕೆವಿಕೆ ಸಂಪರ್ಕಿಸಿ."),
        },
        "source": "ICAR-IISR AICRP 2017-18; Vikaspedia sugarcane IPM; BigHaat blog (weak source)",
    },
    "top_borer": {
        "crop": "Sugarcane",
        "name": {"English": "Top borer", "Kannada": "ತುದಿ ಕೊರಕ"},   # Kannada name: teammate to check
        # SOURCE: Scribd/Slideshare sugarcane entomology notes and a ZARS-type review: caterpillars attack
        # cane about 3 months after planting; upper limit is OUR choice. VERIFY with TNAU/UAS.
        "stage_days": (90, 365),
        # SOURCE: Just Agriculture newsletter (Jan 2023) on top borer: high infestation in
        # July-August in southern states. Not Mandya-specific: VERIFY with mentor or KVK Mandya.
        "months": {7, 8},
        # No weather link found in a source, so rainfall is not used. VERIFY.
        "rain": "any",
        "symptom": {
            "English": ("Shot holes on opened leaves, a dried central shoot (dead heart), and side "
                        "shoots giving a bunchy top."),
            "Kannada": ("ತೆರೆದ ಎಲೆಗಳಲ್ಲಿ ಗುಂಡು ಹೊಡೆದಂತೆ ರಂಧ್ರಗಳು, ಮಧ್ಯದ ಸುಳಿ ಒಣಗುವುದು ಮತ್ತು "
                        "ಮೇಲ್ತುದಿ ಗೊಂಚಲಂತೆ ಕಾಣುವುದು."),
        },
        # SOURCE: TNAU Agritech top shoot borer page: remove and destroy dead hearts, collect and
        # destroy egg masses, small earthing up with trash mulching. Just Agriculture newsletter:
        # onion/garlic/coriander intercrops reduce incidence.
        "advice": {
            "English": ("Check the top leaves for egg clusters near the midrib and for dried central "
                        "shoots. Collect and destroy egg masses, pull out and destroy dead hearts, "
                        "and do light earthing up with trash mulch. If you see many, contact your KVK."),
            "Kannada": ("ಮೇಲಿನ ಎಲೆಗಳ ಮಧ್ಯನಾಳದ ಬಳಿ ಮೊಟ್ಟೆಗಳ ಗುಂಪು ಮತ್ತು ಒಣಗಿದ ಸುಳಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ. "
                        "ಮೊಟ್ಟೆಗಳ ಗುಂಪನ್ನು ಸಂಗ್ರಹಿಸಿ ನಾಶಮಾಡಿ, ಒಣಗಿದ ಸುಳಿಗಳನ್ನು ಕಿತ್ತು ನಾಶಮಾಡಿ, "
                        "ಬುಡಕ್ಕೆ ಸ್ವಲ್ಪ ಮಣ್ಣು ಏರಿಸಿ ತರಗಿನ ಹೊದಿಕೆ ಮಾಡಿ. ಹೆಚ್ಚು ಕಂಡರೆ ನಿಮ್ಮ ಕೆವಿಕೆ "
                        "ಸಂಪರ್ಕಿಸಿ."),
        },
        "source": "TNAU Agritech top shoot borer page; Just Agriculture top borer newsletter (Jan 2023)",
    },
    "woolly_aphid": {
        "crop": "Sugarcane",
        "name": {"English": "Woolly aphid", "Kannada": "ಉಣ್ಣೆ ಹೇನು"},   # Kannada name: teammate to check
        # SOURCE: ICAR-NBAIR aphid database: in Karnataka it is found on crops of all ages almost
        # through the year, so no stage or month limit. This also means it can match in ANY month.
        "stage_days": None,
        "months": None,
        "rain": "any",
        # SOURCE: BigHaat blog (commercial, weak): dry spells with high humidity favour it.
        # Replace with a KVK/UAS source. The cutoff is OUR choice.
        "humid": "high",
        "symptom": {
            "English": ("Small insects covered in white woolly wax on the underside of leaves, sticky "
                        "honeydew, and black sooty mould."),
            "Kannada": ("ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಬಿಳಿ ಉಣ್ಣೆಯಂತಹ ಹೊದಿಕೆಯ ಸಣ್ಣ ಕೀಟಗಳು, ಅಂಟು ಜೇನು ಹನಿ ಮತ್ತು "
                        "ಕಪ್ಪು ಬೂಷ್ಟು."),
        },
        # SOURCE: TNAU Agritech sugarcane pest pages: do not use infested cane as seed, do not move
        # infested leaves between fields. Detrashing in severe cases: BigHaat blog (replace with
        # a KVK/UAS source).
        "advice": {
            "English": ("Check the underside of leaves. Do not use infested cane as seed and do not "
                        "carry infested leaves to other fields. If you see white woolly colonies, "
                        "contact your KVK."),
            "Kannada": ("ಎಲೆಗಳ ಕೆಳಭಾಗವನ್ನು ಪರಿಶೀಲಿಸಿ. ಬಾಧಿತ ಕಬ್ಬನ್ನು ಬೀಜಕ್ಕೆ ಬಳಸಬೇಡಿ ಮತ್ತು ಬಾಧಿತ ಎಲೆಗಳನ್ನು "
                        "ಬೇರೆ ಹೊಲಕ್ಕೆ ಒಯ್ಯಬೇಡಿ. ಬಿಳಿ ಉಣ್ಣೆಯಂತಹ ಗುಂಪುಗಳು ಕಂಡರೆ ನಿಮ್ಮ ಕೆವಿಕೆ ಸಂಪರ್ಕಿಸಿ."),
        },
        "source": "ICAR-NBAIR aphid database; TNAU Agritech sugarcane pest pages; BigHaat blog (weak source)",
    },
}


def stage_ok(row, p):
    """True if the crop is in this pest's stage window (crop age if known, else month)."""
    age = row.get("crop_age_days")
    if age is not None and not pd.isna(age) and p.get("stage_days"):
        return p["stage_days"][0] <= age <= p["stage_days"][1]
    start = pd.to_datetime(row.get("window_start"), errors="coerce")
    if pd.isna(start) or not p.get("months"):
        return True   # cannot tell, so do not block the alert
    return start.month in p["months"]


def _z(row, col):
    """Value of a z-score column, or None if missing."""
    v = row.get(col)
    return None if (v is None or pd.isna(v)) else v


def weather_match(row, p):
    """True if at least one weather condition listed for this pest is met.
    Missing data counts as 'not met', so a gap in the data never creates an alert."""
    rz, tz, hz = _z(row, "rain_mm_z"), _z(row, "temp_c_z"), _z(row, "rh_pct_z")
    checks = []
    if p.get("rain") == "dry":
        checks.append(rz is not None and rz <= T["rain_dry"])
    if p.get("rain") == "wet":
        checks.append(rz is not None and rz >= T["rain_wet"])
    if p.get("temp") == "hot":
        checks.append(tz is not None and tz >= T["temp_hot"])
    if p.get("humid") == "high":
        checks.append(hz is not None and hz >= T["rh_high"])
    return any(checks)


def matching_pests(row):
    """(weather_matches, pest_id) for pests whose stage window is open; weather matches first."""
    hits = [(weather_match(row, p), pid) for pid, p in PESTS.items()
            if p["crop"] == CROP and stage_ok(row, p)]
    return sorted(hits, key=lambda h: not h[0])


def pest_message(pest_id, language="English"):
    """Symptom + first-step advice for one pest, ready to show or send."""
    p = PESTS[pest_id]
    return f"{p['name'][language]}: {p['symptom'][language]} {p['advice'][language]}"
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
    """Return (status, score, why) for one village."""
    ndvi_z, ndmi_z = row.get("NDVI_z"), row.get("NDMI_z")
    rain_z = row.get("rain_mm_z")
    if pd.isna(ndvi_z):
        return "normal", 0.0, "Not enough clear satellite data in this period."
    ndmi_z = 0.0 if pd.isna(ndmi_z) else ndmi_z
    rain_z = 0.0 if (rain_z is None or pd.isna(rain_z)) else rain_z
    rain_low = rain_z <= T["rain_dry"]

    # Rule 1: low greenness + low leaf moisture -> water stress (any crop stage).
    # Rainfall below normal makes this more likely, so it raises the score.
    if ndvi_z < T["strong"] and ndmi_z < T["dry"]:
        extra = 0.5 if rain_low else 0.0
        return "water", abs(ndvi_z) + extra, (
            f"Crop greenness is {abs(ndvi_z):.1f} units below this village's normal and "
            f"leaf moisture is also low"
            + (", and rainfall has been below normal" if rain_low else "")
            + ", so water stress is more likely than pests.")

    # Rule 2: low greenness but moisture normal -> possible pest, ONLY if a pest in PESTS
    # has its stage window open. Pest details and sources are in the PESTS table.
    if ndvi_z < T["strong"]:
        hits = matching_pests(row)
        if hits:
            weather_match, pid = hits[0]
            p = PESTS[pid]
            extra = 0.5 if weather_match else 0.0
            return "pest", abs(ndvi_z) + extra, (
                f"Crop greenness is {abs(ndvi_z):.1f} units below normal but moisture is normal, "
                f"and the crop is at the stage {p['name']['English'].lower()} attacks"
                + (", with weather that favours it" if weather_match else "")
                + ", so a pest problem is possible.")
        return "watch", abs(ndvi_z), (
            "Greenness is low, but the crop is outside the stage our listed pests attack, "
            "so we are only watching this village.")

    # Rule 3: slightly weaker than normal -> watch.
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
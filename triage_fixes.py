"""
triage_fixes.py - one place for status, evidence text, reply options and SMS.

Keeps YOUR existing scoring. Everything the screen shows comes from the same
decision, so status, map colour, table, SMS, voice text and buttons never disagree.
"""
import math

# ------------------------------------------------------------------ settings
ALERT_T = 2.0      # top score at or above this -> alert (pest or water)
WATCH_T = 1.0      # top score at or above this -> watch (no SMS)

COL = {             # matched to pipeline.py / village_latest.csv
    "ndvi": "NDVI_z",
    "ndmi": "NDMI_z",
    "rain": "rain_mm_z",
    "temp": "temp_c",
    "hum": "rh_pct",
    "rain_date": "rain_date",
}

# ONE numbering used by candidates, SMS, voice and buttons
OPTIONS = {"esb": 1, "tsb": 2, "pyrilla": 3, "woolly": 4, "water": 5}
NONE_OPTION = 0      # 0 = none of these
KEY_FROM_OPTION = {v: k for k, v in OPTIONS.items()}

NAME_EN = {
    "esb": "Early shoot borer",
    "tsb": "Top shoot borer",
    "pyrilla": "Pyrilla",
    "woolly": "Woolly aphid",
    "water": "Water stress (soil moisture deficit)",
}

SYMPTOM = {
    "esb": {
        "en": "central shoot drying (dead heart)",
        "kn": "ಮಧ್ಯದ ಸುಳಿ ಒಣಗುತ್ತಿದೆ",
        "hi": "बीच की गोभ सूख रही है",
        "te": "మధ్య మొవ్వ ఎండిపోతోంది",
    },
    "tsb": {
        "en": "white streaks on leaves at the top",
        "kn": "ಮೇಲ್ಭಾಗದಲ್ಲಿ ಬಿಳಿ ಗೆರೆಗಳು",
        "hi": "ऊपरी पत्तियों पर सफेद धारियां",
        "te": "పై ఆకులపై తెల్లటి చారలు",
    },
    "pyrilla": {
        "en": "sticky honeydew or black sooty mould",
        "kn": "ಅಂಟಾದ ಜೇನುತುಪ್ಪ ಅಥವಾ ಕಪ್ಪು ಬೂಷ್ಟ",
        "hi": "चिपचिपा पदार्थ या काली फफूंद",
        "te": "జిగురు పదార్థం లేదా నల్ల బూజు",
    },
    "woolly": {
        "en": "white woolly patches under leaves",
        "kn": "ಎಲೆಗಳ ಕೆಳಭಾಗದಲ್ಲಿ ಬಿಳಿ ಉಣ್ಣೆಯಂತಹ ಮಚ್ಚೆಗಳು",
        "hi": "पत्तियों के नीचे सफेद रुई जैसे धब्बे",
        "te": "ఆకుల కింది భాగంలో తెల్లటి ఉన్ని లాంటి మచ్చలు",
    },
    "water": {
        "en": "field is dry",
        "kn": "ಹೊಲ ಒಣಗಿದೆ",
        "hi": "खेत सूखा है",
        "te": "పొలం ఎండిపోయింది",
    },
}

NONE_TEXT = {
    "en": "none of these",
    "kn": "ಯಾವುದೂ ಇಲ್ಲ",
    "hi": "इनमें से कोई नहीं",
    "te": "ఇవేవీ కావు",
}

HEADER = {
    "pest": {
        "en": "Crop alert: possible pest risk. Please check and reply:",
        "kn": "ಬೆಳೆ ಎಚ್ಚರಿಕೆ: ಕೀಟಬಾಧೆಯ ಸಾಧ್ಯತೆ ಇದೆ. ಪರಿಶೀಲಿಸಿ ಉತ್ತರಿಸಿ:",
        "hi": "फसल चेतावनी: कीट का खतरा हो सकता है। जांच कर जवाब दें:",
        "te": "పంట హెచ్చరిక: పురుగుల బెడద అవకాశం ఉంది. పరిశీలించి పంపండి:",
    },
    "water": {
        "en": "Crop alert: signs of water stress. Please check soil moisture and reply:",
        "kn": "ಬೆಳೆ ಎಚ್ಚರಿಕೆ: ನೀರಿನ ಕೊರತೆಯ ಲಕ್ಷಣಗಳಿವೆ. ಮಣ್ಣಿನ ತೇವಾಂಶ ಪರಿಶೀಲಿಸಿ ಉತ್ತರಿಸಿ:",
        "hi": "फसल चेतावनी: पानी की कमी के लक्षण हैं। मिट्टी की नमी जांच कर जवाब दें:",
        "te": "పంట హెచ్చరిక: నీటి కొరత లక్షణాలు ఉన్నాయి. నేల తేమ పరిశీలించి పంపండి:",
    },
}

FAVOURED_BY = {
    "esb": "hot, dry conditions and a young crop",
    "tsb": "humid, rainy conditions",
    "pyrilla": "warm, humid conditions",
    "woolly": "humid, cloudy conditions",
}


# ------------------------------------------------------------------- helpers
def _num(row, name):
    col_name = COL[name]
    v = row.get(col_name) if hasattr(row, "get") else None
    if v is None and name == "hum" and hasattr(row, "get"):
        v = row.get("humidity_pct")
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    return None if math.isnan(v) else v


def _sd(v):
    return "n/a" if v is None else f"{v:+.1f} SD"


# ------------------------------------------------------------ evidence text
def evidence(key, row):
    """Sentence built from the village's real numbers, so it cannot contradict them."""
    ndvi, ndmi, rain = _num(row, "ndvi"), _num(row, "ndmi"), _num(row, "rain")
    temp, hum = _num(row, "temp"), _num(row, "hum")
    when = row.get(COL["rain_date"]) if hasattr(row, "get") else None
    if when is not None and str(when) in ("", "nan", "NaT", "None"):
        when = None

    if key == "water":
        green = (
            "greenness is still normal, so this is an early signal"
            if ndvi is not None and ndvi > -1.0
            else "greenness is also below normal"
        )
        rain_txt = (
            f"rainfall anomaly {_sd(rain)}" + (f" (as of {when})" if when else " (latest CHIRPS window)")
            if rain is not None
            else "dry season / rainfall anomaly not meaningful for this window"
        )
        return f"Leaf moisture anomaly is {_sd(ndmi)} and {rain_txt}; {green} ({_sd(ndvi)})."

    weather = []
    if temp is not None:
        weather.append(f"temperature {temp:.1f} C")
    if hum is not None:
        weather.append(f"humidity {hum:.0f}%")
    weather_txt = ", ".join(weather) if weather else "weather data not available"
    return (
        f"Greenness anomaly is {_sd(ndvi)}; {weather_txt}. "
        f"This pest is favoured by {FAVOURED_BY.get(key, 'specific weather')}."
    )


# ----------------------------------------------------------------- decision
def decide(candidates, row):
    """One decision per village. Everything on screen reads from this."""
    ranked = sorted(candidates, key=lambda c: c["score"], reverse=True)
    top = ranked[0] if ranked else None
    ndvi = _num(row, "ndvi")

    if top is None or top["score"] < WATCH_T:
        status, top_text = "normal", "None above threshold"
    elif top["score"] < ALERT_T:
        status, top_text = "watch", f"Watch: {NAME_EN[top['key']]}"
    else:
        status = "water" if top["key"] == "water" else "pest"
        top_text = NAME_EN[top["key"]]

    early = bool(status == "water" and ndvi is not None and ndvi > -1.0)
    label = {
        "normal": "Normal",
        "watch": "Watch",
        "pest": "Possible pest risk",
        "water": "Water stress likely",
    }[status]
    if early:
        label += " (early signal)"
    return {
        "status": status,
        "label": label,
        "top": top,
        "ranked": ranked,
        "top_text": top_text,
        "early_signal": early,
        "send_alert": status in ("pest", "water"),
    }


# ------------------------------------------------------- menu, SMS, buttons
def menu_for(decision):
    """The reply options for this village. Use the SAME list for SMS and buttons."""
    if not decision["send_alert"]:
        return []
    if decision["status"] == "water":
        return [OPTIONS["water"], NONE_OPTION]
    pests = [c["key"] for c in decision["ranked"] if c["key"] != "water"][:2]
    return [OPTIONS[k] for k in pests] + [NONE_OPTION]


def option_text(option, lang="kn"):
    if option == NONE_OPTION:
        return NONE_TEXT[lang]
    return SYMPTOM[KEY_FROM_OPTION[option]][lang]


def build_sms(decision, lang="kn"):
    """SMS from the top candidate. Returns None when no alert should be sent."""
    if not decision["send_alert"]:
        return None
    kind = "water" if decision["status"] == "water" else "pest"
    parts = [f"{o} = {option_text(o, lang)}" for o in menu_for(decision)]
    return HEADER[kind][lang] + " " + ", ".join(parts) + "."


def build_voice_text(decision, lang="kn"):
    """Full menu for the voice call (all options for the alert type)."""
    if not decision["send_alert"]:
        return None
    kind = "water" if decision["status"] == "water" else "pest"
    if kind == "water":
        opts = [OPTIONS["water"], NONE_OPTION]
    else:
        opts = [OPTIONS[k] for k in ("esb", "tsb", "pyrilla", "woolly")] + [NONE_OPTION]
    return HEADER[kind][lang] + " " + ", ".join(f"{o} = {option_text(o, lang)}" for o in opts) + "."


def apply_reply(scores, option):
    """Feedback loop: a symptom option raises that candidate; 'none' lowers all slightly."""
    out = dict(scores)
    if option == NONE_OPTION:
        return {k: max(0.0, v - 0.3) for k, v in out.items()}
    key = KEY_FROM_OPTION.get(option)
    if key:
        out[key] = out.get(key, 0.0) + 0.5
    return out


# -------------------------------------------------------------------- chart
def anomaly_chart(df, date_col, series, clip=3.0):
    """Line chart with a legend and a -1 threshold line."""
    import altair as alt

    plot_df = df.copy()
    plot_df[date_col] = plot_df[date_col].astype(str).str[:10]
    long = plot_df[[date_col] + list(series)].melt(date_col, var_name="metric", value_name="z")
    long["metric"] = long["metric"].map(series)
    long["z"] = long["z"].clip(-clip, clip)
    line = (
        alt.Chart(long)
        .mark_line(point=True)
        .encode(
            x=alt.X(f"{date_col}:N", title="Window start"),
            y=alt.Y(
                "z:Q",
                scale=alt.Scale(domain=[-clip - 0.2, clip + 0.2]),
                title="Anomaly (SD from normal)",
            ),
            color=alt.Color("metric:N", title=None),
        )
    )
    rule = alt.Chart(long.iloc[:1].assign(y=-1.0)).mark_rule(strokeDash=[4, 4]).encode(y="y:Q")
    return line + rule
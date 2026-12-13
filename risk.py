"""
risk.py  -  Candidate scoring & village table powered by triage_fixes.py
"""
import pandas as pd

from triage_fixes import (
    ALERT_T,
    KEY_FROM_OPTION,
    NAME_EN,
    NONE_OPTION,
    WATCH_T,
    apply_reply,
    decide,
    evidence,
)

STAGE = {"min_days": 0, "max_days": 90}
VULNERABLE_MONTHS = {4, 5}

STATUS_COLOR = {
    "pest": "#d62728",
    "water": "#ff7f0e",
    "watch": "#e6c200",
    "normal": "#2ca02c",
}

ADVICE = {
    "esb": "Pull out deadhearts, detash lower dry leaves, apply light earthing-up, and consult KVK Mandya for Trichogramma release.",
    "tsb": "Clip and destroy affected top shoots with egg masses; install pheromone traps as advised by KVK V.C. Farm.",
    "pyrilla": "Avoid excess nitrogen fertilizer, strip lower dried leaves for airflow, and conserve Epiricania parasitoids.",
    "woolly": "Remove heavily infested lower leaves, avoid broad-spectrum sprays that kill ladybird predators, and contact KVK.",
    "water": "Prioritize protective irrigation if water is available and apply trash mulching to conserve soil moisture before assuming pest damage.",
}


def in_vulnerable_stage(row):
    """True if the crop is in the young tillering stage early shoot borer attacks."""
    age = row.get("crop_age_days")
    if age is not None and not pd.isna(age):
        return STAGE["min_days"] <= age <= STAGE["max_days"]
    start = pd.to_datetime(row.get("window_start"), errors="coerce")
    if pd.isna(start):
        return True
    return start.month in VULNERABLE_MONTHS


def score_candidates(row, votes=None):
    """Compute base scores for all 5 candidates and apply farmer reply adjustments."""
    votes = votes or []
    ndvi_z = row.get("NDVI_z")
    ndmi_z = row.get("NDMI_z")
    rain_z = row.get("rain_mm_z")
    temp_c = row.get("temp_c")
    rh_pct = row.get("rh_pct") if "rh_pct" in row else row.get("humidity_pct")

    if pd.isna(ndvi_z):
        scores = {"esb": 0.0, "tsb": 0.0, "pyrilla": 0.0, "woolly": 0.0, "water": 0.0}
    else:
        ndmi_z = 0.0 if pd.isna(ndmi_z) else float(ndmi_z)
        rain_z = 0.0 if (rain_z is None or pd.isna(rain_z)) else float(rain_z)
        temp_c = 28.0 if (temp_c is None or pd.isna(temp_c)) else float(temp_c)
        rh_pct = 65.0 if (rh_pct is None or pd.isna(rh_pct)) else float(rh_pct)

        vuln = in_vulnerable_stage(row)
        green_drop = max(0.0, -float(ndvi_z))
        moist_drop = max(0.0, -ndmi_z)
        rain_drop = max(0.0, -rain_z)

        hot_dry = (temp_c >= 29.0 and rh_pct <= 60.0) or rain_z <= -1.0
        humid_warm = rh_pct >= 72.0

        scores = {
            "esb": round(green_drop * 1.05 + (0.6 if vuln else 0.0) + (0.45 if hot_dry else 0.0), 2),
            "tsb": round(green_drop * 0.85 + (0.45 if not vuln else 0.15) + (0.35 if humid_warm else 0.0), 2),
            "pyrilla": round(green_drop * 0.72 + (0.45 if humid_warm else 0.1), 2),
            "woolly": round(green_drop * 0.70 + (0.50 if rh_pct >= 75.0 else 0.1), 2),
            "water": round(moist_drop * 1.25 + green_drop * 0.55 + rain_drop * 0.4, 2),
        }

    for opt in votes:
        scores = apply_reply(scores, int(opt))

    candidates = []
    for key, sc in scores.items():
        candidates.append({
            "key": key,
            "name": NAME_EN[key],
            "score": round(sc, 2),
            "evidence": evidence(key, row),
            "advice": ADVICE[key],
        })
    return candidates


def build_table(df, replies):
    """Build unified village decision table so map, alerts, SMS, voice and buttons match."""
    rows = []
    for _, r in df.iterrows():
        votes = [int(v) for v in replies.get(r["name"], [])]
        candidates = score_candidates(r, votes=votes)
        decision = decide(candidates, r)

        top = decision["top"]
        top_score = round(top["score"], 2) if top else 0.0
        top_ev = evidence(top["key"], r) if top else "Not enough clear satellite data in this period."

        symptom_yes = sum(1 for v in votes if v != NONE_OPTION)
        none_no = votes.count(NONE_OPTION)

        rows.append({
            "Village": r["name"],
            "Status": decision["status"],
            "Status label": decision["label"],
            "Top candidate": decision["top_text"],
            "Risk score": top_score,
            "Replies (1-5 / 0)": f"{symptom_yes}/{none_no}",
            "Why": top_ev,
            "Decision": decision,
            "lat": r["lat"],
            "lon": r["lon"],
            "color": STATUS_COLOR[decision["status"]],
        })
    return pd.DataFrame(rows)
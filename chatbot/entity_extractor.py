import re
from datetime import date, datetime, timedelta

try:
    import spacy
    try:
        NLP = spacy.load("en_core_web_sm")
    except OSError:
        NLP = spacy.blank("en")
except Exception:
    NLP = None

def extract_entities(text):
    result = {}
    raw = text.strip()
    if NLP:
        doc = NLP(raw)
        for ent in doc.ents:
            if ent.label_ == "PERSON":
                result.setdefault("person", ent.text)
            elif ent.label_ == "DATE":
                result.setdefault("date_text", ent.text)
            elif ent.label_ == "TIME":
                result.setdefault("time_text", ent.text)
    # Lightweight patterns make the demo work even without the spaCy model.
    phone = re.search(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{9}(?!\d)", raw)
    if phone:
        result["contact"] = re.sub(r"\D", "", phone.group())
        if len(result["contact"]) == 12 and result["contact"].startswith("91"):
            result["contact"] = result["contact"][2:]
    time_match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)\b", raw, re.I)
    if time_match:
        hour = int(time_match.group(1))
        minute = int(time_match.group(2) or 0)
        suffix = time_match.group(3).lower()
        if 1 <= hour <= 12 and minute < 60:
            hour = hour % 12 + (12 if suffix == "pm" else 0)
            result["time"] = f"{hour:02d}:{minute:02d}"
    iso = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", raw)
    if iso:
        result["date"] = iso.group(1)
    else:
        low = raw.lower()
        target = None
        if "today" in low: target = date.today()
        elif "tomorrow" in low: target = date.today() + timedelta(days=1)
        if target:
            result["date"] = target.isoformat()
    return result

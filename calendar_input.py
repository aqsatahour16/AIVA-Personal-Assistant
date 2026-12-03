"""Conservative parsing for explicit calendar commands, not authorization."""
import re
from datetime import date, datetime, timedelta

MONTH = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DAY = r"\d{1,2}(?:st|nd|rd|th)?"
DATE = rf"(?:today|tomorrow|yesterday|\d{{4}}-\d{{2}}-\d{{2}}|{MONTH}\s+{DAY}(?:,?\s+\d{{4}})?|(?:the\s+)?{DAY}\s+(?:of\s+)?{MONTH}(?:,?\s+\d{{4}})?)"
CLOCK = r"(?:\d{1,2}(?::\d{2})?\s*[ap]\.?\s*m\.?|\d{1,2}:\d{2}|noon|midnight)"


def clean(text):
    text = text.strip().replace("’", "'").replace("–", "-").replace("—", "-")
    text = re.sub(r"^(?:(?:hi|hey)\s+)?(?:aiva|ayva|eva)[,\s]+", "", text, flags=re.I)
    text = re.sub(r"^(?:(?:can|could|would) you\s+)?(?:please\s+)?", "", text, flags=re.I)
    return text.strip().rstrip("?.!").strip()


def parse_date(value, today=None):
    today = today or date.today()
    value = value.strip().lower().rstrip(",. ")
    value = re.sub(r"(?<=\d)(st|nd|rd|th)\b", "", value)
    value = re.sub(r"\s+of\s+", " ", value).removeprefix("the ")
    value = " ".join(value.replace(",", " ").split())
    offsets = {"today": 0, "tomorrow": 1, "yesterday": -1}
    if value in offsets:
        return (today + timedelta(days=offsets[value])).isoformat()
    for fmt in ("%Y-%m-%d", "%B %d %Y", "%d %B %Y", "%b %d %Y", "%d %b %Y"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            pass
    for fmt in ("%B %d", "%d %B", "%b %d", "%d %b"):
        try:
            return datetime.strptime(f"{value} {today.year}", fmt+" %Y").date().isoformat()
        except ValueError:
            pass
    raise ValueError("Please specify a valid date.")


def parse_clock(value):
    value = value.strip().upper().replace(".", "")
    value = re.sub(r"\s+", " ", value)
    value = re.sub(r"([AP])\s+M$", r"\1M", value)
    value = re.sub(r"(?<=\d)(AM|PM)$", r" \1", value)
    if value == "NOON": return "12:00"
    if value == "MIDNIGHT": return "00:00"
    for fmt in ("%I:%M %p", "%I %p", "%H:%M"):
        try: return datetime.strptime(value, fmt).strftime("%H:%M")
        except ValueError: pass
    raise ValueError("Please include AM or PM.")


def extract_date(text):
    match = re.search(rf"\b({DATE})\b", text, re.I)
    if not match: return None
    try: return parse_date(match.group(1))
    except ValueError: return None


def event_draft(text):
    """Return only user-provided fields for an explicit new calendar event."""
    text = clean(text)
    match = re.fullmatch(rf"(?:add|create|schedule)\s+(?:(?:a|an|my|the)\s+)?(.+?)(?:\s+(?:to|in|into)\s+(?:my\s+)?(?:schedule|calendar|planner))?(?:\s+on)?\s+({DATE})\s*,?\s*(?:(?:from|at)\s+({CLOCK})(?:\s*(?:to|until|through|-)\s*({CLOCK}))?)?(?:\s+(?:to|in|into)\s+(?:my\s+)?(?:schedule|calendar|planner))?", text, re.I)
    if not match:
        # An explicitly identified new calendar item may be missing its date.
        missing_date = re.fullmatch(r"(?:add|create|schedule)\s+(?:(?:a|an|my|the)\s+)?(.+?)(?:\s+(?:to|in|into)\s+(?:my\s+)?(?:schedule|calendar|planner))", text, re.I)
        if missing_date and not re.search(r"\b(?:task|expense|reminder|today|tomorrow|yesterday|from|at)\b", missing_date[1], re.I):
            title = missing_date[1].strip()
            if 0 < len(title) <= 120:
                return {"title": title, "date": None, "start": None, "end": None}
        return None
    title, day, start, end = match.groups()
    if re.match(r"(?:task\b|expense\b|reminder\b)", title, re.I): return None
    title = re.sub(r"^(?:(?:academic|work|personal|fitness|social|travel)\s+)?event\s+(?:titled|called|named)\s+", "", title, flags=re.I).strip()
    if not title or len(title)>120: raise ValueError("Please provide a short event title.")
    return {"title":title, "date":parse_date(day), "start":parse_clock(start) if start else None, "end":parse_clock(end) if end else None}


def revise_draft(draft, text):
    """Accept only explicit times/dates in a follow-up; never guess or approve."""
    text = clean(text)
    if re.fullmatch(r"(?:no|cancel|never mind|forget it|don't add it)", text, re.I): return None
    pair = re.fullmatch(rf"(?:(?:change|move|make|set)\s+(?:it|the time|the slot)\s+(?:to|from)\s+|(?:you can do it|do it|it will be|start time will be|start time is)\s+(?:from\s+)?|from\s+)?({CLOCK})\s*(?:to|until|and(?:\s+(?:end\s+)?time\s+(?:is|will be))?|-)\s*({CLOCK})", text, re.I)
    if not pair:
        pair = re.fullmatch(rf"(?:i want to (?:change|move|set) .{{1,80}}?(?:to|is)|(?:change|move|set) .{{1,80}}? to)\s+({CLOCK})\s*(?:to|until|-)\s*({CLOCK})", text, re.I)
    if pair:
        return {**draft,"start":parse_clock(pair[1]),"end":parse_clock(pair[2])}
    single = re.fullmatch(rf"(?:(?:end(?:s| time)?\s*(?:at|is|will be)?|until|to|at)\s+)?({CLOCK})", text, re.I)
    if single:
        field = "end" if re.match(r"(?:end|until|to)\b", text, re.I) else ("start" if not draft.get("start") else "end")
        return {**draft,field:parse_clock(single[1])}
    day = re.fullmatch(rf"(?:on\s+|make it\s+|change it to\s+)?({DATE})",text,re.I)
    if day: return {**draft,"date":parse_date(day[1])}
    return None


def event_command(draft):
    return f"Add {draft['title']} on {draft['date']} from {draft['start']} to {draft['end']}"


def classify_event(title):
    """Classify common calendar titles so planners show the saved event."""
    for category, pattern in (
        ("academic", r"\b(exam|final|midterm|class|lecture|study|assignment|quiz|lab)\b"),
        ("work", r"\b(work shift|shift|work meeting)\b"),
        ("fitness", r"\b(gym|workout|fitness|exercise)\b"),
        ("travel", r"\b(flight|vacation|trip departure)\b"),
        ("social", r"\b(dinner|party|friends|brunch)\b"),
    ):
        if re.search(pattern, title, re.I): return category
    return "personal"

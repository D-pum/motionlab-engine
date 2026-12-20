"""English spoken-text normalizer for MotionLab narration.

Keeps voice_cues.json and captions in clean written notation (numerals, dates,
currencies, symbols, and acronyms like ``₹75,000``, ``May 11, 1998``, ``36–48%``,
``999``, ``APR``), while normalizing them into natural spoken English at TTS time.
"""
from __future__ import annotations

import re

ONES = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen",
)
TENS = (
    "", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety",
)
ORDINAL_EXACT = {
    0: "zeroth", 1: "first", 2: "second", 3: "third", 4: "fourth", 5: "fifth",
    6: "sixth", 7: "seventh", 8: "eighth", 9: "ninth", 10: "tenth",
    11: "eleventh", 12: "twelfth", 13: "thirteenth", 14: "fourteenth",
    15: "fifteenth", 16: "sixteenth", 17: "seventeenth", 18: "eighteenth",
    19: "nineteenth", 20: "twentieth", 30: "thirtieth", 40: "fortieth",
    50: "fiftieth", 60: "sixtieth", 70: "seventieth", 80: "eightieth", 90: "ninetieth",
}
SCALES = (
    (10**12, "trillion"),
    (10**9, "billion"),
    (10**6, "million"),
    (10**3, "thousand"),
)
MONTHS = {
    "jan": "January", "january": "January",
    "feb": "February", "february": "February",
    "mar": "March", "march": "March",
    "apr": "April", "april": "April",
    "may": "May",
    "jun": "June", "june": "June",
    "jul": "July", "july": "July",
    "aug": "August", "august": "August",
    "sep": "September", "sept": "September", "september": "September",
    "oct": "October", "october": "October",
    "nov": "November", "november": "November",
    "dec": "December", "december": "December",
}
MONTH_NUMS = {
    1: "January", 2: "February", 3: "March", 4: "April", 5: "May", 6: "June",
    7: "July", 8: "August", 9: "September", 10: "October", 11: "November", 12: "December",
}
SCALE_WORDS = {
    "k": "thousand",
    "m": "million",
    "mn": "million",
    "b": "billion",
    "bn": "billion",
    "t": "trillion",
    "tn": "trillion",
    "l": "lakh",
    "cr": "crore",
}
QUANTITY_UNITS = {
    "dollar", "dollars", "rupee", "rupees", "pound", "pounds", "euro", "euros",
    "percent", "year", "years", "month", "months", "day", "days", "hour", "hours",
    "minute", "minutes", "second", "seconds", "troop", "troops", "soldier", "soldiers",
    "men", "people", "card", "cards", "seat", "seats", "beat", "beats", "mile", "miles",
    "km", "kg", "meter", "meters", "metre", "metres", "pixel", "pixels", "times",
    "thousand", "million", "billion", "trillion", "crore", "lakh", "ships", "vessels",
    "tons", "feet", "inches", "acres", "units", "shares", "votes", "pages", "lines",
    "points", "cases", "patients", "students", "workers", "users", "flyers", "passengers",
}
INITIALISMS = {
    "AI", "API", "APR", "ATM", "BCE", "BC", "AD", "CE", "CEO", "CFO", "COO", "CTO",
    "CFPB", "CPU", "DIY", "EMI", "ETF", "EU", "FBI", "FDA", "GDP", "GPU", "GST",
    "HDFC", "ICICI", "ID", "INR", "IPO", "IRS", "IT", "KYC", "MITC", "MP4", "NBFC",
    "NFC", "ONNX", "OTP", "POS", "PSU", "RBI", "ROI", "SBI", "SEC", "SMS", "SOP",
    "TDS", "TV", "UBS", "UK", "UPI", "URL", "USA", "US", "USB", "USD", "VIP", "VO",
}

_MONTH_ALT = "|".join(sorted(MONTHS, key=len, reverse=True))


def int_to_words(n: int) -> str:
    """Convert an integer to natural spoken English cardinal words."""
    if n < 0:
        return "minus " + int_to_words(-n)
    if n < 20:
        return ONES[n]
    if n < 100:
        tens, rem = divmod(n, 10)
        return TENS[tens] if rem == 0 else f"{TENS[tens]}-{ONES[rem]}"
    if n < 1000:
        hundreds, rem = divmod(n, 100)
        head = f"{ONES[hundreds]} hundred"
        return head if rem == 0 else f"{head} {int_to_words(rem)}"
    parts = []
    rem = n
    for value, name in SCALES:
        if rem >= value:
            chunk, rem = divmod(rem, value)
            parts.append(f"{int_to_words(chunk)} {name}")
    if rem:
        parts.append(int_to_words(rem))
    return " ".join(parts)


def ordinal_to_words(n: int) -> str:
    """Convert a positive integer to spoken English ordinal words."""
    if n in ORDINAL_EXACT:
        return ORDINAL_EXACT[n]
    if n < 100:
        tens, rem = divmod(n, 10)
        return f"{TENS[tens]}-{ORDINAL_EXACT[rem]}"
    if n % 100 in ORDINAL_EXACT:
        head = int_to_words(n - (n % 100))
        return f"{head} {ORDINAL_EXACT[n % 100]}"
    base = int_to_words(n)
    if base.endswith("y"):
        return base[:-1] + "ieth"
    return base + "th"


def year_to_words(year: int) -> str:
    """Speak a 4-digit calendar year naturally (1998 -> nineteen ninety-eight)."""
    if year == 2000:
        return "two thousand"
    if 2001 <= year <= 2009:
        return f"two thousand {ONES[year - 2000]}"
    if year % 100 == 0 and 1100 <= year <= 2900:
        return f"{int_to_words(year // 100)} hundred"
    if 1000 <= year <= 2999:
        hi, lo = divmod(year, 100)
        hi_words = int_to_words(hi)
        if lo < 10:
            return f"{hi_words} oh-{ONES[lo]}"
        return f"{hi_words} {int_to_words(lo)}"
    return int_to_words(year)


def decade_to_words(year: int) -> str:
    """Speak a decade such as 1990s -> nineteen nineties."""
    if year == 2000:
        return "two thousands"
    hi, lo = divmod(year, 100)
    if lo == 0:
        return f"{int_to_words(hi)} hundreds"
    tens_word = {
        10: "tens", 20: "twenties", 30: "thirties", 40: "forties", 50: "fifties",
        60: "sixties", 70: "seventies", 80: "eighties", 90: "nineties",
    }.get(lo, int_to_words(lo) + "s")
    return f"{int_to_words(hi)} {tens_word}"


def number_token_to_words(token: str) -> str:
    """Convert an integer or decimal token (with optional commas) to words."""
    clean = token.replace(",", "")
    if "." in clean:
        whole_str, frac_str = clean.split(".", 1)
        whole_word = int_to_words(int(whole_str)) if whole_str else "zero"
        if not frac_str:
            return whole_word
        frac_words = " ".join(ONES[int(ch)] for ch in frac_str if ch.isdigit())
        return f"{whole_word} point {frac_words}".strip()
    return int_to_words(int(clean))


def _currency_phrase(num_str: str, scale_tok: str | None, singular: str, plural: str, minor: str | None = None) -> str:
    clean = num_str.replace(",", "")
    if not scale_tok and minor and clean.startswith(("0.", ".")):
        frac = clean.split(".", 1)[1]
        if len(frac) == 2 and frac.isdigit():
            cents = int(frac)
            unit = minor[:-1] if cents == 1 and minor.endswith("s") else minor
            return f"{int_to_words(cents)} {unit}"
    val_words = number_token_to_words(clean)
    if scale_tok:
        scale_word = SCALE_WORDS.get(scale_tok.lower(), scale_tok.lower())
        return f"{val_words} {scale_word} {plural}"
    try:
        is_one = float(clean) == 1.0
    except ValueError:
        is_one = False
    return f"{val_words} {singular if is_one else plural}"


def normalize_for_tts(text: str) -> str:
    """Normalize written English (numerals, dates, currency, acronyms) for TTS pronunciation."""
    s = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"\s*—\s*", ", ", s)
    s = re.sub(r"\s+--\s+", ", ", s)

    # 1. ISO dates: YYYY-MM-DD
    def _iso_date(m: re.Match[str]) -> str:
        y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return f"{MONTH_NUMS[mo]} {ordinal_to_words(d)}, {year_to_words(y)}"
        return m.group(0)

    s = re.sub(r"\b(\d{4})-(\d{2})-(\d{2})\b", _iso_date, s)

    # 2. Month Day, Year / Day Month Year / Month Day / Month Year
    def _mdy(m: re.Match[str]) -> str:
        month = MONTHS[m.group(1).lower().rstrip(".")]
        day = int(m.group(2))
        year = m.group(3)
        if not (1 <= day <= 31):
            return m.group(0)
        out = f"{month} {ordinal_to_words(day)}"
        if year:
            out += f", {year_to_words(int(year))}"
        return out

    s = re.sub(
        rf"\b({_MONTH_ALT})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?(?:\s*,?\s*(\d{{4}}))?\b",
        _mdy,
        s,
        flags=re.IGNORECASE,
    )

    def _dmy(m: re.Match[str]) -> str:
        day = int(m.group(1))
        month = MONTHS[m.group(2).lower().rstrip(".")]
        year = m.group(3)
        if not (1 <= day <= 31):
            return m.group(0)
        out = f"{month} {ordinal_to_words(day)}"
        if year:
            out += f", {year_to_words(int(year))}"
        return out

    s = re.sub(
        rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_MONTH_ALT})\.?(?:\s*,?\s*(\d{{4}}))?\b",
        _dmy,
        s,
        flags=re.IGNORECASE,
    )

    def _my(m: re.Match[str]) -> str:
        month = MONTHS[m.group(1).lower().rstrip(".")]
        year = int(m.group(2))
        return f"{month} {year_to_words(year)}"

    s = re.sub(
        rf"\b({_MONTH_ALT})\.?\s+(\d{{4}})\b",
        _my,
        s,
        flags=re.IGNORECASE,
    )

    # 3. Clock times: 9:59:56 / 3:43 PM / 9:05 AM / 9:00 a.m.
    def _time(m: re.Match[str]) -> str:
        hh = int(m.group(1))
        mm = int(m.group(2))
        ss = int(m.group(3)) if m.group(3) is not None else None
        mer = m.group(4)
        parts = [int_to_words(hh)]
        if ss is not None:
            parts.append("oh-" + ONES[mm] if mm < 10 else int_to_words(mm))
            parts.append(", " + ("oh-" + ONES[ss] if ss < 10 else int_to_words(ss)))
        else:
            if mm == 0:
                if not mer:
                    parts.append("o'clock")
            elif mm < 10:
                parts.append(f"oh-{ONES[mm]}")
            else:
                parts.append(int_to_words(mm))
        if mer:
            cleaned = mer.replace(".", "").upper()
            parts.append("-".join(cleaned))
        return " ".join(parts).replace(" , ", ", ")

    s = re.sub(
        r"\b(\d{1,2}):(\d{2})(?::(\d{2}))?(?:\s*([AaPp]\.?[Mm]\.?))?\b",
        _time,
        s,
    )

    # 4. Currencies (before plain numbers/ranges)
    def _currency_sym(m: re.Match[str]) -> str:
        sym, num, scale = m.group(1), m.group(2), m.group(3)
        if sym == "$":
            return _currency_phrase(num, scale, "dollar", "dollars", "cents")
        if sym == "₹":
            return _currency_phrase(num, scale, "rupee", "rupees")
        if sym == "£":
            return _currency_phrase(num, scale, "pound", "pounds", "pence")
        return _currency_phrase(num, scale, "euro", "euros", "cents")

    s = re.sub(
        r"([$₹£€])\s*(\d[\d,]*(?:\.\d+)?)(?:\s+(thousand|million|billion|trillion|crore|lakh)\b|(K|M|B|T|L|Cr|mn|bn|tn)\b)?",
        lambda m: _currency_sym(m) if not (m.group(3) or m.group(4)) else _currency_phrase(
            m.group(2), (m.group(3) or m.group(4)),
            {"$": "dollar", "₹": "rupee", "£": "pound", "€": "euro"}[m.group(1)],
            {"$": "dollars", "₹": "rupees", "£": "pounds", "€": "euros"}[m.group(1)],
            {"$": "cents", "£": "pence", "€": "cents"}.get(m.group(1)),
        ),
        s,
        flags=re.IGNORECASE,
    )
    s = re.sub(r"\b(dollar|dollars|rupee|rupees|pound|pounds|euro|euros)\s+\1\b", r"\1", s, flags=re.IGNORECASE)

    # Rs. 149 / INR 75,000 / USD 10B
    def _rs_inr(m: re.Match[str]) -> str:
        code = m.group(1).lower().rstrip(".")
        num = m.group(2)
        scale = m.group(3)
        if code in {"rs", "inr"}:
            return _currency_phrase(num, scale, "rupee", "rupees")
        return _currency_phrase(num, scale, "dollar", "dollars", "cents")

    s = re.sub(
        r"\b(Rs\.?|INR|USD)(?=\s)\s+(\d[\d,]*(?:\.\d+)?)(?:\s*(thousand|million|billion|trillion|crore|lakh|K|M|B|T|Cr|L)\b)?",
        _rs_inr,
        s,
        flags=re.IGNORECASE,
    )

    # 5. Multi-digit hyphenated codes (e.g. 8-8-8-8-8, 9-9-9) BEFORE ranges
    s = re.sub(
        r"\b\d+(?:-\d+){2,}\b",
        lambda m: " ".join(int_to_words(int(p)) for p in m.group(0).split("-")),
        s,
    )

    # 6. Numeric & year ranges: 2026–29, 36–48%, 10–15
    def _pct_range(m: re.Match[str]) -> str:
        return f"{number_token_to_words(m.group(1))} to {number_token_to_words(m.group(2))} percent"

    s = re.sub(r"\b(\d[\d,]*(?:\.\d+)?)\s*[–-]\s*(\d[\d,]*(?:\.\d+)?)\s*%", _pct_range, s)

    def _year_range(m: re.Match[str]) -> str:
        y1 = int(m.group(1))
        raw2 = m.group(2)
        y2 = int(raw2) if len(raw2) == 4 else (y1 // 100) * 100 + int(raw2)
        return f"{year_to_words(y1)} to {year_to_words(y2)}"

    s = re.sub(r"\b((?:19|20)\d{2})\s*[–-]\s*((?:19|20)?\d{2})\b", _year_range, s)

    s = re.sub(
        r"\b(\d[\d,]*(?:\.\d+)?)\s*[–-]\s*(\d[\d,]*(?:\.\d+)?)\b",
        lambda m: f"{number_token_to_words(m.group(1))} to {number_token_to_words(m.group(2))}",
        s,
    )

    # 6. Decades: 1990s -> nineteen nineties
    s = re.sub(
        r"\b((?:19|20)\d0)s\b",
        lambda m: decade_to_words(int(m.group(1))),
        s,
    )

    # 7. Percentages & Multipliers: 22.36%, 1.25×, 10x
    s = re.sub(
        r"(\d[\d,]*(?:\.\d+)?)\s*%",
        lambda m: f"{number_token_to_words(m.group(1))} percent",
        s,
    )
    s = re.sub(
        r"\b(\d[\d,]*(?:\.\d+)?)\s*[×x]\b",
        lambda m: f"{number_token_to_words(m.group(1))} times",
        s,
    )

    # 8. Ordinals: 1st, 2nd, 17th
    s = re.sub(
        r"\b(\d+)(?:st|nd|rd|th)\b",
        lambda m: ordinal_to_words(int(m.group(1))),
        s,
        flags=re.IGNORECASE,
    )

    # 9. Mixed alphanumeric codes: B14 -> B-fourteen, 64A -> sixty-four, A
    s = re.sub(
        r"\b([A-Za-z])(\d{1,3})\b",
        lambda m: f"{m.group(1).upper()}-{int_to_words(int(m.group(2)))}",
        s,
    )
    s = re.sub(
        r"\b(\d{1,3})([A-Za-z])\b",
        lambda m: (
            f"{int_to_words(int(m.group(1)))}, A"
            if m.group(2).upper() == "A"
            else f"{int_to_words(int(m.group(1)))}-{m.group(2).upper()}"
        ),
        s,
    )

    # 10. Standalone numbers & 4-digit years
    def _plain_num(m: re.Match[str]) -> str:
        tok = m.group(0)
        if "," in tok or "." in tok:
            return number_token_to_words(tok)
        val = int(tok)
        if len(tok) == 4 and 1100 <= val <= 2099:
            after = s[m.end():]
            nxt_match = re.match(r"\s+([A-Za-z]+)", after)
            nxt_word = nxt_match.group(1).lower() if nxt_match else ""
            if nxt_word in QUANTITY_UNITS:
                return int_to_words(val)
            return year_to_words(val)
        return int_to_words(val)

    s = re.sub(r"\b\d[\d,]*(?:\.\d+)?\b", _plain_num, s)

    # 11. Acronym & punctuation cleanup (U.S. / RBI / APR -> U-S / R-B-I / A-P-R)
    s = re.sub(r"\bMP4s?\b", lambda m: "M-P-fours" if m.group(0).endswith("s") else "M-P-four", s)
    s = re.sub(r"\bU\.S\.A\.?(?!\w)", "U-S-A", s)
    s = re.sub(r"\bU\.S\.?(?!\w)", "U-S", s)
    s = re.sub(r"\bU\.K\.?(?!\w)", "U-K", s)
    s = re.sub(r"\bE\.U\.?(?!\w)", "E-U", s)

    # Separate hyphenated word compounds attached to an acronym, e.g. RBI-mandated -> RBI mandated
    s = re.sub(r"\b([A-Z]{2,6})-([a-z]+)\b", r"\1 \2", s)

    def _acro(m: re.Match[str]) -> str:
        word = m.group(1)
        plural = m.group(2) or ""
        if word in INITIALISMS:
            spoken = "-".join(word)
            return f"{spoken}'s" if plural else spoken
        return m.group(0)

    s = re.sub(r"\b([A-Z0-9]{2,6})(s)?\b", _acro, s)
    s = re.sub(r"\bKobe\b", "Ko-bay", s)
    s = re.sub(r"\s{2,}", " ", s).strip()
    return s

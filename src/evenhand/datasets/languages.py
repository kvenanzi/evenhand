"""Normalise the many ways datasets name a language to one short code.

Datasets label languages as "German", "deu", "de" or "de-DE". Groups have to
line up across datasets, so values from a language column are mapped to the
two-letter ISO 639-1 code where one exists. Anything unrecognised is kept as
written (trimmed), so an unusual code is never silently merged into another.
"""

from __future__ import annotations

from typing import Mapping, Optional

# code: (ISO 639-3 codes, English names)
_LANGUAGES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "af": (("afr",), ("afrikaans",)),
    "am": (("amh",), ("amharic",)),
    "ar": (("ara", "arb"), ("arabic", "standard arabic", "modern standard arabic")),
    "bg": (("bul",), ("bulgarian",)),
    "bn": (("ben",), ("bengali", "bangla")),
    "ca": (("cat",), ("catalan",)),
    "cs": (("ces", "cze"), ("czech",)),
    "da": (("dan",), ("danish",)),
    "de": (("deu", "ger"), ("german",)),
    "el": (("ell", "gre"), ("greek",)),
    "en": (("eng",), ("english",)),
    "es": (("spa",), ("spanish", "castilian")),
    "et": (("est",), ("estonian",)),
    "fa": (("fas", "per", "pes"), ("persian", "farsi")),
    "fi": (("fin",), ("finnish",)),
    "fr": (("fra", "fre"), ("french",)),
    "ha": (("hau",), ("hausa",)),
    "he": (("heb",), ("hebrew",)),
    "hi": (("hin",), ("hindi",)),
    "hr": (("hrv",), ("croatian",)),
    "hu": (("hun",), ("hungarian",)),
    "id": (("ind",), ("indonesian",)),
    "ig": (("ibo",), ("igbo",)),
    "it": (("ita",), ("italian",)),
    "ja": (("jpn",), ("japanese",)),
    "jv": (("jav",), ("javanese",)),
    "ko": (("kor",), ("korean",)),
    "lt": (("lit",), ("lithuanian",)),
    "lv": (("lav",), ("latvian",)),
    "ms": (("msa", "may", "zsm"), ("malay",)),
    "nl": (("nld", "dut"), ("dutch",)),
    "no": (("nor", "nob"), ("norwegian",)),
    "pl": (("pol",), ("polish",)),
    "pt": (("por",), ("portuguese",)),
    "ro": (("ron", "rum"), ("romanian",)),
    "ru": (("rus",), ("russian",)),
    "sk": (("slk", "slo"), ("slovak",)),
    "sl": (("slv",), ("slovenian", "slovene")),
    "sr": (("srp",), ("serbian",)),
    "sv": (("swe",), ("swedish",)),
    "sw": (("swa", "swh"), ("swahili",)),
    "ta": (("tam",), ("tamil",)),
    "te": (("tel",), ("telugu",)),
    "th": (("tha",), ("thai",)),
    "tl": (("tgl", "fil"), ("tagalog", "filipino")),
    "tr": (("tur",), ("turkish",)),
    "tt": (("tat",), ("tatar",)),
    "uk": (("ukr",), ("ukrainian",)),
    "ur": (("urd",), ("urdu",)),
    "vi": (("vie",), ("vietnamese",)),
    "yo": (("yor",), ("yoruba",)),
    "zh": (("zho", "chi", "cmn"), ("chinese", "mandarin", "mandarin chinese")),
    "zu": (("zul",), ("zulu",)),
}

_LOOKUP: dict[str, str] = {}
for _code, (_iso3, _names) in _LANGUAGES.items():
    _LOOKUP[_code] = _code
    for _alias in _iso3 + _names:
        _LOOKUP[_alias] = _code


def normalise_language(
    value: object, overrides: Optional[Mapping[str, str]] = None
) -> Optional[str]:
    """Map a raw language value to a short code; None if the value is empty."""
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    if overrides:
        for candidate in (raw, raw.lower()):
            if candidate in overrides:
                return overrides[candidate]
    lowered = raw.lower()
    if lowered in _LOOKUP:
        return _LOOKUP[lowered]
    # "de-DE" or "pt_BR": a region tag on a known language.
    base = lowered.replace("_", "-").split("-", 1)[0]
    if base != lowered and base in _LOOKUP and len(base) <= 3:
        return _LOOKUP[base]
    return raw

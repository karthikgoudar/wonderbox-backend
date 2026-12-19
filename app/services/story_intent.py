"""Spot when a child asks for a story or a rhyme instead of a picture, and
which language they want it in.

Checked right after speech-to-text, on the original words and on the English
version (Sarvam translates Kannada and Hindi). Only clear requests count:

    "tell me a story", "story in Kannada please", "ಕಥೆ ಹೇಳು", "कहानी सुनाओ",
    "kahani sunao", "sing a rhyme", "sing twinkle twinkle", "ಪದ್ಯ ಹೇಳು",
    "कविता सुनाओ"

A picture that only mentions a story or song stays a picture ("a lion
telling a story to a mouse", "a bird singing a song", "draw a storybook").

The language is the one the child names ("in Kannada", "Hindi story",
"ಕನ್ನಡದಲ್ಲಿ", "हिंदी में"). If they name none, the caller uses the language
they spoke in.
"""

import re
from dataclasses import dataclass
from typing import Optional

STORY, RHYME = "story", "rhyme"


@dataclass(frozen=True)
class MediaRequest:
    kind: str                       # "story" or "rhyme"
    language: Optional[str] = None  # "en" / "kn" / "hi" when the child named one


def _words(*items: str) -> str:
    return "(?:" + "|".join(items) + ")"


# End of a word in any script (\b is unreliable after Kannada/Hindi vowel signs)
_END = r"(?=[\s.,!?।]|$)"

# ── English, and Kannada/Hindi written in English letters ────────────────────
_STORY_NOUN = _words(
    r"stor(?:y|ies|ie|i)", r"tales?", r"fairy\s?tales?",
    r"kath(?:e|ey|a|egalu)", r"kat(?:he|e)", r"kaha+n(?:i|ee|iyan|iya)", r"kissa",
)
_RHYME_NOUN = _words(
    r"rhymes?", r"nursery\s+rhymes?", r"poems?", r"poetry", r"songs?", r"lullab(?:y|ies)",
    r"padya", r"padyagalu", r"haadu", r"hadu", r"kavithe", r"kavit(?:a|ha)",
    r"gaa?na", r"geet", r"bal\s?geet", r"lori",
)
# A request verb, then up to four words, then the noun: "tell me a story",
# "can you please sing me a song", "I want one more rhyme"
_ASK = _words(
    r"tell", r"play", r"read", r"narrate", r"say", r"hear", r"listen", r"want",
    r"wanna", r"give", r"start", r"share", r"another", r"one\s+more", r"new",
    r"know", r"have", r"sing", r"recite", r"put\s+on", r"like",
)
# Verb after the noun: "story please", "kathe helu", "kahani sunao", "gaana gao"
_ASK_AFTER = _words(
    r"please", r"plz", r"pls", r"time", r"now", r"helu", r"heli", r"hel(?:i|o)?",
    r"beku", r"odu", r"sunao", r"sunaiye", r"suna\s+do", r"batao", r"chahiye",
    r"chaiye", r"gao", r"gaao", r"gaiye",
)
_TOPIC = r"(?:\s+(?:about|of|on|with|for)\b.*)?"


def _english_patterns(noun: str) -> list:
    return [
        re.compile(r"\b" + _ASK + r"\b(?:\s+\S+){0,4}?\s+" + noun + r"\b", re.I),
        re.compile(r"\b" + noun + r"\s+(?:\S+\s+){0,3}?" + _ASK_AFTER + r"\b", re.I),
        # the noun on its own: "story", "a story about a lion", "rhyme time"
        re.compile(r"^\W*(?:a|an|one|some|ondu|ek|koi)?\s*" + noun + _TOPIC + r"\W*$", re.I),
    ]


_ENGLISH = {STORY: _english_patterns(_STORY_NOUN), RHYME: _english_patterns(_RHYME_NOUN)}
# "sing", "can you sing", "please sing twinkle twinkle": singing is a rhyme
_SING = re.compile(
    r"^\W*(?:(?:please|can|could|will|would|you|u|wonderbox|wonder\s+box|now)\W+){0,4}sing\b", re.I
)

# ── Kannada script ───────────────────────────────────────────────────────────
_KN_STORY = _words("ಕಥೆ", "ಕತೆ", "ಕಥಾ", "ಸ್ಟೋರಿ", "ಸ್ಟೋರೀ")
_KN_RHYME = _words("ಪದ್ಯ", "ಹಾಡು", "ಹಾಡ", "ಶಿಶುಗೀತೆ", "ಗೀತೆ", "ಕವಿತೆ", "ರೈಮ್", "ರೈಮ್ಸ್", "ಸಾಂಗ್", "ಜೋಗುಳ")
# Request forms only ("ಹೇಳು", not "ಹೇಳುವ" = "who tells")
_KN_ASK = _words(
    "ಹೇಳು", "ಹೇಳಿ", "ಹೇಳೋ", "ಹೇಳ್ತೀಯಾ", "ಹೇಳ್ತೀರಾ", "ಹೇಳ್ತಿಯಾ", "ಹೇಳ್ಬೇಕು", "ಹೇಳಬೇಕು",
    "ಹೇಳ್ತೀಯ", "ಬೇಕು", "ಬೇಕಾ", "ಕೇಳಬೇಕು", "ಕೇಳ್ಬೇಕು", "ಕೇಳಿಸು", "ಓದು", "ಓದಿ", "ಓದ್ತೀಯಾ",
    "ಹಾಕು", "ಹಾಕಿ", "ಹಾಡು", "ಹಾಡಿ", "ಹಾಡ್ತೀಯಾ", "ಹಾಡ್ತೀರಾ", "ಪ್ಲೀಸ್",
)
# ── Hindi script ─────────────────────────────────────────────────────────────
_HI_STORY = _words("कहानी", "कहानियां", "कहानियाँ", "किस्सा", "कथा", "स्टोरी")
_HI_RHYME = _words("कविता", "कविताएं", "गाना", "गाने", "गीत", "बालगीत", "लोरी", "पोयम", "पोएम", "राइम", "राइम्स", "सॉन्ग")
_HI_ASK = _words(
    "सुनाओ", "सुनाइए", "सुनाइये", "सुना दो", "सुनाओगे", "सुनाओगी", "सुनाना", "सुनाएं",
    "सुनना", "सुननी", "बताओ", "बताइए", "चाहिए", "पढ़ो", "पढ़कर", "गाओ", "गाइए", "गा दो",
    "गाकर", "गाना", "प्लीज़", "प्लीज",
)


def _native(noun: str, ask: str) -> list:
    return [
        re.compile(noun + r"\S*(?:\s+\S+){0,3}?\s*" + ask + _END),
        re.compile(ask + _END + r"(?:\s+\S+){0,3}?\s*" + noun),
        re.compile(r"^\W*(?:ಒಂದು|ಒಂದ್|ಏನಾದ್ರೂ|एक|कोई)?\s*" + noun + r"\S*\W*$"),
    ]


_NATIVE = {
    STORY: _native(_KN_STORY, _KN_ASK) + _native(_HI_STORY, _HI_ASK),
    RHYME: _native(_KN_RHYME, _KN_ASK) + _native(_HI_RHYME, _HI_ASK)
    + [re.compile(r"^\W*(?:\S+\s+){0,2}?(?:ಹಾಡು|ಹಾಡ್ತೀಯಾ|गाओ|गाइए|गा दो)\W*$")],
}

# A picture to draw, not something to listen to
_PICTURE = re.compile(
    r"\b(?:draw|drawing|paint|sketch|colou?r(?:ing)?|picture|sticker|photo|image|"
    r"story\s?books?|song\s?books?|poem\s?books?)\b"
    r"|ಚಿತ್ರ|ಬಿಡಿಸು|ಡ್ರಾ(?=\s|$)|चित्र|तस्वीर|फोटो|ड्रॉ(?=\s|$)|बनाओ",
    re.I,
)

# ── Which language the child asked for ──────────────────────────────────────
_LANG_EN_NAMES = {"kannada": "kn", "canada": "kn", "kanada": "kn", "hindi": "hi", "english": "en"}
_ANY_NOUN = _words(_STORY_NOUN, _RHYME_NOUN)
_LANG_EN = [
    # "in Kannada", "into Hindi", "in the English language"
    re.compile(r"\bin(?:to)?\s+(?:the\s+)?(kannada|kanada|canada|hindi|english)\b", re.I),
    # "a Kannada story", "Hindi rhyme please", "English language"
    re.compile(r"\b(kannada|kanada|canada|hindi|english)\s+(?:(?:language|bhasha)\s+)?" + _ANY_NOUN + r"\b", re.I),
    re.compile(r"\b(kannada|kanada|canada|hindi|english)\s+(?:language|bhasha)\b", re.I),
    # Kannada/Hindi said in English letters: "kannadadalli", "hindi mein", "english alli"
    re.compile(r"\b(kannada|hindi|english)\s*(?:dalli|alli|nalli|mein|me|mai)\b", re.I),
]
_LANG_NATIVE = [
    (re.compile("ಕನ್ನಡ|कन्नड़|कन्नड|ಕನ್ನಡದ"), "kn"),
    (re.compile("ಹಿಂದಿ|हिंदी|हिन्दी"), "hi"),
    (re.compile("ಇಂಗ್ಲಿಷ್|ಇಂಗ್ಲೀಷ್|ಇಂಗ್ಲಿಶ್|ಇಂಗ್ಲೀಶ್|अंग्रेज़ी|अंग्रेजी|इंग्लिश"), "en"),
]


def _kind(words: str) -> Optional[str]:
    if not words or _PICTURE.search(words):
        return None
    if _SING.search(words):
        return RHYME
    for kind in (STORY, RHYME):
        if any(p.search(words) for p in _ENGLISH[kind] + _NATIVE[kind]):
            return kind
    return None


def requested_language(*texts: str) -> Optional[str]:
    """The language a request names ("story in Kannada" -> "kn"), or None."""
    for words in texts:
        words = words or ""
        for pattern, code in _LANG_NATIVE:
            if pattern.search(words):
                return code
        for pattern in _LANG_EN:
            m = pattern.search(words)
            if m:
                return _LANG_EN_NAMES[m.group(1).lower()]
    return None


def find_request(text: str, english: str = "") -> Optional[MediaRequest]:
    """A story or rhyme request in what the child said, or None for a picture."""
    texts = [(text or "").strip(), (english or "").strip()]
    # A picture word in either version wins: "draw a girl reading a story"
    if any(t and _PICTURE.search(t) for t in texts):
        return None
    for words in texts:
        kind = _kind(words)
        if kind:
            return MediaRequest(kind, requested_language(*texts))
    return None


def is_story_request(text: str, english: str = "") -> bool:
    req = find_request(text, english)
    return bool(req and req.kind == STORY)

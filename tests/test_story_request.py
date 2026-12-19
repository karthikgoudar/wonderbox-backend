"""Asking for a story or a rhyme skips the picture and tells the device to
play one, in the language the child named (else the one they spoke)."""

import pytest

from app.services.story_intent import find_request, is_story_request

# (what the child said, English translation or "", language they named)
STORY = [
    # English
    ("Tell me a story", "", None),
    ("tell a story", "", None),
    ("Can you tell me a story about a lion?", "", None),
    ("Could you please tell me a story", "", None),
    ("I want another story", "", None),
    ("I want a story", "", None),
    ("I wanna hear a story", "", None),
    ("one more story please", "", None),
    ("story please", "", None),
    ("Story", "", None),
    ("a story about an elephant", "", None),
    ("story time", "", None),
    ("Play a story", "", None),
    ("Read me a story", "", None),
    ("Do you know any stories?", "", None),
    ("Give me a new story", "", None),
    ("Tell me a bedtime story", "", None),
    ("Tell me a fairy tale", "", None),
    ("tell me stories", "", None),
    # English, naming a language
    ("Tell me a story in Kannada", "", "kn"),
    ("tell me a Kannada story", "", "kn"),
    ("Kannada story please", "", "kn"),
    ("Can you tell a story in the Kannada language", "", "kn"),
    ("tell me a story in Canada", "", "kn"),          # how speech-to-text often hears "Kannada"
    ("Tell me a story in Hindi", "", "hi"),
    ("I want a Hindi story", "", "hi"),
    ("story in English please", "", "en"),
    ("tell me an English story", "", "en"),
    # Kannada or Hindi in English letters
    ("kathe helu", "", None),
    ("ondu kathe heli", "", None),
    ("Kannada kathe helu", "", "kn"),
    ("kannadadalli kathe helu", "", "kn"),
    ("kahani sunao", "", None),
    ("ek kahani sunao", "", None),
    ("Hindi mein kahani sunao", "", "hi"),
    # Kannada script
    ("ಕಥೆ ಹೇಳು", "Tell a story", None),
    ("ನನಗೆ ಒಂದು ಕಥೆ ಹೇಳು", "", None),
    ("ಕಥೆ ಬೇಕು", "", None),
    ("ಒಂದು ಕಥೆ", "", None),
    ("ಕಥೆ ಹೇಳ್ತೀಯಾ", "", None),
    ("ಹೇಳು ಒಂದು ಕಥೆ", "", None),
    ("ಸ್ಟೋರಿ ಹೇಳು", "", None),
    ("ಕನ್ನಡದಲ್ಲಿ ಕಥೆ ಹೇಳು", "Tell a story in Kannada", "kn"),
    ("ಇಂಗ್ಲಿಷ್ ಕಥೆ ಹೇಳು", "Tell an English story", "en"),
    ("ಹಿಂದಿ ಕಥೆ ಹೇಳು", "", "hi"),
    # Hindi script
    ("कहानी सुनाओ", "Tell a story", None),
    ("मुझे एक कहानी सुनाओ", "", None),
    ("कहानी चाहिए", "", None),
    ("एक कहानी", "", None),
    ("स्टोरी सुनाओ", "", None),
    ("कन्नड़ में कहानी सुनाओ", "", "kn"),
    ("हिंदी में कहानी सुनाओ", "", "hi"),
    ("अंग्रेज़ी में कहानी सुनाओ", "", "en"),
    # Spoken in Kannada, only the translation is clear
    ("ಏನಾದ್ರು ಕಥೆ ಗೊತ್ತಾ", "Do you know a story?", None),
]

RHYME = [
    ("Sing a rhyme", "", None),
    ("sing me a song", "", None),
    ("Can you sing a song", "", None),
    ("sing", "", None),
    ("Please sing twinkle twinkle little star", "", None),
    ("Tell me a rhyme", "", None),
    ("I want a nursery rhyme", "", None),
    ("play a song", "", None),
    ("rhyme please", "", None),
    ("rhymes", "", None),
    ("say a poem", "", None),
    ("one more song", "", None),
    ("sing a lullaby", "", None),
    ("Sing a Kannada rhyme", "", "kn"),
    ("sing a song in Kannada", "", "kn"),
    ("Hindi poem please", "", "hi"),
    ("sing an English rhyme", "", "en"),
    ("padya helu", "", None),
    ("haadu heli", "", None),
    ("gaana gao", "", None),
    ("kavita sunao", "", None),
    ("ಪದ್ಯ ಹೇಳು", "Say a poem", None),
    ("ಒಂದು ಹಾಡು ಹೇಳು", "Sing a song", None),
    ("ಹಾಡು ಹಾಡು", "", None),
    ("ಹಾಡ್ತೀಯಾ", "", None),
    ("ರೈಮ್ಸ್ ಹೇಳು", "", None),
    ("ಕನ್ನಡ ಪದ್ಯ ಹೇಳು", "", "kn"),
    ("ಇಂಗ್ಲಿಷ್ ರೈಮ್ ಹೇಳು", "", "en"),
    ("कविता सुनाओ", "Recite a poem", None),
    ("गाना गाओ", "Sing a song", None),
    ("एक गाना सुनाओ", "", None),
    ("लोरी सुनाओ", "", None),
    ("हिंदी में कविता सुनाओ", "", "hi"),
]

PICTURE = [
    ("A lion telling a story to a mouse", ""),
    ("A girl reading a storybook under a tree", ""),
    ("A storybook with a dragon on the cover", ""),
    ("Draw a story about a lion", ""),
    ("Lion playing football", ""),
    ("A bird singing a song", ""),
    ("a girl singing on a stage", ""),
    ("A boy playing the guitar", ""),
    ("Draw me a picture of a singer", ""),
    ("an elephant", ""),
    ("A star", ""),
    ("ಆನೆ ಮರಿ ಡ್ಯಾನ್ಸ್ ಮಾಡ್ತಿದೆ", "The baby elephant is dancing"),
    ("ಕಥೆ ಹೇಳುವ ಅಜ್ಜಿ", "A grandmother who tells stories"),
    ("ಹಾಡುವ ಹಕ್ಕಿ", "A singing bird"),
    ("हाथी स्काई में उड़ रहा है", "The elephant is flying in the sky."),
    ("कहानी सुनाती दादी", "A grandmother telling a story"),
    ("शेर का चित्र बनाओ", "Make a picture of a lion"),
]


@pytest.mark.parametrize("text,english,language", STORY)
def test_story_requests(text, english, language):
    req = find_request(text, english)
    assert req is not None and req.kind == "story", text
    assert req.language == language, text
    assert is_story_request(text, english)


@pytest.mark.parametrize("text,english,language", RHYME)
def test_rhyme_requests(text, english, language):
    req = find_request(text, english)
    assert req is not None and req.kind == "rhyme", text
    assert req.language == language, text


@pytest.mark.parametrize("text,english", PICTURE)
def test_picture_requests(text, english):
    assert find_request(text, english) is None, text


def test_story_request_skips_the_picture(pipeline):
    job, images = pipeline({"text": "ಕಥೆ ಹೇಳು", "language": "kn", "english_text": "Tell a story"})
    assert images == 0
    assert job["status"] == "done" and job["intent"] == "story"
    assert job["language"] == "kn" and job["text"] == "ಕಥೆ ಹೇಳು"
    assert job["play_language"] == "kn"
    assert job["error"] is None


def test_english_request_for_a_kannada_story(pipeline):
    job, images = pipeline({"text": "Tell me a story in Kannada", "language": "en"})
    assert images == 0
    assert job["intent"] == "story"
    assert job["language"] == "en" and job["play_language"] == "kn"


def test_rhyme_request_plays_in_spoken_language(pipeline):
    job, images = pipeline({"text": "कविता सुनाओ", "language": "hi-IN", "english_text": "Recite a poem"})
    assert images == 0
    assert job["intent"] == "rhyme" and job["play_language"] == "hi"


def test_picture_request_keeps_sticker_intent(pipeline):
    job, images = pipeline({"text": "a lion", "language": "en"})
    assert images >= 1 and job["intent"] == "sticker"
    assert job["play_language"] is None

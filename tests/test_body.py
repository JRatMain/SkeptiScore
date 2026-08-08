"""Tests for body extraction and the urgency checks in check_message()."""
from email.message import EmailMessage

import main


def message_with_body(text):
    message = EmailMessage()
    message["From"] = "Someone <someone@example.org>"
    message.set_content(text)
    return message


def check(text):
    indicators = []
    score = main.check_message(message_with_body(text), indicators)
    return score, indicators


def test_calm_message_scores_nothing():
    score, indicators = check("Here is the document you asked for. No rush.")
    assert score == 0.0
    assert indicators == []


def test_urgency_word_scores_a_point():
    score, indicators = check("Please respond immediately.")
    assert score == 1.0
    assert any("immediately" in text for text in indicators)


def test_repeated_word_only_scores_once():
    score, _ = check("Urgent! This is urgent, truly urgent.")
    assert score == 1.0


def test_bare_now_is_no_longer_scored():
    # "now" fires on ordinary English, so it was dropped from the single word list
    score, indicators = check("I am now sending over the notes we discussed.")
    assert score == 0.0
    assert indicators == []


def test_urgency_phrase_scores_a_point():
    score, indicators = check("Please act now before the deadline.")
    assert score == 1.0
    assert any("act now" in text for text in indicators)


def test_phrase_matches_across_punctuation():
    # normalize_body turns punctuation into spaces, so the collapsing step is what
    # keeps "act, now" matching the "act now" phrase
    score, _ = check("Please act, now.")
    assert score == 1.0


def test_words_and_phrases_stack():
    score, _ = check("This is urgent. Please verify your account immediately.")
    # urgent + immediately + "verify your account"
    assert score == 3.0


def test_html_only_body_is_converted_to_text(score_fixture):
    score, indicators = score_fixture("html_only.eml")
    assert score == 1.0
    assert any("urgent" in text for text in indicators)


def test_attachments_are_skipped(score_fixture):
    # the attachment part is stuffed with urgency words and comes first in the message,
    # so a non zero score here means the attachment was read as the body
    score, indicators = score_fixture("with_attachment.eml")
    assert score == 0.0
    assert indicators == []


def test_message_with_no_readable_body_scores_nothing():
    message = EmailMessage()
    message["From"] = "Someone <someone@example.org>"
    message.set_content("")
    indicators = []
    assert main.check_message(message, indicators) == 0.0
    assert indicators == []


def test_normalize_body_collapses_whitespace():
    assert main.normalize_body("Act,   NOW!!!") == "act now"

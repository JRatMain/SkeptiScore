"""Tests for the sender identity checks in check_sender()."""
from email.message import EmailMessage

import main


def message_from(from_header):
    """Build a bare message carrying just the From header we want to test."""
    message = EmailMessage()
    if from_header is not None:
        message["From"] = from_header
    message.set_content("Nothing interesting in here.")
    return message


def check(from_header):
    indicators = []
    score = main.check_sender(message_from(from_header), indicators)
    return score, indicators


def test_trusted_sender_scores_nothing():
    score, indicators = check("PayPal <support@paypal.com>")
    assert score == 0.0
    assert indicators == []


def test_trusted_subdomain_is_not_flagged_as_a_lookalike():
    # account.microsoft.com is on the trusted list, so it must not be scored for
    # resembling microsoft.com
    score, indicators = check("Microsoft <no-reply@account.microsoft.com>")
    assert score == 0.0
    assert indicators == []


def test_one_character_lookalike_is_flagged():
    score, indicators = check("Billing <billing@paypa1.com>")
    assert score == 2.5
    assert any("similar to trusted domain paypal.com" in text for text in indicators)


def test_two_character_lookalike_is_flagged_more_softly():
    # this one scored zero before, because the old check demanded a distance of exactly 1
    score, indicators = check("Billing <billing@paypall.co>")
    assert score == 1.5
    assert any("similar to trusted domain paypal.com" in text for text in indicators)


def test_unrelated_domain_scores_nothing():
    score, indicators = check("Newsletter <news@some-blog.example>")
    assert score == 0.0
    assert indicators == []


def test_display_name_with_extra_words_still_counts_as_impersonation():
    # the regression case: normalize_name() flattens this to "microsoftaccount", which an
    # exact match against "microsoft" would miss entirely
    score, indicators = check("Microsoft Account <no-reply@mail.example.net>")
    assert score == 3.0
    assert any("claims to be Microsoft" in text for text in indicators)


def test_plain_display_name_still_counts_as_impersonation():
    score, indicators = check("Apple <no-reply@mail.example.net>")
    assert score == 3.0
    assert any("claims to be Apple" in text for text in indicators)


def test_missing_from_header_is_flagged():
    score, indicators = check(None)
    assert score == 2.0
    assert any("readable sender address" in text for text in indicators)


def test_unparseable_from_header_is_flagged():
    score, indicators = check("Support Team")
    assert score == 2.0
    assert any("readable sender address" in text for text in indicators)


def test_lookalike_counts_once_per_company():
    # microsoft has two trusted domains; a lookalike of one shouldn't score against both
    score, indicators = check("Alerts <alerts@micros0ft.com>")
    assert score == 2.5
    assert len(indicators) == 1

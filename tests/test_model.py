"""Tests for the --model plugin seam: load_model() and check_model()."""
from email.message import EmailMessage

import pytest

import main
from models import example_scorer


def a_message(**headers):
    message = EmailMessage()
    message["From"] = "Reports <reports@example.org>"
    for name, value in headers.items():
        message[name.replace("_", "-")] = value
    message.set_content("Nothing interesting in here.")
    return message


# --- loading -------------------------------------------------------------------------------

def test_loads_a_callable_from_a_spec():
    model = main.load_model("models.example_scorer:score")
    assert model is example_scorer.score


def test_spec_without_a_colon_is_rejected():
    with pytest.raises(ValueError):
        main.load_model("models.example_scorer")


def test_empty_halves_are_rejected():
    with pytest.raises(ValueError):
        main.load_model(":score")
    with pytest.raises(ValueError):
        main.load_model("models.example_scorer:")


def test_missing_module_is_rejected():
    with pytest.raises(ImportError):
        main.load_model("no_such_module_anywhere:score")


def test_missing_attribute_is_rejected():
    with pytest.raises(AttributeError):
        main.load_model("models.example_scorer:not_a_real_function")


def test_non_callable_attribute_is_rejected():
    with pytest.raises(TypeError):
        main.load_model("models.example_scorer:FEATURE_POINTS")


# --- running -------------------------------------------------------------------------------

def test_model_score_is_added():
    def model(message, indicators):
        indicators.append("the model said so")
        return 2.0

    indicators = []
    assert main.check_model(model, a_message(), indicators) == 2.0
    assert indicators == ["the model said so"]


def test_model_score_is_clamped_to_the_maximum():
    # a third party scorer must not be able to run away with the total
    assert main.check_model(lambda m, i: 99.0, a_message(), []) == main.MODEL_MAX_POINTS


def test_negative_model_score_is_floored_at_zero():
    assert main.check_model(lambda m, i: -5.0, a_message(), []) == 0.0


def test_integer_return_is_accepted():
    assert main.check_model(lambda m, i: 1, a_message(), []) == 1.0


# --- the shipped example -------------------------------------------------------------------

def test_example_scorer_finds_a_reply_to_mismatch():
    message = a_message(Subject="Hello", Reply_To="Someone Else <someone@elsewhere.test>")
    indicators = []
    assert example_scorer.score(message, indicators) == 1.0
    assert any("reply to mismatch" in text for text in indicators)


def test_example_scorer_ignores_a_matching_reply_to():
    message = a_message(Subject="Hello", Reply_To="Reports <other@example.org>")
    assert example_scorer.score(message, []) == 0.0


def test_example_scorer_flags_a_missing_subject():
    message = a_message(Subject="   ")
    indicators = []
    assert example_scorer.score(message, indicators) == 0.5
    assert any("no subject" in text for text in indicators)


def test_example_scorer_flags_a_large_recipient_list():
    recipients = ", ".join(f"person{n}@example.com" for n in range(15))
    message = a_message(Subject="Hello", To=recipients)
    indicators = []
    assert example_scorer.score(message, indicators) == 0.5
    assert any("many recipients" in text for text in indicators)


def test_example_scorer_stays_quiet_on_an_ordinary_message():
    message = a_message(Subject="Hello", To="someone@example.com")
    indicators = []
    assert example_scorer.score(message, indicators) == 0.0
    assert indicators == []


def test_example_scorer_features_stack():
    message = a_message(Reply_To="Someone <someone@elsewhere.test>")
    # reply-to mismatch plus the missing subject
    assert example_scorer.score(message, []) == 1.5

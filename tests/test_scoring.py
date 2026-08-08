"""Tests for the verdict thresholds and the score clamp in show_results()."""
import main


def test_low_score_reads_as_not_suspicious(capsys):
    returned = main.show_results(1.0, [])
    output = capsys.readouterr().out
    assert returned == 1.0
    assert "unlikely this message is suspicious" in output


def test_threshold_boundary_of_two_is_not_suspicious(capsys):
    main.show_results(2.0, ["something"])
    assert "unlikely this message is suspicious" in capsys.readouterr().out


def test_middling_score_reads_as_maybe_suspicious(capsys):
    main.show_results(3.5, ["something"])
    assert "some suspicious qualities" in capsys.readouterr().out


def test_threshold_boundary_of_five_is_maybe_suspicious(capsys):
    main.show_results(5.0, ["something"])
    assert "some suspicious qualities" in capsys.readouterr().out


def test_high_score_reads_as_likely_suspicious(capsys):
    main.show_results(7.0, ["something"])
    assert "likely to be suspicious" in capsys.readouterr().out


def test_score_is_clamped_to_ten(capsys):
    # the clamp used to sit inside the high score branch, so it was easy to skip past
    returned = main.show_results(42.0, ["something"])
    assert returned == 10.0
    assert "likely to be suspicious" in capsys.readouterr().out


def test_clean_run_says_nothing_was_detected(capsys):
    main.show_results(0.0, [])
    assert "No suspicious qualities were detected." in capsys.readouterr().out


def test_benign_email_scores_zero(score_fixture):
    score, indicators = score_fixture("benign.eml")
    assert score == 0.0
    assert indicators == []


def test_lookalike_email_scores_the_domain_only(score_fixture):
    score, indicators = score_fixture("lookalike.eml")
    assert score == 2.5
    assert len(indicators) == 1


def test_impersonation_email_lands_in_the_suspicious_band(score_fixture):
    # 3.0 for the display name mismatch, plus immediately, "verify your account" and "act now"
    score, indicators = score_fixture("impersonation.eml")
    assert score == 6.0
    assert main.show_results(score, indicators) == 6.0


def test_email_without_a_sender_is_flagged(score_fixture):
    score, indicators = score_fixture("no_from.eml")
    assert score == 2.0
    assert any("readable sender address" in text for text in indicators)

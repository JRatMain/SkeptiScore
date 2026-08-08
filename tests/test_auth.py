"""Tests for the SPF/DKIM/DMARC reading in check_authentication()."""
from email.message import EmailMessage

import main


def message_with_headers(**headers):
    message = EmailMessage()
    message["From"] = "Reports <reports@example.org>"
    for name, value in headers.items():
        message[name.replace("_", "-")] = value
    message.set_content("Nothing interesting in here.")
    return message


def check(**headers):
    indicators = []
    score = main.check_authentication(message_with_headers(**headers), indicators)
    return score, indicators


def test_no_authentication_header_scores_nothing():
    score, indicators = check()
    assert score == 0.0
    assert indicators == []


def test_all_passing_scores_nothing(score_fixture):
    # a pass is not evidence of anything in a saved file, so it must not earn a discount
    score, indicators = score_fixture("auth_pass.eml")
    assert score == 0.0
    assert indicators == []


def test_all_failing_scores_every_method(score_fixture):
    score, indicators = score_fixture("auth_fail.eml")
    # dmarc 2.5 + dkim 1.5 + spf 1.5
    assert score == 5.5
    assert len(indicators) == 3
    assert any("DMARC fail" in text for text in indicators)
    assert any("DKIM fail" in text for text in indicators)
    assert any("SPF fail" in text for text in indicators)


def test_softfail_and_permerror_score_less_than_fail(score_fixture):
    score, indicators = score_fixture("auth_softfail.eml")
    # spf softfail 0.5 + dmarc permerror 1.0, dkim passed so it adds nothing
    assert score == 1.5
    assert len(indicators) == 2
    assert not any("DKIM" in text for text in indicators)


def test_only_the_first_header_is_read(score_fixture):
    # the second header claims everything passed, but it came from an untrusted hop
    score, indicators = score_fixture("auth_multihop.eml")
    assert score == 5.5
    assert len(indicators) == 3


def test_received_spf_header_is_used_as_a_fallback(score_fixture):
    score, indicators = score_fixture("received_spf.eml")
    assert score == 1.5
    assert any("SPF fail" in text for text in indicators)


def test_dmarc_outweighs_the_others():
    dmarc, _ = check(Authentication_Results="mx.example.com; dmarc=fail")
    dkim, _ = check(Authentication_Results="mx.example.com; dkim=fail")
    assert dmarc > dkim


def test_results_are_case_insensitive():
    score, _ = check(Authentication_Results="mx.example.com; DMARC=FAIL")
    assert score == 2.5


def test_unknown_result_value_is_ignored():
    score, indicators = check(Authentication_Results="mx.example.com; spf=neutral; dkim=none")
    assert score == 0.0
    assert indicators == []


def test_partial_header_scores_only_what_it_reports():
    score, indicators = check(Authentication_Results="mx.example.com; spf=fail")
    assert score == 1.5
    assert len(indicators) == 1


def test_read_auth_result_pulls_the_verdict_out():
    header = "mx.example.com; spf=pass smtp.mailfrom=a.test; dmarc=fail header.from=a.test"
    assert main.read_auth_result(header, "spf") == "pass"
    assert main.read_auth_result(header, "dmarc") == "fail"
    assert main.read_auth_result(header, "dkim") is None


def test_authentication_header_does_not_disturb_the_other_checks(score_fixture):
    # the fixtures written before this feature carry no auth header, so their pinned
    # scores have to be exactly what they always were
    assert score_fixture("benign.eml")[0] == 0.0
    assert score_fixture("lookalike.eml")[0] == 2.5
    assert score_fixture("impersonation.eml")[0] == 6.0

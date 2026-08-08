"""End to end tests that run main.py the way a user would."""
import subprocess
import sys

from conftest import REPO_ROOT


def run(*args):
    return subprocess.run(
        [sys.executable, str(REPO_ROOT / "main.py"), *args],
        capture_output=True,
        text=True,
        timeout=60,
    )


def test_file_argument_is_scored(fixture_path):
    result = run(str(fixture_path("impersonation.eml")), "--quiet")
    assert result.returncode == 0
    assert "The final SkeptiScore for this email is 6.0 out of 10." in result.stdout


def test_quiet_suppresses_the_banner(fixture_path):
    result = run(str(fixture_path("benign.eml")), "--quiet")
    assert result.returncode == 0
    assert "SkeptiScore" in result.stdout
    assert "_____" not in result.stdout  # the ASCII art banner


def test_banner_prints_without_quiet(fixture_path):
    result = run(str(fixture_path("benign.eml")))
    assert result.returncode == 0
    assert "MIT License" in result.stdout


def test_missing_file_exits_non_zero_without_a_traceback():
    result = run("definitely-not-a-file.eml", "--quiet")
    assert result.returncode == 1
    assert "Could not read" in result.stdout
    assert "Traceback" not in result.stderr


def test_directory_argument_exits_non_zero():
    result = run(str(REPO_ROOT), "--quiet")
    assert result.returncode == 1
    assert "Could not read" in result.stdout
    assert "Traceback" not in result.stderr


def test_prompt_is_used_when_no_argument_is_given(fixture_path):
    result = subprocess.run(
        [sys.executable, str(REPO_ROOT / "main.py"), "--quiet"],
        input=f"{fixture_path('benign.eml')}\n",
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert result.returncode == 0
    assert "Enter the file name" in result.stdout
    assert "The final SkeptiScore for this email is 0.0 out of 10." in result.stdout


def test_help_is_available():
    result = run("--help")
    assert result.returncode == 0
    assert "email_file" in result.stdout
    assert "--model" in result.stdout


def test_authentication_failures_are_reported(fixture_path):
    result = run(str(fixture_path("auth_fail.eml")), "--quiet")
    assert result.returncode == 0
    assert "Checking authentication results..." in result.stdout
    assert "DMARC fail" in result.stdout
    assert "The final SkeptiScore for this email is 5.5 out of 10." in result.stdout


def test_passing_authentication_adds_nothing(fixture_path):
    result = run(str(fixture_path("auth_pass.eml")), "--quiet")
    assert result.returncode == 0
    assert "The final SkeptiScore for this email is 0.0 out of 10." in result.stdout


def test_model_contributes_to_the_score(fixture_path):
    # none of the built-in checks look at Reply-To, so this fixture scores 0.0 on its own
    # and every point in the second run came from the model
    plain = run(str(fixture_path("reply_to_mismatch.eml")), "--quiet")
    with_model = run(
        str(fixture_path("reply_to_mismatch.eml")), "--quiet",
        "--model", "models.example_scorer:score",
    )
    assert plain.returncode == 0
    assert with_model.returncode == 0
    assert "Asking the model..." not in plain.stdout
    assert "The final SkeptiScore for this email is 0.0 out of 10." in plain.stdout

    assert "Asking the model..." in with_model.stdout
    assert "reply to mismatch" in with_model.stdout
    assert "The final SkeptiScore for this email is 1.0 out of 10." in with_model.stdout


def test_bad_model_spec_exits_non_zero(fixture_path):
    result = run(str(fixture_path("benign.eml")), "--quiet", "--model", "nope:nope")
    assert result.returncode == 1
    assert "Could not load the model" in result.stdout
    assert "Traceback" not in result.stderr


def test_model_spec_is_checked_before_the_file_is_read():
    # a broken spec should fail fast, not after prompting and scanning
    result = run("also-not-a-file.eml", "--quiet", "--model", "nope:nope")
    assert result.returncode == 1
    assert "Could not load the model" in result.stdout
    assert "Could not read" not in result.stdout


def test_a_model_that_raises_does_not_kill_the_scan(fixture_path):
    # extract_features is callable, so it loads fine, but it only takes one argument --
    # calling it as a scorer raises TypeError, which is exactly the "somebody else's code
    # blew up" case main() has to survive
    result = run(
        str(fixture_path("benign.eml")), "--quiet",
        "--model", "models.example_scorer:extract_features",
    )
    assert result.returncode == 0
    assert "failed and was ignored" in result.stdout
    assert "The final SkeptiScore for this email is 0.0 out of 10." in result.stdout

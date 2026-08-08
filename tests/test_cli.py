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

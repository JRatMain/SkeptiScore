# CLAUDE.md

Guidance for Claude Code when working in this repository.

## What this project is

SkeptiScore is a small, self-contained command line tool that reads an email file (`.eml`), looks for
spam and phishing warning signs, and prints a heuristic score from 0 to 10 alongside the indicators
that fired.

It is an educational project, not a security product. The README says outright that it should not be
used in production, and that framing is deliberate — keep it. Do not add claims about the tool's
accuracy or reliability that the heuristics do not support.

## Layout

```
main.py                 the entire program
models/example_scorer.py a worked example of the --model interface, not a real model
samples/sample.eml      a phishing-styled example for the README walkthrough
tests/                  pytest suite
tests/fixtures/*.eml    one real email per behavior under test
requirements.txt        runtime dependencies (bs4, Levenshtein)
requirements-dev.txt    the above plus pytest
```

There is no package directory, no `pyproject.toml`, and no build step. This is intentional for a
project this size — do not restructure `main.py` into a package unless asked to.

## Running it

```bash
pip install -r requirements-dev.txt
python3 main.py samples/sample.eml --quiet   # --quiet skips the banner and the progress pauses
python3 main.py                              # no argument, prompts for a file name
python3 main.py samples/sample.eml --quiet --model models.example_scorer:score
pytest                                       # run the suite
```

Always use `--quiet` when running the tool yourself. Without it the program sleeps a second between
steps purely for interactive effect, and it prints a large ASCII banner.

Exit codes: `0` on a successful scan, `1` when the file cannot be read.

## How scoring works

Points accumulate across two checks and the total is capped at 10 in `show_results()`.

`check_sender()`:
- **+2.0** — no readable sender address (missing `From`, or a value with no `@`). Returns immediately.
- **+2.5 / +1.5** — the sender domain is a Levenshtein distance of 1 / 2 from a domain in
  `TRUSTED_SENDERS`, with a length guard so unrelated short domains don't collide. Skipped entirely
  when the sender genuinely is one of the trusted domains, and it scores at most once per company.
- **+3.0** — the display name claims a company in `TRUSTED_SENDERS` but the domain isn't one of that
  company's. `claims_to_be()` matches on normalized name tokens *and* substrings, so "Microsoft
  Account" counts as claiming to be Microsoft.

`check_message()`:
- **+1.0** per distinct word from `URGENCY_WORDS`, counted once each no matter how often it repeats.
- **+1.0** per phrase from `URGENCY_PHRASES` found in the normalized body.

`check_authentication()` — points come from `AUTH_FAILURE_SCORES`:
- **dmarc** fail +2.5, permerror +1.0
- **dkim** fail +1.5, permerror +0.5
- **spf** fail +1.5, softfail +0.5, permerror +0.5

`check_model()` — only when `--model` is given. Adds whatever the plugin returns, clamped to
`[0.0, MODEL_MAX_POINTS]` (3.0).

Verdict thresholds in `show_results()`: `<= 2.0` not suspicious, `<= 5.0` somewhat suspicious,
above 5.0 likely suspicious.

Every check takes an `indicators` list, appends its human-readable findings to it in place, and
returns only a float. Don't reintroduce returning the list — callers share one list.

## Authentication checks

`check_authentication()` reads the `Authentication-Results` header (falling back to `Received-SPF`).
It does **not** verify anything — no signature checking, no DNS. Keep it that way unless asked, and
keep the framing honest in both the code comments and the README. Three rules hold the design
together:

- **Only failures score.** A `pass` in a saved `.eml` is text anyone could have typed, so it earns
  nothing. Never make a pass subtract points — the score has a floor of 0 and the verdict bands
  assume it.
- **Only the first header is read.** `get_all()` returns them top-down; the topmost is the one the
  receiving MTA added. `auth_multihop.eml` puts a forged all-pass header *below* a genuine all-fail
  one specifically to catch a regression here.
- Result strings not present in `AUTH_FAILURE_SCORES` (`none`, `neutral`, `pass`) are ignored.

## The --model seam

`--model module:function` loads an external scorer through `load_model()` and runs it via
`check_model()`. The plugin contract is deliberately identical to the built-in checks —
`scorer(message, indicators) -> float` — so there's no second interface to learn.

- A bad spec fails **before** the email is read, so a typo doesn't surface after a prompt and a scan.
  It prints a message and returns exit code 1.
- A plugin that raises is caught in `main()`, reported, and skipped; the scan still finishes.
- The return value is clamped so somebody else's code can't run away with the total.
- SkeptiScore takes on no ML dependencies itself, and `models/example_scorer.py` is a demonstration
  of the interface, not a trained model. Don't let it drift into implying otherwise.

`normalize_body()` lowercases, turns punctuation into spaces, and collapses whitespace runs. That
last step is what lets the two-word phrases match text like `act, now`.

## Conventions

- Flat top-level functions in `main.py`, no classes.
- Comments are casual and explain *why* a line exists. Match that voice rather than switching to
  formal docstrings in `main.py`; the test files do use short docstrings.
- Module-level constants in `CONSTANT_CASE` above the functions.
- Standard library plus `bs4` and `Levenshtein` only. Adding a dependency needs a real reason.

## Working on the heuristics

Any change to scoring, the word lists, the trusted sender table, or the thresholds needs a test. If
it is a new detection behavior, add an `.eml` fixture under `tests/fixtures/` rather than asserting
against a hand-built string — the fixtures are what catch parsing bugs.

Several existing tests pin exact scores (for example `test_impersonation_email_lands_in_the_suspicious_band`
expects 6.0). Changing a point value will move those numbers; update them deliberately and make sure
the new total still lands in the intended verdict band.

`test_authentication_header_does_not_disturb_the_other_checks` pins the three oldest fixtures at
0.0 / 2.5 / 6.0. Those fixtures carry no `Authentication-Results` header, so a new check that leaves
them alone should not move them. If one of those numbers shifts, a check started firing on mail it
shouldn't — find out why before editing the expected value.

## Gotchas worth knowing

- `extract_body()` returns the **first** `text/plain` part it finds, falling back to `text/html`
  through BeautifulSoup. Parts marked `Content-Disposition: attachment` are skipped — `with_attachment.eml`
  puts an attachment full of urgency words *before* the real body specifically to catch a regression here.
- `BeautifulSoup.get_text()` takes the separator as its first positional argument, not `strip`. It
  must be called as `get_text(separator=" ", strip=True)`; passing a bare `True` raises
  `AttributeError` on every HTML email.
- `.idea/` (PyCharm metadata) is tracked in git. That predates this file — leave it alone unless
  asked.

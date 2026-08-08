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

Verdict thresholds in `show_results()`: `<= 2.0` not suspicious, `<= 5.0` somewhat suspicious,
above 5.0 likely suspicious.

Both checks take an `indicators` list, append their human-readable findings to it in place, and
return only a float. Don't reintroduce returning the list — callers share one list.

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

## Gotchas worth knowing

- `extract_body()` returns the **first** `text/plain` part it finds, falling back to `text/html`
  through BeautifulSoup. Parts marked `Content-Disposition: attachment` are skipped — `with_attachment.eml`
  puts an attachment full of urgency words *before* the real body specifically to catch a regression here.
- `BeautifulSoup.get_text()` takes the separator as its first positional argument, not `strip`. It
  must be called as `get_text(separator=" ", strip=True)`; passing a bare `True` raises
  `AttributeError` on every HTML email.
- `.idea/` (PyCharm metadata) is tracked in git. That predates this file — leave it alone unless
  asked.

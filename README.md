# SkeptiScore

## A modular email parser to detect spam and phishing.

## Features

- Checks sender domains against a small list
- Detects possible lookalike domains
- Flags messages that claim to be a known company from an unfamiliar domain
- Scans message bodies for urgent language and phrasing
- Reads the SPF, DKIM and DMARC results the receiving mail server recorded
- Accepts an external scoring function, so a trained model can join in
- Reports warning signs alongside a score from 0 to 10.

## Requirements
- Python 3.x
- BeautifulSoup package (bs4)
- Levenshtein package

## Installation

Install the required dependencies:

```bash
pip install -r requirements.txt
```
## Usage
Pass the email file straight to the program:
```bash
python3 main.py samples/sample.eml
```
Or run it with no arguments and you will be prompted for a file name:
```bash
python3 main.py
```
```text
samples/sample.eml
```

Add `--quiet` to skip the banner and the progress pauses, which is handy for scripts:

```bash
python3 main.py samples/sample.eml --quiet
```

The program exits with status `0` on a successful scan and `1` if the file cannot be read.

## How it works
SkeptiScore currently checks for:
- Missing or unreadable sender addresses
- Suspicious sender domains that look like trusted ones
- Senders whose display name claims a company their domain doesn't belong to
- Urgent language in the message body
- Reported SPF, DKIM and DMARC failures

Points are added for each warning sign and the total is capped at 10. A total of 2 or less
reads as unlikely to be suspicious, up to 5 as somewhat suspicious, and above 5 as likely
suspicious.

## Email authentication

SkeptiScore reads the `Authentication-Results` header (falling back to `Received-SPF`) and scores
reported SPF, DKIM and DMARC failures. DMARC is weighted highest, because a DMARC failure means the
domain in the `From` line did not authenticate at all.

**This is not verification.** Nothing here checks a signature or queries DNS. The header is ordinary
text written by whichever mail server handled the message, and in a `.eml` file sitting on your disk
it can say absolutely anything. That is why:

- A reported **failure** adds points. Nobody forges a failure onto their own mail.
- A reported **pass** adds nothing at all. It is not evidence that a message is genuine.
- Only the **first** `Authentication-Results` header is read. That is the one your own mail server
  added; the ones below it came from hops further upstream that are easier to fake.

## Using a model

`--model` runs an external scoring function alongside the built-in checks:

```bash
python3 main.py samples/sample.eml --quiet --model models.example_scorer:score
```

The argument is `module:function`. The function gets the same arguments every built-in check gets and
returns a float:

```python
def score(message, indicators):
    # message   -- a parsed email.message.EmailMessage
    # indicators -- the shared list of findings; append to it to explain yourself
    return 1.5
```

`models/example_scorer.py` is a worked example of the interface. It is deliberately trivial and is
**not** a trained classifier — it exists to show the shape a real scorer needs. To use an actual
model, write a module that loads your vectorizer and estimator at import time and exposes a function
like the one above, then point `--model` at it. SkeptiScore itself takes on no machine learning
dependencies.

Whatever a model returns is clamped to at most 3.0 points so a third-party scorer cannot swamp the
built-in checks, and if it raises an exception the scan reports that and carries on without it.

## Running the tests

```bash
pip install -r requirements-dev.txt
pytest
```

The suite runs against real `.eml` files in `tests/fixtures/`, one per behavior being checked.

## Limitations
- This is a heuristic tool and will not have guaranteed results.
- Trusted sender coverage is VERY limited
- False positives and false negatives are possible.
- SPF, DKIM and DMARC results are read, not verified. Nothing checks a signature or queries DNS,
  so a forged `Authentication-Results` header will be taken at face value. See above.
- Please do not use this program in a production environment

## License
MIT License

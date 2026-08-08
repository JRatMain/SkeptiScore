# SkeptiScore

## A modular email parser to detect spam and phishing.

## Features

- Checks sender domains against a small list
- Detects possible lookalike domains
- Flags messages that claim to be a known company from an unfamiliar domain
- Scans message bodies for urgent language and phrasing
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

Points are added for each warning sign and the total is capped at 10. A total of 2 or less
reads as unlikely to be suspicious, up to 5 as somewhat suspicious, and above 5 as likely
suspicious.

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
- Nothing here verifies SPF, DKIM, or DMARC, so a forged header will not be caught.
- Please do not use this program in a production environment

## License
MIT License

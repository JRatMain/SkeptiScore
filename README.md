# SkeptiScore

## A modular email parser to detect spam and phishing.

## Features

- Checks sender domains against a small list
- Detects possible lookalike domains
- Scans message bodies for urgent or suspicious language
- Reports warning signs alongside a score from 1 to 10.

## Requirements
- Python 3.x
- BeautifulSoup package (bs4)
- Levenshtein package

## Installation

Install the required dependencies:

```bash
pip install -r installation.txt
```
## Usage
Simply run the program.
```bash
python3 main.py
```
You will be prompted to enter the name of an email file:

```text
sample.eml
```

## How it works
SkeptiScore currently checks for:
- Suspicious sender domains
- urgent language in the message body

## Limitations
- This is a heuristic tool and will not have guaranteed results.
- Trusted sender coverage is VERY limited
- False positives and false negatives are possible.
- Please do not use this program in a production environment

## License
MIT License
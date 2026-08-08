# parse command line options so the program can be run without sitting at a prompt
import argparse
# work with strings in Python
import string
# used to exit with a status code when something goes wrong
import sys
# Python email module to read emails. It's also possible to make them, but this won't be necessary here.
# Tools to extract email info
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr
from time import sleep

# tool to extract HTML info
from bs4 import BeautifulSoup
# determine how close two strings are to each other (assuming they're the same length)
import Levenshtein

# must be kept simple; I can't dedicate 80,000 lines for every company (sadly)
# plus i would get carpal tunnel just from typing all that... anyway...
# Constant variable; will not change
TRUSTED_SENDERS = {
    "paypal": ["paypal.com"],
    "microsoft": ["microsoft.com", "account.microsoft.com"],
    "amazon": ["amazon.com", "amazonaws.com"],
    "apple": ["apple.com", "icloud.com"],
}

# set of single words that imply urgency. "now" used to live here, but it shows up in far too much
# ordinary writing to be worth a point on its own, so it moved into the phrase list below.
URGENCY_WORDS = {
    "immediately", "urgent", "asap", "instantly",
    "critical", "emergency", "crucial", "dire", "pressing"
}

# phrases carry the urgency that single words can't. These are matched against the whole
# normalized body rather than word by word.
URGENCY_PHRASES = (
    "act now", "right away", "as soon as possible", "final notice",
    "verify your account", "account suspended", "last chance", "expires today",
)

# how close a domain has to be to a trusted one before we call it a lookalike. A distance of 0 is
# the real thing, and anything past 2 is a genuinely different domain rather than a typo.
MAX_LOOKALIKE_DISTANCE = 2


def greeting():
    # ASCII art made by ChatGPT.
    name = r"""
      _____ _               _   _  _____
     / ____| |             | | (_)/ ____|
    | (___ | | _____ _ __  | |_ _| (___   ___ ___  _ __ ___
     \___ \| |/ / _ \ '_ \ | __| |\___ \ / __/ _ \| '__/ _ \
     ____) |   <  __/ |_) || |_| |____) | (_| (_) | | |  __/
    |_____/|_|\_\___| .__/  \__|_|_____/ \___\___/|_|  \___|
                     | |
                     |_|

                         SkeptiScore
                         (c) 2026 Matthew Vrbka, MIT License
    """

    print(name)
    # A small word of warning: please DO NOT use this program in a sensitive production environment.
    # I will not be held responsible for any damage that may be caused by misuse of this program;
    # see the MIT license for more information.


def get_domain(addr):
    return addr.rsplit("@", 1)[-1].strip().lower()


def normalize_name(name):
    return "".join(character for character in name.lower() if character.isalnum())


# Checks whether the display name is claiming to be a given company. The name is free text, so
# "Microsoft Account" and "PayPal Service" both need to count as claiming to be that company --
# an exact match against the whole name would miss them.
def claims_to_be(company, from_name):
    name_tokens = {normalize_name(word) for word in from_name.split()}
    return company in name_tokens or company in normalize_name(from_name)


# First loads the sender address to compare it to a dictionary of known companies. If none match
# The Levenshtein distance will be calculated as well; minor differences in the message will give it a higher score
# compared to unknown senders
def check_sender(message, indicators):
    score = 0.0
    from_name, from_addr = parseaddr(message.get("From", ""))

    # A message with no readable sender is suspicious all by itself; real mail almost always has one.
    # Without this the rest of the checks would quietly score it a perfectly clean 0.
    if not from_addr or "@" not in from_addr:
        indicators.append("The message does not have a readable sender address.")
        return score + 2.0

    from_domain = get_domain(from_addr)

    # A sender that genuinely IS one of the trusted domains shouldn't be penalized for resembling itself.
    is_trusted_domain = any(from_domain in domains for domains in TRUSTED_SENDERS.values())

    for company, domains in TRUSTED_SENDERS.items():
        if not is_trusted_domain:
            for domain in domains:
                distance = Levenshtein.distance(from_domain, domain)
                # the length guard keeps two unrelated short domains from looking suspiciously close
                if 1 <= distance <= MAX_LOOKALIKE_DISTANCE and abs(len(from_domain) - len(domain)) <= 2:
                    # a single character off is a much stronger signal than two
                    score += 2.5 if distance == 1 else 1.5
                    indicators.append(f"Sender domain {from_domain} is very similar to trusted domain {domain}.")
                    # stop after one hit so microsoft.com and account.microsoft.com can't both score
                    break

        if claims_to_be(company, from_name):
            if from_domain not in domains:
                score += 3.0
                indicators.append(
                    f"Sender claims to be {company.title()} but uses the unfamiliar domain {from_domain}")

    return score


# extracts body information from the email message
def extract_body(message):
    if message.is_multipart():
        for part in message.walk():  # line autocomplete from pycharm is very helpful here!
            content_type = part.get_content_type()
            content_disposition = part.get("Content-Disposition", "")

            if "attachment" in content_disposition.lower():
                continue # ignore attachments like photos or PDF files
            if content_type == "text/plain": # return plaintext emails
                return part.get_content()
            if content_type == "text/html": #convert HTML into plaintext. we don't need HTML code.
                html = part.get_content()
                # the separator matters: without it "<b>urgent</b> and" collapses into
                # "urgentand" and the word check never sees it
                text = BeautifulSoup(html, "html.parser").get_text(separator=" ", strip=True)
                return text
    else:
        return message.get_content()
    return None


#normalize body text so punctuation doesn't mess with detection
def normalize_body(text):
    text = text.lower()
    translator = str.maketrans({char: " " for char in string.punctuation})
    # collapse the runs of whitespace the translation leaves behind, otherwise "act, now"
    # becomes "act  now" and the two-word phrases below never match
    return " ".join(text.translate(translator).split())


# Checks the message for words and phrases that imply urgency. If any are detected, it immediately adds
# to the total score, avoiding duplicate words.
def check_message(message, indicators):
    score = 0.0
    detected_words = set()
    body = extract_body(message)

    if not body:
        return score

    normalized = normalize_body(body)

    for word in normalized.split():
        if word in URGENCY_WORDS:
            if word in detected_words:
                continue
            score += 1.0
            indicators.append(f"{word} was detected in the message body.")
            detected_words.add(word)

    for phrase in URGENCY_PHRASES:
        if phrase in normalized:
            score += 1.0
            indicators.append(f"The phrase \"{phrase}\" was detected in the message body.")

    return score


# Messages that are unlikely to be spam/phishing attacks. Credibility may vary
def not_sus(indicators):
    print("It is unlikely this message is suspicious. Here are some possible indicators:")
    if not indicators:
        print("No suspicious qualities were detected.")
        return

    for indicator in indicators:
        print(indicator)


# Messages that have suspicious attributes (domain mismatch, urgent language, etc.)
# Again, credibility may vary; it might be real, it might not.
def maybe_sus(indicators):
    print("The message has some suspicious qualities. Here are some possible indicators:")
    for indicator in indicators:
        print(indicator)


# Messages that have too many suspicious attributes to ignore
def very_sus(indicators):
    print("This message is likely to be suspicious. Here are some possible indicators:")
    print()
    for indicator in indicators:
        print(indicator)


def show_results(final_score, indicators):
    # clamp once, up front, so the verdict below and the number we hand back always agree
    final_score = min(final_score, 10.0)
    print()
    print("RESULTS:")
    if final_score <= 2.0:
        not_sus(indicators)
    elif final_score <= 5.0:
        maybe_sus(indicators)
    else:
        very_sus(indicators)
    return final_score


def load_msg(file_name):
    with open(file_name, "rb") as msg:
        return BytesParser(policy=policy.default).parse(msg) # parses each byte and returns


def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        prog="skeptiscore",
        description="Score an email file for spam and phishing indicators.",
    )
    parser.add_argument(
        "email_file",
        nargs="?",
        help="path to the email file to check. If left out, you will be prompted for one.",
    )
    parser.add_argument(
        "-q", "--quiet",
        action="store_true",
        help="skip the banner and the progress pauses. Handy for scripts and tests.",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    if not args.quiet:
        greeting()

    file_name = args.email_file
    if not file_name:
        print("Enter the file name of the email you would like to check: ")
        file_name = input().strip()

    try:
        message = load_msg(file_name)
    except OSError as error:
        # a missing or unreadable file shouldn't throw a wall of traceback at the user
        print(f"Could not read '{file_name}': {error.strerror or error}")
        return 1

    # the pauses only exist to make the interactive run feel like it's doing something
    delay = 0 if args.quiet else 1

    indicators = []
    print()
    print("SkeptiScore will now check the email for suspicious contents. Please wait...")
    print("Checking sender identity...")
    score1 = check_sender(message, indicators)
    print("Done.")
    sleep(delay)
    print("Checking message contents...")
    score2 = check_message(message, indicators)
    print("Done.")
    sleep(delay)
    final_score = score1 + score2
    print("Determining final results...")
    final_score = show_results(final_score, indicators)
    print(f"The final SkeptiScore for this email is {final_score} out of 10.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

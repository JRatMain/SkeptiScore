# parse command line options so the program can be run without sitting at a prompt
import argparse
# lets --model pull in a scoring function that lives outside this file
import importlib
# pick the spf/dkim/dmarc results out of the authentication header
import re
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

# What a failed authentication check is worth. Only failures score: an Authentication-Results header
# is plain text that some other machine wrote, so in a saved .eml a "pass" is worth exactly nothing
# -- anyone can type one. A failure is different, because nobody forges a failure onto their own mail.
# dmarc weighs the most: it failing means the domain in the From line didn't authenticate at all.
AUTH_FAILURE_SCORES = {
    "dmarc": {"fail": 2.5, "permerror": 1.0},
    "dkim": {"fail": 1.5, "permerror": 0.5},
    "spf": {"fail": 1.5, "softfail": 0.5, "permerror": 0.5},
}

# the most a --model plugin is allowed to contribute. Someone else's scorer shouldn't be able to
# swamp the built in checks or push the total somewhere the verdict bands don't expect.
MODEL_MAX_POINTS = 3.0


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


# Digs the spf/dkim/dmarc verdict out of an Authentication-Results header. Mail servers write these
# in a loose format, so a small regex beats trying to parse the whole grammar.
def read_auth_result(header, method):
    found = re.search(rf"\b{method}\s*=\s*([a-z]+)", header, re.IGNORECASE)
    return found.group(1).lower() if found else None


# Reads the authentication results that the receiving mail server recorded.
#
# Worth being clear about what this does and doesn't do: it does NOT verify anything. It reads a
# header that some other machine wrote, and in a file sitting on your disk that header could say
# anything at all. That's why only failures score. We also read just the first of these headers --
# the topmost one is the one your own mail server added, and anything below it came from a hop
# further upstream that we have even less reason to trust.
def check_authentication(message, indicators):
    score = 0.0
    headers = message.get_all("Authentication-Results")
    header = headers[0] if headers else ""

    for method, results in AUTH_FAILURE_SCORES.items():
        result = read_auth_result(header, method)

        # some servers only report spf separately, in its own header
        if result is None and method == "spf":
            received_spf = message.get("Received-SPF", "")
            if received_spf:
                result = received_spf.strip().split()[0].lower()

        # nothing reported, or it passed. Either way there's nothing to add: a pass here is not
        # evidence that the mail is genuine, it just means we have no complaint to record.
        if result is None or result not in results:
            continue

        score += results[result]
        indicators.append(f"The mail server reported {method.upper()} {result} for this message.")

    return score


# Pulls in a scoring function from outside this file, so a trained model can join in without
# this project having to depend on any of the machine learning libraries itself. The spec looks
# like "package.module:function".
def load_model(spec):
    module_name, separator, attribute = spec.partition(":")
    if not separator or not module_name or not attribute:
        raise ValueError(f"expected a spec shaped like 'module:function', got '{spec}'")

    module = importlib.import_module(module_name)
    model = getattr(module, attribute, None)
    if model is None:
        raise AttributeError(f"'{module_name}' has no attribute '{attribute}'")
    if not callable(model):
        raise TypeError(f"'{spec}' is not callable")
    return model


# Runs a loaded model as though it were one more check. It gets the same (message, indicators)
# arguments every other check gets and returns a float, so there's no separate plugin concept to
# learn -- and whatever it returns gets clamped, because it isn't our code.
def check_model(model, message, indicators):
    score = float(model(message, indicators))
    if score < 0.0:
        return 0.0
    return min(score, MODEL_MAX_POINTS)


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
    parser.add_argument(
        "--model",
        metavar="MODULE:FUNCTION",
        help="an extra scoring function to run, for example models.example_scorer:score. "
             "It receives the parsed message and the indicator list and returns a float.",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)

    if not args.quiet:
        greeting()

    # sort the model out before anything else, so a typo in the spec doesn't surface only after
    # we've prompted for a file and scanned it
    model = None
    if args.model:
        try:
            model = load_model(args.model)
        except (ImportError, AttributeError, TypeError, ValueError) as error:
            print(f"Could not load the model '{args.model}': {error}")
            return 1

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
    final_score = check_sender(message, indicators)
    print("Done.")
    sleep(delay)
    print("Checking message contents...")
    final_score += check_message(message, indicators)
    print("Done.")
    sleep(delay)
    print("Checking authentication results...")
    final_score += check_authentication(message, indicators)
    print("Done.")
    sleep(delay)

    if model:
        print("Asking the model...")
        try:
            final_score += check_model(model, message, indicators)
        except Exception as error:
            # somebody else's code just ran. If it blew up, say so plainly and carry on with the
            # score the built in checks came up with rather than losing the whole scan.
            print(f"The model '{args.model}' failed and was ignored: {error}")
        print("Done.")
        sleep(delay)

    print("Determining final results...")
    final_score = show_results(final_score, indicators)
    print(f"The final SkeptiScore for this email is {final_score} out of 10.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

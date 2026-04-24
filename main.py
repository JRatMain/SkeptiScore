# determine how close a sender is to a well-known name


# Python email module to read emails. It's also possible to make them, but this won't be necessary here.
# Tools to extract email info
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr

from bs4 import BeautifulSoup
import Levenshtein

def greeting():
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
    # A word of warning: please DO NOT use this program in a sensitive production environment.
    # I will not be held responsible for any damage that may be caused by misuse of this program;
    # see the MIT license for more information.


def get_domain(addr):
    return addr.rsplit("@", 1)[-1].strip().lower()


def normalize_name(name):
    return "".join(character for character in name.lower() if character.isalnum())


# First loads the sender address to compare it to a dictionary of known companies. If none match
# It will add 2.0 to the score with a message of "unkown domain/sender"
# The Levenshtein distance will be calculated as well; minor differences in the message will give it a higher score
# compared to unknown senders
def check_sender(message, indicators):
    score = 0.0
    # must be kept simple; I can't dedicate 80,000 lines for every company (sadly)
    # plus i would get carpal tunnel just from typing this... anyway...
    # Constant variable; will not change
    TRUSTED_SENDERS = {
        "paypal": ["paypal.com"],
        "microsoft": ["microsoft.com", "account.microsoft.com"],
        "amazon": ["amazon.com", "amazonaws.com"],
        "apple": ["apple.com", "icloud.com"],
    }
    from_name, from_addr = parseaddr(message.get("From", ""))

    from_domain = get_domain(from_addr)

    return score, indicators

# extracts body information from the email message
def extract_body(file_name):
    if file_name.is_multipart():
        for part in file_name.walk():  # line autocomplete from pycharm is very helpful here!
            content_type = part.get_content_type()
            content_disposition = part.get("Content-Disposition")

            if "attachment" in content_disposition:
                continue
            if content_type == "text/plain":
                return part.getcontent()
            if content_type == "text/html":
                html = part.getcontent()
                text = BeautifulSoup(html, "html.parser").get_text()
                return text
    else:
        return file_name.get_content()
    return None


# Checks the message for words that imply urgency. If any are detected, it immediately adds to the
# total score.
def check_message(file_name, indicators):
    score = 0.0
    implications = { #list of words that imply urgency
        "words": ["immediately", "urgent", "asap", "now", "instantly",
        "critical", "emergency", "crucial", "dire", "pressing"]
    }
    body = extract_body(file_name)

    for word in body.split():
        if word in implications:
            score += 1.0
            list(indicators).append(f"{word} was detected in the message body.")

    return score, indicators


# Messages that are unlikely to be spam/phishing attacks. Credibility may vary
def not_sus(indicators):
    print("It is unlikely this message is suspicious. Here are some possible indicators:")
    for indicator in indicators:
        if len(indicator) == 0:
            print("No indicators of suspicious messages were found.")
            break
        print(indicator)


# Messages that have suspicious attributes (domain mismatch, urgent language, etc.)
# Again, credibility may vary; it might be real, it might not.
def maybe_sus(indicators):
    print("The message has some suspicious qualities. Here are some possible indicators:")
    for indicator in indicators:
        print(indicator)


# Messages that have too many suspicious attributes to ignore (
def very_sus(indicators):
    print("This message is likely very suspicious. Here are some possible indicators:")
    print()
    for indicator in indicators:
        print(indicator)


def show_results(final_score, indicators):
    print()
    print("RESULTS:")
    if final_score <= 2.0:
        not_sus(indicators)
    elif 5.0 >= final_score > 2.0:
        maybe_sus(indicators)
    elif final_score > 5.0:
        very_sus(indicators)


def load_msg(file_name):
    with open(file_name, "rb") as msg:
        return BytesParser(policy=policy.default).parse(msg) # parses each byte and returns


def main():
    print("Enter the file name of the email you would like to check: ")
    file_name = input().strip()
    message = load_msg(file_name)
    indicators = []
    print()
    print("SkeptiScore will now check the email for suspicious contents. Please wait...")
    print("Checking sender identity...")
    print(file_name)  #testing
    score1, indicators = check_sender(message, indicators)
    print("Done.")
    print("Checking message contents...")
    score2, indicators = check_message(message, indicators)
    print("Done.")
    final_score = score1 + score2
    print("Determining final results...")
    show_results(final_score, indicators)


if __name__ == "__main__":
    greeting()
    main()

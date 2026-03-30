# determine how close a sender is to a well-known name
import Levenshtein
# Python email module to read emails. It's also possible to make them, but this won't be necessary here.
import email
# Tools to extract email info
from email import policy
from email.parser import BytesParser
from email.utils import parseaddr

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

# TODO: create email parsing code to scan for phishing techniques
def check_sender(file_name, indicators):
    score = 0
    return score


def check_message(file_name, indicators):
    pass
    score = 0.0
    return score

def not_sus(indicators):
    print("It is unlikely this message is suspicious. Here are some possible indicators:")
    for indicator in indicators:
        if len(indicator) == 0:
            print("No indicators of suspicious messages were found.")
            break
        print(indicator)


def maybe_sus(indicators):
    print("The message has some suspicious qualities. Here are some possible indicators:")
    for indicator in indicators:
        print(indicator)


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
    elif final_score <= 5.0:
        maybe_sus(indicators)
    elif final_score > 5.0:
        very_sus(indicators)


def main():
    print("Enter the file name of the email you would like to check: ")
    file_name = open(input(), 'r')
    indicators = []
    print()
    print("SkeptiScore will now check the email for suspicious contents. Please wait...")
    print("Checking sender identity...")
    print(file_name) #testing
    score1 = check_sender(file_name, indicators)
    print("Done.")
    print("Checking message contents...")
    score2 = check_message(file_name, indicators)
    print("Done.")
    score2 = check_message(file_name, indicators)
    final_score = score1 + score2
    print("Determining final results...")
    show_results(final_score, indicators)


if __name__ == "__main__":
    greeting()
    main()
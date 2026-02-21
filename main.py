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
def main():
    print("Enter the file name of the email you would like to check: ")
    file_name = open(input(), 'r')
    print()
    print("SkeptiScore will now check the email for suspicious contents. Please wait...")
    print("Checking sender identity...")
    print(file_name) #testing


if __name__ == "__main__":
    greeting()
    main()
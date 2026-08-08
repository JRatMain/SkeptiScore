"""A worked example of the --model interface.

This is NOT a trained model and it is NOT machine learning. It is the smallest thing that
demonstrates the contract, so you can see the shape a real scorer needs before you go and build
one. It counts a couple of crude features and turns them into a number.

The contract is deliberately the same one every built-in check uses:

    score = scorer(message, indicators)

`message` is an email.message.EmailMessage, already parsed. `indicators` is the shared list of
human-readable findings -- append to it in place if you want your reasons shown to the user.
Return a float. main.py clamps whatever comes back to MODEL_MAX_POINTS, so a plugin can't run away
with the total, and it catches exceptions so a broken scorer can't take the whole scan down.

To plug in something real, write a module exposing a function with this signature, have it load
your vectorizer and estimator at import time, and point at it:

    python3 main.py mail.eml --quiet --model my_package.my_module:score
"""

# features we look at, and what each one is worth if present
FEATURE_POINTS = {
    "reply_to_mismatch": 1.0,
    "no_subject": 0.5,
    "many_recipients": 0.5,
}


def _domain(address):
    return address.rsplit("@", 1)[-1].strip().lower()


def extract_features(message):
    """Pull the handful of crude signals this example knows how to look at."""
    from email.utils import getaddresses, parseaddr

    features = set()

    _, from_addr = parseaddr(message.get("From", ""))
    _, reply_to = parseaddr(message.get("Reply-To", ""))
    # a reply address on a different domain than the sender is a classic redirect trick
    if from_addr and reply_to and _domain(from_addr) != _domain(reply_to):
        features.add("reply_to_mismatch")

    if not message.get("Subject", "").strip():
        features.add("no_subject")

    recipients = getaddresses(message.get_all("To", []) + message.get_all("Cc", []))
    if len(recipients) > 10:
        features.add("many_recipients")

    return features


def score(message, indicators):
    """Score a message and append the reasons. This is the entry point --model points at."""
    total = 0.0

    for feature in sorted(extract_features(message)):
        total += FEATURE_POINTS[feature]
        indicators.append(f"The example model noticed: {feature.replace('_', ' ')}.")

    return total

"""Name comparison for natural persons. Shared by the study and Pyodide."""

import unicodedata
from typing import NamedTuple

# ICAO Doc 9303-3 §6.A, pp. 24–26. Subset used for the spelling scenarios.
# Keep the two alternatives separate. UXX is outside this experiment.
SHORT = {
    **dict.fromkeys("àáâãäåāăą", "a"),
    **dict.fromkeys("çćč", "c"),
    **dict.fromkeys("èéêëęě", "e"),
    **dict.fromkeys("ìíîïı", "i"),
    **dict.fromkeys("ñńň", "n"),
    **dict.fromkeys("òóôõöő", "o"),
    **dict.fromkeys("śşš", "s"),
    **dict.fromkeys("ùúûüű", "u"),
    **dict.fromkeys("źżž", "z"),
    "æ": "ae", "ð": "d", "ğ": "g", "ł": "l", "ø": "oe", "ß": "ss", "ý": "y",
}
EXPANDED = {**SHORT, "ä": "ae", "ö": "oe", "ü": "ue"}


def spelling(name, expanded):
    table = EXPANDED if expanded else SHORT
    return "".join("i" if c == "İ" else table.get(c.lower(), c.lower()) for c in name)


# EPC288-23 v1.0, II.0, p. 2 gives examples, not an exhaustive table.
EXAMPLES = str.maketrans("üêâàöøäæåé", "ueaaooaaae")
# ø and æ are listed. The remaining non-decomposing letters are model
# choices, including ß -> ss. Keep the ICAO test generator independent.
SPECIAL = str.maketrans({"ø": "o", "æ": "ae", "ı": "i", "ł": "l",
                         "ß": "ss", "đ": "d", "ð": "d", "œ": "oe"})
TITLES = {"dr", "mr", "ms"}
MATCH, CLOSE, NO = "Match", "Close Match", "No Match"


def clean(name):
    words = []
    for token in unicodedata.normalize("NFC", name).split():
        word = "".join(c for c in token if c.isalnum())
        if word:
            words.append(word)
    while words and words[0].lower() in TITLES:
        words.pop(0)
    return " ".join(words)


def base_letters(name):
    decomposed = unicodedata.normalize("NFD", name.lower())
    letters = "".join(c for c in decomposed if not unicodedata.category(c).startswith("M"))
    return letters.translate(SPECIAL)


def normalize(name, ue=False, *, examples_only=False):
    letters = name.lower().translate(EXAMPLES) if examples_only else base_letters(name)
    # Apply equalities transitively and on both sides, including literal digraphs.
    pairs = {"aa", "ae", "ee", "oe"}
    if ue:
        pairs.add("ue")
    result = []
    for char in letters:
        if not result or result[-1] + char not in pairs:
            result.append(char)
    return "".join(result)


def distance(a, b):
    row = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        previous, row = row, [i]
        for j, y in enumerate(b, 1):
            row.append(min(row[-1] + 1, previous[j] + 1, previous[j-1] + (x != y)))
    return row[-1]


def jaro_winkler(a, b):
    if a == b:
        return 1.0
    radius = max(0, max(len(a), len(b)) // 2 - 1)
    used = [False] * len(b)
    matched = []
    for i, char in enumerate(a):
        for j in range(max(0, i - radius), min(len(b), i + radius + 1)):
            if not used[j] and char == b[j]:
                used[j] = True
                matched.append(char)
                break
    count = len(matched)
    if not count:
        return 0.0
    other = [c for c, hit in zip(b, used) if hit]
    swaps = sum(x != y for x, y in zip(matched, other)) / 2
    score = (count / len(a) + count / len(b) + 1 - swaps / count) / 3
    prefix = 0
    for x, y in zip(a[:4], b):
        if x != y:
            break
        prefix += 1
    return score + prefix * .1 * (1 - score) if score > .7 else score


def close_reason(left, right):
    # EPC II.2 a–d, p. 3. Thresholds and phonetic example are model choices.
    a, b = left.split(), right.split()
    if len(a) != len(b):
        return None
    changes = [(i, x, y) for i, (x, y) in enumerate(zip(a, b)) if x != y]
    if len(changes) != 1:
        return None
    position, x, y = changes[0]
    if position == 0 and len(y) == 1 and x.startswith(y):
        return "Initiale und unveränderter Nachname"
    if min(len(x), len(y)) < 3:
        return None
    if len(x) == len(y):
        diff = [(c, d) for c, d in zip(x, y) if c != d]
        if len(diff) == 2 and diff[0] == diff[1][::-1]:
            return "Zwei Buchstaben vertauscht"
    if x.replace("ph", "f", 1) == y or y.replace("ph", "f", 1) == x:
        return "Gleicher Laut im Modell (ph/f)"
    limit = 2 if min(len(x), len(y)) >= 8 else 1
    edits = distance(x, y)
    if edits <= limit:
        return ("Ein Zeichen weicht in einem Namensteil ab." if edits == 1
                else "Zwei Änderungen in einem langen Namensteil.")
    return None


class Result(NamedTuple):
    outcome: str
    left: str
    right: str
    reason: str


def compare(account, entry):
    """Return all decisions and the exact strings on which each was made."""
    account, entry = clean(account), clean(entry)
    if any(len(name.split()) < 2 for name in (account, entry)):
        raise ValueError("Bitte auf beiden Seiten Vor- und Nachnamen eingeben.")

    def decide(a, b, accept=False, detail="", original=None):
        if a == b:
            return Result(MATCH, a, b, "Die bereinigten Namen stimmen überein.")
        if accept:
            return Result(MATCH, a, b, detail)
        reason = close_reason(*(original or (a, b)))
        message = reason or "Kein Kriterium für eine geringe Abweichung erfüllt."
        return Result(CLOSE if reason else NO, a, b, f"{detail} {message}".strip())

    a, b = normalize(account), normalize(entry)
    edits = distance(a, b) if a != b else 0
    length = min(len(x.replace(" ", "")) for x in (a, b))
    score = jaro_winkler(a, b)
    return {
        "EPC": decide(a, b),
        "+ue": decide(normalize(account, True), normalize(entry, True)),
        "Examples": decide(normalize(account, examples_only=True),
                           normalize(entry, examples_only=True)),
        "Order": decide(" ".join(sorted(a.split())), " ".join(sorted(b.split())),
                        original=(a, b)),
        "Edit": decide(a, b, edits <= 1 and length >= 7,
                       f"Distanz {edits}, kürzere Länge {length}."),
        "JW": decide(a, b, score >= .95, f"Ähnlichkeit {score:.4f}.".replace(".", ",", 1)),
    }


def explain(account, entry):
    """Send only text and highlight flags across the Pyodide boundary."""
    import json
    from difflib import SequenceMatcher

    try:
        results = compare(account, entry)
    except ValueError as error:
        return json.dumps({"error": str(error)})

    rows = {}
    for key, (outcome, a, b, reason) in results.items():
        left, right = [], []
        for tag, i, j, k, end in SequenceMatcher(None, a, b).get_opcodes():
            left.append((a[i:j], tag != "equal"))
            right.append((b[k:end], tag != "equal"))
        rows[key] = [outcome, left, right, reason]
    return json.dumps({"rows": rows})

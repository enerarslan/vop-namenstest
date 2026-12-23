"""Optional rebuild from raw/cit_{de,tr,pl}_{given,family}.csv.

Wikidata snapshot, 2026-12-23. Top 1,000 per list before cleaning.
P27 country (Q183, Q43, Q36), P735 or P734 name item, P1705 native label.
The same label can occur on different items. Counts need not be disjoint.
"""

import csv
from pathlib import Path
from unicodedata import normalize

from rules import spelling
from study import GROUPS


def clean_list(rows):
    counts = {}
    for row in rows:
        name = normalize("NFC", row["name"].strip())
        if len(name) >= 2 and name.isalpha() and spelling(name, False).isascii():
            counts[name] = max(counts.get(name, 0), int(row["people"]))
    return sorted(counts.items())


if __name__ == "__main__":
    data = []
    for group in GROUPS:
        for part in ("given", "family"):
            path = Path("raw") / f"cit_{group}_{part}.csv"
            with path.open(encoding="utf-8-sig", newline="") as source:
                for name, count in clean_list(csv.DictReader(source)):
                    data.append((group, part, name, count))

    with open("names.csv", "w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["group", "part", "name", "weight"])
        writer.writerows(data)

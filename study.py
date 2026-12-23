"""Fixed design. All comparisons are paired across rules within a scenario.

Correction after seeing the first results: we had misread the EPC examples
as an exhaustive list. The baseline now reduces accents generally. Retain the
old interpretation as "Examples". The seed, sample and scenarios are unchanged.

DE, TR and PL are citizenship lists, selected for Latin characters covered by
ICAO 9303-3 §6.A (umlauts, Turkish I and cedilla, Polish stroke and ogonek).
Use every supported single word of at least two letters. NFC, merge identical
spellings by maximum count, never sum possibly overlapping Wikidata labels.

Primary contrast: EPC v1.0 model vs adding ue, by group. Estimate the share
of changed full names missing Match under the expanded ICAO spelling, and
the share of near neighbours getting Match. Close is a warning, not acceptance.
Draw given and family independently with replacement proportional to counts.
Keep only pairs changed by transliteration. Also test short vowels on those
same draws and family-first order alone (§3.4, surname as primary identifier,
exclude identical components). No mixture weights across spelling scenarios.

Negative control: two synthetic people share one component. Sample uniformly
from all unordered within-list pairs one raw edit apart (given or family),
draw the shared component by frequency. No transliteration on negatives.
Also census all newly merged spellings after adding ue, without an edit cap.
Report Wilson 95% intervals for simulation noise conditional on these lists.

Base rates use every candidate drawn before filtering, including rejected
ones, until N changed names have been collected. Split accepted neighbours by
the first step making them equal: base letters, listed digraphs, or neither.
These are spelling differences, not evidence about real identities.

Other rules separately relax the baseline by ignoring order, Levenshtein
<= 1 (>= 7 letters), or Jaro-Winkler >= .95.
"""

import csv
from collections import Counter, defaultdict
from itertools import accumulate, combinations
from math import sqrt
from random import Random

from rules import CLOSE, MATCH, NO, base_letters, compare, normalize, spelling

GROUPS = ("de", "tr", "pl")
SCENARIOS = ("expanded", "short", "reversed", "neighbour")
SEED = 9303
N = 5000


def load_names():
    lists = defaultdict(dict)
    with open("names.csv", encoding="utf-8", newline="") as source:
        for row in csv.DictReader(source):
            lists[row["group"], row["part"]][row["name"]] = int(row["weight"])
    return lists


def neighbours(names):
    # Deletions catch length changes. A shared hole catches substitutions.
    holes = defaultdict(list)
    for word in sorted(names):
        for i in range(len(word)):
            shorter = word[:i] + word[i+1:]
            if shorter in names and (i == 0 or word[i] != word[i-1]):
                yield shorter, word
            holes[i, shorter].append(word)
    for bucket in holes.values():
        yield from combinations(bucket, 2)


def new_collisions(names):
    buckets = defaultdict(list)
    for name in names:
        buckets[normalize(name, ue=True)].append(name)
    for bucket in buckets.values():
        for x, y in combinations(bucket, 2):
            if normalize(x) != normalize(y):
                yield x, y


def cases(group, lists, draws=None):
    rng = Random(f"{SEED}-{group}")
    parts = [lists[group, kind] for kind in ("given", "family")]
    weighted = [(list(part), list(accumulate(part.values()))) for part in parts]

    def draw(index):
        names, weights = weighted[index]
        return rng.choices(names, cum_weights=weights)[0]

    for _ in range(N):
        while True:
            name = f"{draw(0)} {draw(1)}"
            short = spelling(name, False)
            if draws is not None:
                draws["all"] += 1
                draws["special"] += not name.isascii()
                draws["ü"] += "ü" in name.lower()
            if short != name.lower():
                break
        yield "expanded", name, spelling(name, True)
        yield "short", name, short

    for _ in range(N):
        first, last = draw(0), draw(1)
        while first == last:
            first, last = draw(0), draw(1)
        yield "reversed", f"{first} {last}", f"{last} {first}"

    edges = [(i, x, y) for i, part in enumerate(parts) for x, y in neighbours(part)]
    for _ in range(N):
        i, x, y = rng.choice(edges)
        common = draw(1 - i)
        if i == 0:
            yield "neighbour", f"{x} {common}", f"{y} {common}"
        else:
            yield "neighbour", f"{common} {x}", f"{common} {y}"


def difference(account, entry):
    if base_letters(account) == base_letters(entry):
        return "base"
    if normalize(account) == normalize(entry):
        return "listed"
    return "other"


def simulate():
    counts = defaultdict(Counter)
    promoted = defaultdict(Counter)
    draws = defaultdict(Counter)
    accepted = defaultdict(Counter)
    lists = load_names()
    for group in GROUPS:
        for scenario, account, entry in cases(group, lists, draws[group]):
            results = compare(account, entry)
            kind = difference(account, entry) if scenario == "neighbour" else None
            for rule, result in results.items():
                counts[group, scenario, rule][result.outcome] += 1
                if kind is not None and result.outcome == MATCH:
                    accepted[group, rule][kind] += 1
            base = results["EPC"].outcome
            if base != MATCH and results["+ue"].outcome == MATCH:
                promoted[group, scenario][base] += 1
    return counts, promoted, draws, accepted


def errors(scenario, counts):
    return counts[MATCH] if scenario == "neighbour" else counts[CLOSE] + counts[NO]


def interval(k, n=N):
    z = 1.959963984540054  # Two-sided 95% Wilson score interval.
    center = (k + z*z/2) / (n + z*z)
    half = z * sqrt(k*(1-k/n) + z*z/4) / (n + z*z)
    return max(0, center-half), min(1, center+half)

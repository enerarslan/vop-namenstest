import json
from itertools import combinations
from pathlib import Path

import pytest

from prepare import clean_list
from rules import CLOSE, MATCH, NO, compare, distance, explain, jaro_winkler, normalize, spelling
from study import (GROUPS, N, SCENARIOS, cases, difference, errors, interval,
                   load_names, neighbours, simulate)


def test_literal_equivalences_and_unintended_mergers():
    for variants in ("ü u", "ö o ø oe", "ä a æ ae å aa à â", "é e ee ê"):
        assert len({normalize(v) for v in variants.split()}) == 1
    assert compare("Dr. Jörg Jäger", " JOERG   JAEGER ")["EPC"].outcome == MATCH
    assert compare("Ali Oezturk", "Ali Ozturk")["EPC"].outcome == MATCH
    for a, b in [("Anna Mu\u0308ller", "Anna Mueller"), ("Paul Baur", "Paul Bauer")]:
        result = compare(a, b)
        assert result["EPC"].outcome == CLOSE
        assert result["+ue"].outcome == MATCH
    assert normalize("Joel Michael Manuel Samuel", True) == "jol michal manul samul"
    assert normalize("Manuel Samuel") == "manuel samuel"


def test_person_rules_and_thresholds():
    for entry in ("J. Müller", "Jürgne Müller", "Jürgen Muller"):
        expected = MATCH if entry == "Jürgen Muller" else CLOSE
        assert compare("Jürgen Müller", entry)["EPC"].outcome == expected
    assert compare("Stephan Bauer", "Stefan Bauer")["EPC"].outcome == CLOSE
    assert compare("Li Yang", "Lu Yang")["EPC"].outcome == NO
    result = compare("Jürgen Müller", "Müller, Jürgen")
    assert result["EPC"].outcome == NO
    assert result["Order"].outcome == MATCH
    assert jaro_winkler("MARTHA", "MARHTA") == pytest.approx(.96111111)
    assert compare("Anna Bauer", "Anna Baur")["Edit"].outcome == MATCH
    assert compare("Li Yang", "Lu Yang")["Edit"].outcome == NO


def test_icao_spelling_scenarios():
    assert spelling("İĞDIR Şahin Yılmaz", False) == "igdir sahin yilmaz"
    assert spelling("Gülşen Öztürk", True) == "guelsen oeztuerk"
    assert spelling("Łódź Dąbrowski Weiß", True) == "lodz dabrowski weiss"


def test_general_cleanup_in_both_directions():
    for original, plain in [("Şahin", "Sahin"), ("Yılmaz", "Yilmaz"), ("Łukasz", "Lukasz"),
                            ("Dąbrowski", "Dabrowski"), ("Dağ", "Dag"), ("Çelik", "Celik"),
                            ("Zieliński", "Zielinski"), ("Weiß", "Weiss"), ("Đan", "Dan")]:
        for x, y in [(original, plain), (plain, original)]:
            result = compare("Anna " + x, "Anna " + y)
            assert result["EPC"].outcome == MATCH
            assert result["Examples"].outcome != MATCH
    for original, expanded, status in [("Jörg", "Joerg", MATCH), ("Müller", "Mueller", CLOSE)]:
        for x, y in [(original, expanded), (expanded, original)]:
            assert compare("Anna " + x, "Anna " + y)["EPC"].outcome == status
    assert normalize("Søren") == normalize("Soeren") == normalize("Soren")


def test_neighbour_categories_do_not_count_the_same_pair_twice():
    assert difference("Ayşe", "Ayse") == "base"
    assert difference("Jo", "Joe") == "listed"
    assert difference("Bauer", "Baur") == "other"


def test_browser_explanation_preserves_the_compared_text():
    assert "error" in json.loads(explain("Dr.", "Anna Baur"))
    rows = json.loads(explain("Anna Müller", "Anna Mueller"))["rows"]
    assert list(rows) == ["EPC", "+ue", "Examples", "Order", "Edit", "JW"]
    outcome, left, right, _ = rows["EPC"]
    assert outcome == CLOSE
    assert "".join(text for text, _ in left) == "anna muller"
    assert [text for text, changed in right if changed] == ["e"]
    assert rows["+ue"][1] == rows["+ue"][2]


def test_label_deduplication_and_neighbour_sampling_frame():
    rows = [{"name": n, "people": k} for n, k in
            [("Łukasz", 15), ("Łukasz", 9), ("Иван", 6), ("Anna Maria", 5)]]
    assert clean_list(rows) == [("Łukasz", 15)]
    names = {"Miller", "Müller", "Miler", "Muller", "Mueller", "Bauer", "Baur"}
    expected = [sorted(pair) for pair in combinations(names, 2) if distance(*pair) == 1]
    assert sorted(sorted(pair) for pair in neighbours(names)) == sorted(expected)
    lists = load_names()
    added = [(x, y) for part in ("given", "family")
             for x, y in neighbours(lists["de", part])
             if normalize(x) != normalize(y) and normalize(x, True) == normalize(y, True)]
    assert added == [("Baur", "Bauer")]


def test_scenarios_do_not_mix_people_and_spellings():
    lists = load_names()
    for group in GROUPS:
        for scenario, account, entry in cases(group, lists):
            first, last = account.split()
            assert first in lists[group, "given"] and last in lists[group, "family"]
            assert entry.lower() != account.lower()
            if scenario == "neighbour":
                given, family = entry.split()
                assert given in lists[group, "given"] and family in lists[group, "family"]
                assert (first == given) != (last == family)
                assert distance(first, given) + distance(last, family) == 1
            if scenario == "expanded" and normalize(account) != normalize(entry):
                assert "ü" in account.lower()
                if group == "pl":
                    assert last == "Müller"
            if scenario == "reversed":
                assert entry == f"{last} {first}"


def test_readme_against_paired_results():
    counts, promoted, draws, accepted = simulate()
    readme = Path("README.md").read_text(encoding="utf-8")
    n = f"{N:,}".replace(",", ".")
    assert f"{n} geänderte Namen" in readme and f"je {n} Paare" in readme

    def percent(k, total=N):
        if 0 < 100*k/total < 0.1:
            return "< 0,1 %"
        return f"{100*k/total:.1f} %".replace(".", ",")

    for group in GROUPS:
        for rule in ("EPC", "+ue", "Examples", "Order", "Edit", "JW"):
            for scenario in SCENARIOS:
                assert counts[group, scenario, rule].total() == N
            assert accepted[group, rule].total() == counts[group, "neighbour", rule][MATCH]
        for scenario in SCENARIOS:
            gain = counts[group, scenario, "+ue"][MATCH] - counts[group, scenario, "EPC"][MATCH]
            assert gain == promoted[group, scenario].total()

        k = errors("expanded", counts[group, "expanded", "EPC"])
        low, high = interval(k)
        assert low < k/N < high
        assert f"{group.upper()} bei {percent(k)}" in readme
        assert counts[group, "expanded", "+ue"][MATCH] == N
        assert counts[group, "short", "EPC"][MATCH] == N
        # "Almost every false alarm is a name with ü, and the other way round."
        assert abs(k - draws[group]["ü"]) <= 0.005 * k + 1
        sample = draws[group]
        total = sample["all"]
        assert sample["special"] == N
        assert 0 < sample["ü"] <= N < total
        size = f"{total:,}".replace(",", ".")
        assert (f"| {group.upper()} | {size} | {percent(sample['special'], total)} | "
                f"{percent(sample['ü'], total)} |") in readme
        split = accepted[group, "+ue"]
        assert split["other"] == promoted[group, "neighbour"].total()
        assert (f"| {group.upper()} | {split['base']} | {split['listed']} | "
                f"{split['other']} |") in readme
    before = accepted["de", "EPC"].total()
    after = accepted["de", "+ue"].total()
    assert f"von {before} auf {after}" in readme
    fuzzy = [percent(errors(s, counts["de", s, "JW"])) for s in ("expanded", "neighbour")]
    assert f"in DE auf {fuzzy[0]}" in readme and f"{fuzzy[1]} der ähnlichen Paare" in readme
    assert not promoted["tr", "neighbour"] and not promoted["pl", "neighbour"]

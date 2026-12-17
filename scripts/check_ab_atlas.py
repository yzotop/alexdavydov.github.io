"""Check local Atlas evidence links and arithmetic. No network or model calls."""
import json
import math
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

ATLAS = Path(__file__).resolve().parents[1] / "ai-first/workshop/projects/ab-atlas"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_result(row, where, counts):
    def compare(field, value):
        stored = row.get(field)
        require(stored is not None and math.isclose(stored, value, rel_tol=1e-9, abs_tol=1e-9),
                f"{where}: {field} is {stored}, expected {value}")

    if any(row.get(key) is not None for key in ("base_events", "variant_events")):
        for arm, field in (("base", "baseline"), ("variant", "treatment")):
            n, events = row.get(arm + "_n"), row.get(arm + "_events")
            require(n and events is not None and 0 <= events <= n, f"{where}: invalid {arm} counts")
            compare(field, events / n)
        counts["event_pairs"] += 1

    base, test = row.get("baseline"), row.get("treatment")
    if base is None or test is None:
        require(row.get("reported"), f"{where}: missing results")
        counts["without_numeric_pair"] += 1
        return
    compare("absolute", (test - base) * (100 if row["unit"] == "п.п." else 1))
    counts["absolute"] += 1
    if base:
        compare("relative_pct", (test - base) * 100 / base)
        counts["relative"] += 1
    else:
        require(row.get("relative_pct") is None, f"{where}: relative change from zero")


def check():
    cards = json.loads((ATLAS / "cases.json").read_text(encoding="utf-8"))
    by_id = {card["id"]: card for card in cards}
    require(cards and len(by_id) == len(cards), "empty catalog or duplicate IDs")
    kinds, counts = Counter(), Counter()
    reports = set()
    for cid, card in by_id.items():
        require(card["source"] and card["locator"], f"{cid}: missing citation")
        analyses = card.get("analyses", [])
        kinds.update({a["kind"] for a in analyses})
        counts["analysed"] += bool(analyses)
        counts["reports"] += len(analyses)
        counts["memo_flag_diff"] += bool(card.get("has_review")) != any(
            a["kind"] == "memo" for a in analyses)
        for report in analyses:
            path = ATLAS / urlsplit(report["href"]).path
            require(path.is_file(), f"{cid}: missing {path}")
            reports.add(path)
        counts["without_window"] += not card.get("window")
        counts["without_unit"] += not card.get("unit")
        counts["without_split"] += not card.get("planned_split")
        counts["without_results"] += not card["results"]
        for i, row in enumerate(card["results"]):
            check_result(row, f"{cid} results[{i}]", counts)
    for directory in ("independent-checks", "reviews", "goal-clarification"):
        for page in (ATLAS / directory).glob("*.html"):
            require(page.name == "index.html" or page in reports, f"unlinked report: {page}")
    scenarios = json.loads((ATLAS / "practice/scenarios.json").read_text(encoding="utf-8"))
    for scenario in scenarios:
        cid = scenario["id"]
        card = by_id[cid]
        require(card["source"] == scenario["source"], f"{cid}: practice citation mismatch")
        require(card["practice_url"] == f"practice/?case={cid}", f"{cid}: practice link")
        require(any("../" + a["href"] == scenario["review_href"] for a in card["analyses"]),
                f"{cid}: practice review mismatch")
    print(json.dumps(dict(cards=len(cards), sources=len({c["source"] for c in cards}),
                          practice=len(scenarios), kinds=kinds, counts=counts),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    check()

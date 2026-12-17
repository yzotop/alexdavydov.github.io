"""Check the English replay against a local checkout of yzotop/ab-factory-demo.

Run with Python 3.10+, passing the path to a trusted AB Factory checkout at
69fd876029b1d142186504224b61c499882efd68. No server or model calls required.
"""
import json
from pathlib import Path
import re
import sys

SITE = Path(__file__).resolve().parents[1] / "engineering"
REPLAY = SITE / "experiment-reviewer"


def check(factory):
    sys.path.insert(0, str(factory))
    from reviewer.server import SCENARIOS, evaluate

    page = (REPLAY / "index.html").read_text(encoding="utf-8")
    script = (REPLAY / "review.js").read_text(encoding="utf-8")
    runs, _ = json.JSONDecoder().raw_decode(script.split("const runs = ", 1)[1])
    options = re.findall(r'<option value="([^"]+)"', page)
    assert set(options) == set(runs) == set(SCENARIOS)
    assert len(options) == 5
    memo = (factory / "research/memo-v1/meeting.txt").read_text(encoding="utf-8")
    for key in options:
        output = evaluate(dict(case="case_025", scenario=key, periods=4, text=memo))
        packet, report = output["packet"], output["report"]
        a, b = packet["rows"]
        weeks = [float(b["revenue_effect_relative"]) * 100]
        for period in packet.get("followup", {}).values():
            weeks.append(float(period["rows"][1]["revenue_effect_relative"]) * 100)
        dau = round((int(b["dau"]) / int(a["dau"]) - 1) * 100, 6) if "dau" in a else None
        expected = dict(
            claims=[x["status"] for x in report["findings"]],
            rule=report["rollout_check"]["status"],
            weeks=[round(w, 6) for w in weeks],
            dau=dau,
        )
        assert runs[key] == expected, (key, expected, runs[key])
    original = runs["original"]
    assert re.findall(r'data-status="([^"]+)"', page) == original["claims"] + [original["rule"]]

    summary = factory / "research/memo-benchmark-v1/summary.json"
    scores = json.loads(summary.read_text(encoding="utf-8"))["test"]
    for key in ("end_to_end", "missed_errors", "false_alarms"):
        row = scores[key]
        assert f'<dd>{row["count"]} / {row["total"]}</dd>' in page, key
    home = (SITE / "index.html").read_text(encoding="utf-8")
    study = json.loads(home.split('id="measurements" type="application/json">')[1].split("</script>")[0])
    for title, matched, missed in study["memo"]:
        row = scores["by_design"][title.lower()]
        assert (matched, matched + missed) == (row["correct"], row["total"])
    print("Five scenario snapshots, default review and memo benchmark agree with AB Factory.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 scripts/check_experiment_reviewer.py PATH_TO_AB_FACTORY")
    check(Path(sys.argv[1]).resolve())

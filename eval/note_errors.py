"""List every rule-detected error in the Qwen2.5-7B notes, one row each, for the team to check by hand.

Rules (S section, first match wins): repeated sentence (>= 4 words, already in the same note), broken
contraction ("did n't"), filler ("uh"/"um"). The wrong blood pressures are not detected here: compare
each value spoken in the transcript with the note.

`team_category` and `team_comment` are empty on purpose: a team member reads the note and fills them in.
An existing file is never overwritten.

    python -m eval.note_errors      ->  results/note_errors_to_check.csv
"""
import csv
import json
import re
from pathlib import Path

from notes.compare_notes import sentences

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "results" / "note_errors_to_check.csv"


def errors(s_section):
    seen = set()
    for i, sent in enumerate(sentences(s_section), 1):
        low = sent.lower()
        key = tuple(re.findall(r"[a-z0-9]+", low))
        if len(key) >= 4 and key in seen:
            yield i, "repeated sentence", sent
            continue
        seen.add(key)
        if re.search(r"\s+n't\b", low):
            yield i, "broken contraction", sent
        elif re.search(r"\b(uh|um)\b", low):
            yield i, "filler", sent


def main():
    if OUT.exists():
        raise SystemExit(f"{OUT} exists; delete it first if you want a fresh list")
    rows = []
    for cond in ("predicted", "rolsuz"):
        for path in sorted((ROOT / "notes" / "final_outputs").glob(f"*_{cond}.json")):
            for i, rule, sent in errors(json.loads(path.read_text(encoding="utf-8"))["S"]):
                rows.append({"dialogue": path.name.split("_")[0], "input": "no labels" if cond == "rolsuz" else "predicted labels",
                             "sentence_no": i, "rule": rule, "sentence": sent, "team_category": "", "team_comment": ""})
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

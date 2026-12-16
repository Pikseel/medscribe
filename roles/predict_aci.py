"""Predicted-role inputs for the note experiment (final plan: "predicted vs gold roles into the note").

Fills the ``role`` / ``role_prob`` fields with assign_roles() while keeping ``gold_role``, so the
notes module can run the same dialogue with role_field="role" (predicted) and "gold_role" (gold):

  roles/predicted/aci_00X.json        the three dialogues of notes/data (mid-project experiment)
  roles/predicted/test/D2NXXX.json    the 40 frozen ACI-Bench test dialogues (final experiment)

Speakers are anonymised as A/B exactly like notes/build_aci_data.py (A = [doctor] tag). The role
model never sees those names. results/kisi2_predicted_roles_summary.json lists, per dialogue,
whether predicted and gold roles agree. Where they disagree on the test set, the gold tags of
ACI-Bench are wrong (see results/kisi2_error_review.md), so "predicted" is then the cleaner input.

    python -m roles.train_roles      (once)
    python -m roles.predict_aci
"""
from __future__ import annotations

import copy
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from common.format import check_format, save  # noqa: E402
from eval.role_eval import load as load_split  # noqa: E402,F401  (downloads the test CSV if missing)
from notes.build_aci_data import convert  # noqa: E402
from roles.assign_roles import assign_roles  # noqa: E402

OUT = ROOT / "roles" / "predicted"
TEST_CSV = ROOT / "eval" / "data" / "clinicalnlp_taskB_test1.csv"


def agreement(d: dict) -> dict:
    segs = d["segments"]
    same = sum(s["role"] == s["gold_role"] for s in segs)
    probs = {s["speaker"]: s["role_prob"] for s in segs}
    return {"segments": len(segs), "agree": same, "agreement": round(same / len(segs), 4),
            "p_doctor": probs}


def main() -> None:
    summary = {"notes_data": {}, "test": {}}
    OUT.mkdir(parents=True, exist_ok=True)
    for path in sorted((ROOT / "notes" / "data").glob("aci_*.json")):
        d = assign_roles(copy.deepcopy(json.loads(path.read_text(encoding="utf-8"))))
        save(d, OUT / path.name)
        summary["notes_data"][path.stem] = agreement(d)

    load_split("test")
    (OUT / "test").mkdir(exist_ok=True)
    with TEST_CSV.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            eid = row["encounter_id"]
            d = convert(eid, eid, row["dialogue"], row["note"], source="aci-bench-test1")
            d = assign_roles(d)
            check_format(d)
            save(d, OUT / "test" / f"{eid}.json")
            summary["test"][eid] = agreement(d)

    disagree = [k for k, v in summary["test"].items() if v["agreement"] < 1]
    summary["test_dialogues"] = len(summary["test"])
    summary["test_dialogues_where_predicted_differs_from_gold"] = disagree
    out = ROOT / "results" / "kisi2_predicted_roles_summary.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print({k: v["agreement"] for k, v in summary["notes_data"].items()})
    print(f"test: {len(summary['test'])} dialogues, predicted != gold in {disagree}")


if __name__ == "__main__":
    main()

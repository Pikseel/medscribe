"""Role assignment beyond clean ACI-Bench text (Person 2, final plan: "roles on diarized ASR output").

Data: PriMock57 (Korfiatis et al., ACL 2022; CC BY 4.0) - 57 mock GP consultations with
separate, time-stamped doctor and patient transcripts (TextGrid). The role model was trained
only on ACI-Bench, so every PriMock57 number is out-of-domain (UK GP, natural casing, fillers).

The system under test is the production function roles.assign_roles.assign_roles() with the
committed training recipe (python -m roles.train_roles). Four measurements:

  A  full gold transcripts, speaker level: assign_roles vs the two rule baselines of eval/role_eval.py
  B  only the first 1 / 2 / 3 / 5 minutes (short dialogues, the demo and ASR setting), and
     only the first 2 / 4 / 6 / 10 / 20 utterances (B2) to find where pooling breaks
  C  simulated diarization on the first 5 minutes: each utterance's speaker label is flipped
     with Person 1's measured error rates (asr/README.md: 12.2 % for < 1 s, 3.3 % otherwise)
     and with 2x / 4x / 6x those rates, 20 noise seeds each. Simplification: errors are
     independent per utterance and segment boundaries stay the gold ones.
  D  real ASR + diarization output: asr/asr_001.json (WhisperX + pyannote, Person 1),
     day1_consultation01 first 3 minutes; gold role per segment by largest time overlap
     with the gold doctor/patient intervals. n = 1 conversation, illustrative only.

Utterance role accuracy = share of utterances whose assigned role equals the gold role of the
person who actually spoke; it includes diarization errors. Mapping accuracy = the diarized
cluster that holds most of the doctor's speech received "Doctor".

    python -m roles.train_roles            (once, creates the model)
    python -m eval.primock_role_eval       (writes results/kisi2_primock_role_eval.json)
"""
import copy
import json
import random
import re
import shutil
import ssl
import sys
import urllib.request
import warnings
from pathlib import Path
from statistics import mean

import certifi

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.role_eval import YOU, boot_ci  # noqa: E402
from roles.assign_roles import assign_roles  # noqa: E402

RAW = ROOT / "eval" / "data" / "primock57"
BASE = "https://raw.githubusercontent.com/babylonhealth/primock57/main/transcripts/"
CONSULTATIONS = [f"day{d}_consultation{c:02d}" for d, n in ((1, 15), (2, 10), (3, 10), (4, 10), (5, 12))
                 for c in range(1, n + 1)]
P_FLIP_SHORT, P_FLIP_LONG, SHORT_S = 0.122, 0.033, 1.0
NOISE_SEEDS = range(20)
MINUTES = (1, 2, 3, 5)
FIRST_K = (2, 4, 6, 10, 20)
NOISE_MULT = (1, 2, 4, 6)   # 1x = measured rates; 6x short = 0.5 cap (pure chance on short turns)

INTERVAL = re.compile(r'xmin = ([\d.]+)\s*\n\s*xmax = ([\d.]+)\s*\n\s*text = "(.*?)"\s*\n', re.S)
TAGS = re.compile(r"<[^>]*>")


def fetch(name):
    path = RAW / name
    if not path.exists():
        RAW.mkdir(parents=True, exist_ok=True)
        ctx = ssl.create_default_context(cafile=certifi.where())
        with urllib.request.urlopen(BASE + name, context=ctx) as r, path.open("wb") as f:
            shutil.copyfileobj(r, f)
    return path.read_text(encoding="utf-8")


def clean(text):
    text = TAGS.sub(" ", text.replace('""', '"'))
    return re.sub(r"\s+", " ", text).strip()


def load_consultation(cid):
    """Gold utterances (role, start, end, text) of both channels, in time order."""
    utts = []
    for role in ("doctor", "patient"):
        body = fetch(f"{cid}_{role}.TextGrid").split("intervals [1]", 1)[1]
        for xmin, xmax, text in INTERVAL.findall("intervals [1]" + body):
            text = clean(text)
            if re.search(r"[A-Za-z]", text):
                utts.append((role.capitalize(), float(xmin), float(xmax), text))
    return sorted(utts, key=lambda u: u[1])


def to_dialogue(cid, utts, speakers):
    return {"dialogue_id": cid, "source": "primock57", "reference_note": None,
            "segments": [{"id": i, "start": round(s, 2), "end": round(e, 2), "speaker": spk,
                          "gold_role": r, "role": None, "role_prob": None, "text": t}
                         for i, ((r, s, e, t), spk) in enumerate(zip(utts, speakers))]}


def run_system(cid, utts, speakers):
    """assign_roles on diarized labels -> (utterance role accuracy, mapping correct)."""
    d = assign_roles(to_dialogue(cid, utts, speakers))
    segs = d["segments"]
    acc = sum(s["role"] == s["gold_role"] for s in segs) / len(segs)
    doc_time = {}
    for s in segs:
        if s["gold_role"] == "Doctor":
            doc_time[s["speaker"]] = doc_time.get(s["speaker"], 0) + (s["end"] - s["start"])
    doc_cluster = max(doc_time, key=doc_time.get)
    role_of = {s["speaker"]: s["role"] for s in segs}
    return acc, int(role_of[doc_cluster] == "Doctor")


def gold_speakers(utts):
    return ["SPEAKER_00" if r == "Doctor" else "SPEAKER_01" for r, *_ in utts]


def first_speaker(utts):
    return utts[0][0] == "Doctor"


def you_ratio(utts):
    rate = {}
    for role in ("Doctor", "Patient"):
        doc = " ".join(t.lower() for r, _, _, t in utts if r == role)
        rate[role] = len(YOU.findall(doc)) / max(len(doc.split()), 1)
    return rate["Doctor"] > rate["Patient"]


def summary(values):
    lo, hi = boot_ci(values)
    flat = [v for x in values for v in (x if isinstance(x, list) else [x])]
    return {"accuracy": sum(flat) / len(flat), "ci95": [lo, hi], "n": len(values)}


def overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def real_asr():
    asr = json.loads((ROOT / "asr" / "asr_001.json").read_text(encoding="utf-8"))
    gold = load_consultation("day1_consultation01")
    d = assign_roles(copy.deepcopy(asr))
    rows = []
    for s in d["segments"]:
        ov = {"Doctor": 0.0, "Patient": 0.0}
        for r, g0, g1, _ in gold:
            ov[r] += overlap(s["start"], s["end"], g0, g1)
        if max(ov.values()) > 0:
            rows.append((s["speaker"], s["role"], max(ov, key=ov.get), s["end"] - s["start"]))
    acc = sum(r == g for _, r, g, _ in rows) / len(rows)
    spk_roles = {spk: role for spk, role, _, _ in rows}
    short = [(r == g) for _, r, g, dur in rows if dur < SHORT_S]
    return {"dialogue": "asr/asr_001.json (day1_consultation01, first 3 min)",
            "assigned": spk_roles, "segments_with_gold": len(rows),
            "utterance_role_accuracy": acc,
            "short_segments_accuracy": sum(short) / len(short) if short else None,
            "n_short_segments": len(short),
            "note": "Errors here come from diarization, not from the role decision, when both speakers are mapped correctly."}


def main():
    warnings.simplefilter("ignore", RuntimeWarning)
    data = {cid: load_consultation(cid) for cid in CONSULTATIONS}
    out = {"dataset": "PriMock57 transcripts (CC BY 4.0)", "consultations": len(data),
           "utterances": sum(map(len, data.values())), "system": "roles.assign_roles (TF-IDF + LR, trained on ACI-Bench train)"}

    # A: full transcripts, speaker level
    a = {"assign_roles": [], "first_speaker": [], "you_ratio": []}
    errors = []
    for cid, utts in data.items():
        _, ok = run_system(cid, utts, gold_speakers(utts))
        a["assign_roles"].append(ok)
        if not ok:
            errors.append(cid)
        a["first_speaker"].append(int(first_speaker(utts)))
        a["you_ratio"].append(int(you_ratio(utts)))
    out["A_full_transcript_speaker_accuracy"] = {k: summary(v) for k, v in a.items()}
    out["A_full_transcript_speaker_accuracy"]["assign_roles"]["errors"] = errors

    # B: truncated
    out["B_first_minutes"] = {}
    for m in MINUTES:
        oks, errs = [], []
        for cid, utts in data.items():
            cut = [u for u in utts if u[1] < 60 * m]
            if len({r for r, *_ in cut}) < 2:
                continue
            _, ok = run_system(cid, cut, gold_speakers(cut))
            oks.append(ok)
            if not ok:
                errs.append(cid)
        out["B_first_minutes"][f"{m}_min"] = {**summary(oks), "errors": errs,
                                              "mean_words": None}
        out["B_first_minutes"][f"{m}_min"]["mean_words"] = round(mean(
            sum(len(u[3].split()) for u in utts if u[1] < 60 * m) for utts in data.values()))

    # B2: first K utterances only (where does pooling stop being enough?)
    out["B2_first_utterances"] = {}
    for k in FIRST_K:
        oks, errs = [], []
        for cid, utts in data.items():
            cut = utts[:k]
            if len({r for r, *_ in cut}) < 2:
                continue
            _, ok = run_system(cid, cut, gold_speakers(cut))
            oks.append(ok)
            if not ok:
                errs.append(cid)
        out["B2_first_utterances"][f"{k}_utts"] = {**summary(oks), "errors": errs}

    # C: simulated diarization noise on the first 5 minutes, at 1x (measured) and harsher rates
    out["C_simulated_diarization_5min"] = {
        "flip_rates_1x": {"short_lt_1s": P_FLIP_SHORT, "other": P_FLIP_LONG, "source": "asr/README.md (Person 1)"},
        "noise_seeds": len(NOISE_SEEDS),
        "note": "oracle = role accuracy if every diarized cluster got the right role; "
                "the gap to it is the role model's share of the error.",
    }
    for mult in NOISE_MULT:
        accs, maps, oracle = [], [], []
        for seed in NOISE_SEEDS:
            rng = random.Random(seed)
            acc_seed, map_seed, orc_seed = [], [], []
            for cid, utts in data.items():
                cut = [u for u in utts if u[1] < 300]
                spk = []
                for r, s, e, _ in cut:
                    p = min(0.5, mult * (P_FLIP_SHORT if e - s < SHORT_S else P_FLIP_LONG))
                    true = "SPEAKER_00" if r == "Doctor" else "SPEAKER_01"
                    other = "SPEAKER_01" if true == "SPEAKER_00" else "SPEAKER_00"
                    spk.append(other if rng.random() < p else true)
                if len(set(spk)) < 2:
                    continue
                acc, ok = run_system(cid, cut, spk)
                acc_seed.append(acc)
                map_seed.append(ok)
                orc_seed.append(sum((sp == "SPEAKER_00") == (r == "Doctor")
                                    for sp, (r, *_) in zip(spk, cut)) / len(cut))
            accs.append(mean(acc_seed))
            maps.append(mean(map_seed))
            oracle.append(mean(orc_seed))
        out["C_simulated_diarization_5min"][f"{mult}x"] = {
            "mapping_accuracy_mean": mean(maps), "mapping_accuracy_min": min(maps),
            "utterance_role_accuracy_mean": mean(accs), "utterance_role_accuracy_min": min(accs),
            "oracle_utterance_accuracy_mean": mean(oracle),
        }

    # D: real ASR output
    out["D_real_asr_output"] = real_asr()

    path = ROOT / "results" / "kisi2_primock_role_eval.json"
    json.dump(out, open(path, "w"), indent=2, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()

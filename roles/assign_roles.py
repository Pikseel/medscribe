"""Assign Doctor/Patient roles to every speaker in a shared dialogue JSON.

``role_prob`` is the model's probability that the speaker is the Doctor.  All
segments from one speaker receive the same role and probability.  Exactly one
Doctor is assigned whenever there are two or more speakers.

The model is trained on English ACI-Bench transcripts; Turkish or other
languages are not supported and will give meaningless roles.
"""

from __future__ import annotations

import argparse
import json
import os
import warnings
from collections import defaultdict
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
DEFAULT_MODEL = HERE / "models" / "role_classifier.joblib"
MODEL_ENV = "MEDSCRIBE_ROLE_MODEL"
# Below this many segments speaker-level accuracy drops (eval/primock_role_eval.py, B2).
MIN_RELIABLE_SEGMENTS = 10
_BUNDLE_CACHE: dict[Path, dict[str, Any]] = {}


def _load_bundle(model_path: str | os.PathLike[str] | None = None) -> dict[str, Any]:
    path = Path(model_path or os.environ.get(MODEL_ENV, DEFAULT_MODEL)).resolve()
    if path in _BUNDLE_CACHE:
        return _BUNDLE_CACHE[path]
    if not path.exists():
        raise FileNotFoundError(
            f"Rol modeli bulunamadı: {path}. Önce "
            "'roles/.venv/bin/python -m roles.train_roles' komutunu çalıştırın."
        )
    try:
        import joblib
    except ImportError as exc:
        raise ImportError(
            "joblib kurulu değil. 'roles/.venv/bin/pip install -r "
            "roles/requirements.txt' komutunu çalıştırın."
        ) from exc
    bundle = joblib.load(path)
    if "model" not in bundle:
        raise ValueError(f"Geçersiz rol modeli paketi: {path}")
    _BUNDLE_CACHE[path] = bundle
    return bundle


def _doctor_probabilities(model: Any, documents: list[str]) -> list[float]:
    classes = list(model.classes_)
    if "Doctor" not in classes:
        raise ValueError("Model sınıfları arasında 'Doctor' yok")
    doctor_index = classes.index("Doctor")
    return [float(row[doctor_index]) for row in model.predict_proba(documents)]


def _pairwise_probabilities(raw: list[float]) -> list[float]:
    """For two-speaker dialogue, enforce exactly one Doctor using model odds."""
    if len(raw) != 2:
        return raw
    epsilon = 1e-9
    odds = [
        max(epsilon, min(1 - epsilon, p))
        / (1 - max(epsilon, min(1 - epsilon, p)))
        for p in raw
    ]
    total = odds[0] + odds[1]
    return [odds[0] / total, odds[1] / total]


def assign_roles(dialogue: dict, model_path: str | os.PathLike[str] | None = None) -> dict:
    """Mutate and return ``dialogue`` with role and Doctor probability fields."""
    segments = dialogue.get("segments")
    if not isinstance(segments, list) or not segments:
        raise ValueError("dialogue['segments'] boş olmayan bir liste olmalı")

    speaker_texts: dict[str, list[str]] = defaultdict(list)
    for index, segment in enumerate(segments):
        speaker = segment.get("speaker")
        text = segment.get("text")
        if not isinstance(speaker, str) or not speaker.strip():
            raise ValueError(f"Cümle {index}: speaker boş olamaz")
        if not isinstance(text, str) or not text.strip():
            raise ValueError(f"Cümle {index}: text boş olamaz")
        speaker_texts[speaker].append(text.strip())

    speakers = list(speaker_texts)
    documents = [" ".join(speaker_texts[speaker]) for speaker in speakers]
    bundle = _load_bundle(model_path)
    probabilities = _doctor_probabilities(bundle["model"], documents)
    probabilities = _pairwise_probabilities(probabilities)
    roles = _decide_roles(probabilities)

    if len(segments) < MIN_RELIABLE_SEGMENTS:
        warnings.warn(
            f"Konuşma {len(segments)} cümle; {MIN_RELIABLE_SEGMENTS} cümleden kısa "
            "konuşmalarda rol kararı güvenilir değil (PriMock57: 4 cümlede %70, "
            "10 cümlede %98 doğruluk).",
            RuntimeWarning,
            stacklevel=2,
        )
    if len(speakers) == 1:
        warnings.warn(
            "Konuşmada tek konuşmacı var (diarization iki kişiyi ayıramamış "
            "olabilir); tüm cümleler aynı rolü alır.",
            RuntimeWarning,
            stacklevel=2,
        )

    by_speaker = {
        speaker: (role, probability)
        for speaker, role, probability in zip(speakers, roles, probabilities)
    }
    for segment in segments:
        role, probability = by_speaker[segment["speaker"]]
        segment["role"] = role
        segment["role_prob"] = round(probability, 6)
    return dialogue


def _decide_roles(probabilities: list[float]) -> list[str]:
    """Map P(Doctor) per speaker to roles.

    * 1 speaker: plain 0.5 threshold (nothing to compare against).
    * 2 speakers: probabilities are already complementary (pairwise odds), so
      the 0.5 threshold yields exactly one Doctor and one Patient.
    * 3+ speakers (diarization split a person, or a relative joined): exactly
      one Doctor, the speaker with the highest P(Doctor); everyone else is
      Patient-side. The shared format has no third role.
    """
    if len(probabilities) <= 2:
        return ["Doctor" if p >= 0.5 else "Patient" for p in probabilities]
    doctor = max(range(len(probabilities)), key=probabilities.__getitem__)
    return ["Doctor" if i == doctor else "Patient" for i in range(len(probabilities))]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ortak JSON dosyasına Doctor/Patient rolleri ekler."
    )
    parser.add_argument("input", type=Path)
    parser.add_argument("-o", "--output", type=Path)
    parser.add_argument("--model", type=Path)
    args = parser.parse_args()

    dialogue = json.loads(args.input.read_text(encoding="utf-8"))
    result = assign_roles(dialogue, args.model)
    output = args.output or args.input.with_name(f"{args.input.stem}_roles.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Kaydedildi: {output}")


if __name__ == "__main__":
    main()

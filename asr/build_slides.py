"""Final-deck slide 4 (Kişi 1 · Alp): speech recognition and diarization.

Called from app/build_final_deck.py in place of the Kişi 1 slot. Every number is
read from results/kisi1_eval_*.csv at build time.

    python -m app.build_final_deck
"""
import csv

from app.build_deck import R, base, card, label, lines, notes, pct, stat


def _load(model):
    with open(R("results", f"kisi1_eval_{model}.csv"), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _acc(rows):
    return sum(int(r["dogru_n"]) for r in rows) / sum(int(r["cumle"]) for r in rows)


def _part(rows, key):
    """Utterance-weighted accuracy of the short ('kisa') or long ('uzun') group."""
    n = sum(int(r[f"{key}_n"]) for r in rows)
    return sum(float(r[f"{key}_dogruluk"]) * int(r[f"{key}_n"]) for r in rows) / n


def s_asr(prs):
    small, medium = _load("small"), _load("medium")
    same = {r["muayene"] for r in medium}
    small_same = _acc([r for r in small if r["muayene"] in same])
    correct = sum(int(r["dogru_n"]) for r in small)
    total = sum(int(r["cumle"]) for r in small)
    acc, short, long_ = _acc(small), _part(small, "kisa"), _part(small, "uzun")

    s = base(prs, "STEP 1  ·  SPEECH → TEXT", "Who spoke when: WhisperX + pyannote")
    stats = [(pct(acc), f"speaker accuracy: {correct:,} of {total:,} utterances"),
             (pct(long_), "on utterances of 1 second or longer"),
             (pct(short), "on short utterances (< 1 s): “yes”, “mm-hm”, interruptions"),
             (f"{small_same * 100:.1f} / {_acc(medium) * 100:.1f}",
              "% with Whisper small / medium on the same 10 consultations: no clear gain, so we keep small")]
    x = 0.55
    for num, text in stats:
        card(s, x, 1.75, 2.95, 1.9)
        stat(s, x + 0.2, 1.95, num, text, w=2.6, size=24 if "/" in num else 30)
        x += 3.1

    card(s, 0.55, 3.95, 6.05, 2.9)
    label(s, 0.8, 4.1, 5.6, "SETUP")
    lines(s, 0.8, 4.5, 5.6, 2.2, [
        "PriMock57 mock consultations: doctor and patient recorded on separate channels.",
        "Mixed into one track, like a single microphone; gold speaker from channel energy.",
        "Whisper small + alignment, pyannote community-1; pretrained, no training.",
    ], size=13, gap=8)
    card(s, 6.75, 3.95, 6.05, 2.9)
    label(s, 7.0, 4.1, 5.6, "WHAT GOES WRONG")
    lines(s, 7.0, 4.5, 5.6, 2.2, [
        "Speaker errors concentrate on short turns and interruptions.",
        "One person reading both roles is heard as one speaker.",
        "Speaker 0 / 1 are arbitrary: who is the doctor must come from the text.",
    ], size=13, gap=8)

    notes(s, "Slide 4 (~1 min, Alp): The first step turns audio into text and finds who speaks when. "
             "We use WhisperX and pyannote as released, without training. To test it we use PriMock57, "
             "where doctor and patient are on separate channels: we mix them into one track, and the "
             f"original channels tell us who really spoke. {pct(acc)} of utterances get the right "
             f"speaker. Longer sentences reach {pct(long_)}, but very short ones only {pct(short)}. "
             "A larger Whisper model did not help in a meaningful way. Finally, the system only says "
             "Speaker 0 and Speaker 1, not who is the doctor. That is Yusuf's part.")

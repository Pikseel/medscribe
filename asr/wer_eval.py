"""PriMock57 üzerinde kelime hata oranı (WER) - Kişi 1.

Konuşmacı ayırma değerlendirmesiyle aynı ses: 20 muayenenin ilk 5 dakikası,
doktor ve hasta kanalları tek kanala birleştirilmiş. Referans: PriMock57'nin
insan transkriptleri (transcripts/*.TextGrid).

Colab (T4) - tek hücrede çalışır:
  1) !pip install -q whisperx jiwer whisper-normalizer   -> Restart session
  2) Colab Secrets: HF_TOKEN (Notebook access açık)
  3) Bu dosyanın tamamını bir hücreye yapıştır ve çalıştır.
     (asr/transcribe.py Colab'da yoksa depo kendiliğinden klonlanır.)

Çıktı: kisi1_wer_small.csv (muayene başına) ve ekrana toplam WER.
"""
import collections
import csv
import os
import re
import subprocess
import sys

ROOT = "/content/primock57"
SECONDS = 300
MODEL = "small"
OUT = "/content/kisi1_wer_small.csv"
NAMES = ([f"day1_consultation{i:02d}" for i in range(1, 16)]
         + [f"day2_consultation{i:02d}" for i in range(1, 6)])

INTERVAL = re.compile(
    r'xmin = ([\d.]+)\s+xmax = ([\d.]+)\s+text = "((?:[^"]|"")*)"')


def reference(root, name, seconds=SECONDS):
    """İki konuşmacının aralıklarını başlangıç zamanına göre birleştirir."""
    parts = []
    for who in ("doctor", "patient"):
        with open(f"{root}/transcripts/{name}_{who}.TextGrid", encoding="utf-8") as f:
            for a, b, text in INTERVAL.findall(f.read()):
                if text.strip() and (float(a) + float(b)) / 2 < seconds:
                    parts.append((float(a), text.replace('""', '"')))
    text = " ".join(t for _, t in sorted(parts))
    # <UNSURE>kelime</UNSURE>: kelime kalır; <UNIN/>, <INAUDIBLE_SPEECH/>: atılır
    return re.sub(r"<[^>]*>", " ", text)


def prepare_audio(name):
    files = [f"audio/{name}_doctor.wav", f"audio/{name}_patient.wav"]
    for f in files:
        subprocess.run(["git", "lfs", "pull", f"--include={f}"], cwd=ROOT, check=True)
    out = f"/content/{name}.wav"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-i", f"{ROOT}/{files[0]}", "-i", f"{ROOT}/{files[1]}",
                    "-filter_complex", "amix=inputs=2:duration=longest",
                    "-ac", "1", "-ar", "16000", "-t", str(SECONDS), out], check=True)
    return out


def main():
    import jiwer
    from whisper_normalizer.english import EnglishTextNormalizer

    if not os.environ.get("HF_TOKEN"):
        from google.colab import userdata
        os.environ["HF_TOKEN"] = userdata.get("HF_TOKEN")

    if not os.path.exists("/content/medscribe/asr/transcribe.py"):
        subprocess.run(["git", "clone", "-q", "https://github.com/Pikseel/medscribe",
                        "/content/medscribe"], check=True)
    sys.path.append("/content/medscribe")
    from asr.transcribe import transcribe

    if not os.path.exists(ROOT):
        subprocess.run(["apt-get", "-qq", "install", "git-lfs"], check=True)
        subprocess.run(["git", "lfs", "install"], check=True)
        subprocess.run(["git", "clone", "-q",
                        "https://github.com/babylonhealth/primock57", ROOT],
                       env={**os.environ, "GIT_LFS_SKIP_SMUDGE": "1"}, check=True)

    # Küçük harf, noktalama, sayı yazımı, "um/hmm" farkları hata sayılmasın
    base = EnglishTextNormalizer()

    def norm(text):
        # "ok"/"okay" aynı kelime; "oh"/"ohh" ünlem (yoksa "oh" -> "0" oluyor)
        text = re.sub(r"\bok\b", "okay", text, flags=re.I)
        return base(re.sub(r"\boh+\b", " ", text, flags=re.I))

    rows,confusions = [], collections.Counter()
    total = collections.Counter()

    for name in NAMES:
        d = transcribe(prepare_audio(name), whisper_model=MODEL, num_speakers=2)
        ref = norm(reference(ROOT, name))
        hyp = norm(" ".join(s["text"] for s in d["segments"]))
        out = jiwer.process_words(ref, hyp)
        n = out.hits + out.substitutions + out.deletions
        row = {"muayene": name, "model": MODEL, "ref_kelime": n,
               "degistirme": out.substitutions, "silme": out.deletions,
               "ekleme": out.insertions,
               "wer": round((out.substitutions + out.deletions + out.insertions) / n, 3)}
        rows.append(row)
        for k in ("ref_kelime", "degistirme", "silme", "ekleme"):
            total[k] += row[k]
        r, h = out.references[0], out.hypotheses[0]
        for c in out.alignments[0]:
            if c.type == "substitute":
                confusions.update(zip(r[c.ref_start_idx:c.ref_end_idx],
                                      h[c.hyp_start_idx:c.hyp_end_idx]))
        with open(OUT, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(row))
            w.writeheader()
            w.writerows(rows)
        print(f"{name}: WER {row['wer']:.1%}")
        if len(rows) == 1:  # gözle kontrol için
            print("REF:", ref[:400])
            print("HYP:", hyp[:400])

    errors = total["degistirme"] + total["silme"] + total["ekleme"]
    wers = [row["wer"] for row in rows]
    print(f"\nTOPLAM WER: {errors / total['ref_kelime']:.1%} "
          f"({errors}/{total['ref_kelime']} kelime, {len(rows)} muayene)")
    print(f"değiştirme {total['degistirme']}, silme {total['silme']}, "
          f"ekleme {total['ekleme']}")
    print(f"muayene aralığı: {min(wers):.1%} - {max(wers):.1%}")
    print("en sık karışan kelimeler (referans -> model):")
    for (a, b), c in confusions.most_common(15):
        print(f"  {a} -> {b}: {c}")


if __name__ == "__main__":
    main()

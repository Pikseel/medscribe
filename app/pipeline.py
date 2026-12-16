"""Demo boru hattı (Kişi 4).

metin  -> parse_text -> assign_roles -> generate_note
ses    -> transcribe -> assign_roles -> generate_note

Gerçek modüller kuruluysa onlar, değilse common/mocks.py kullanılır; hangisinin
çalıştığı ROLES_MODULE / NOTES_MODULE / ASR_MODULE değişkenlerinde yazar ve
arayüzün üstünde gösterilir.

Ortam değişkenleri:
  MEDSCRIBE_NOTES=mock  LLM'i hiç çağırmaz, sahte not döner (GPU/Ollama yoksa).
  SOAP_BACKEND          notes/generate_note.py'nin arka ucu (transformers | ollama).
"""
import os
import re
import warnings

from common import mocks
from common.format import check_format, check_note

try:
    from roles.assign_roles import assign_roles
    ROLES_MODULE = "gerçek (roles/assign_roles.py)"
except ImportError as e:
    assign_roles = mocks.assign_roles
    ROLES_MODULE = f"SAHTE ({e})"

if os.environ.get("MEDSCRIBE_NOTES") == "mock":
    _generate_note = mocks.generate_note
    NOTES_MODULE = "SAHTE (MEDSCRIBE_NOTES=mock)"
else:
    try:
        from notes.generate_note import generate_note as _generate_note
        NOTES_MODULE = "gerçek (notes/generate_note.py)"
    except ImportError as e:
        _generate_note = mocks.generate_note
        NOTES_MODULE = f"SAHTE ({e})"

try:  # WhisperX + torch yalnızca GPU'lu ortamda (Colab) kurulu olur
    from asr.transcribe import transcribe as _transcribe
    ASR_MODULE = "gerçek (asr/transcribe.py)"
except Exception as e:  # ImportError ya da whisperx'in yükleme hatası
    _transcribe = None
    ASR_MODULE = f"yok ({type(e).__name__}: {e})"

ASR_AVAILABLE = _transcribe is not None
LINE = re.compile(r"^\s*([A-Za-z0-9_]+)\s*:\s*(.+)$")


def parse_text(text, dialogue_id="demo_001"):
    """'A: ...' / 'B: ...' satırlarını ortak formata çevirir. Etiketsiz satır bir öncekine eklenir."""
    segs = []
    for raw in (text or "").splitlines():
        if not raw.strip():
            continue
        m = LINE.match(raw)
        if m:
            segs.append({"id": len(segs), "start": None, "end": None, "speaker": m.group(1).upper(),
                         "gold_role": None, "role": None, "role_prob": None, "text": m.group(2).strip()})
        elif segs:
            segs[-1]["text"] += " " + raw.strip()
        else:
            raise ValueError("İlk satır 'A: ...' biçiminde olmalı")
    if not segs:
        raise ValueError("Boş metin")
    d = {"dialogue_id": dialogue_id, "source": "demo", "reference_note": None, "segments": segs}
    check_format(d)
    return d


def _note(d, role_field, notices):
    """generate_note'u çağırır; LLM'e ulaşılamazsa sahte nota düşer ve bunu bildirir."""
    try:
        note = _generate_note(d, role_field)
    except RuntimeError as e:  # Ollama kapalı, model yüklenemedi vb.
        notices.append(f"LLM çalışmadı, örnek (sahte) not gösteriliyor: {e}")
        note = mocks.generate_note(d, role_field)
    check_note(note)
    return note


def run(dialogue, compare=False):
    """Rolleri atar ve notu üretir.

    Dönüş: (dialogue, notes, notices)
      notes   {"rollu": not} ve compare=True ise ek olarak {"rolsuz": not}
      notices rol modülünün uyarıları ve yedeğe düşme mesajları (str listesi)
    """
    notices = []
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        d = assign_roles(dialogue)
    notices += [str(w.message) for w in caught]
    check_format(d)
    notes = {"rollu": _note(d, "role", notices)}
    if compare:
        notes["rolsuz"] = _note(d, None, notices)
    return d, notes, notices


def run_audio(audio_path, compare=False, num_speakers=2):
    """Ses dosyası -> transkript -> roller -> not. ASR kurulu değilse açık bir hata verir."""
    if not ASR_AVAILABLE:
        raise RuntimeError(f"Ses modülü bu ortamda yok: {ASR_MODULE}. "
                           "Sesli demo Colab'da (T4 GPU) çalışır; burada metin girişini kullanın.")
    if not audio_path:
        raise ValueError("Ses dosyası seçilmedi")
    d = _transcribe(audio_path, dialogue_id="demo_audio", num_speakers=num_speakers)
    if not d["segments"]:
        raise ValueError("Ses kaydından metin çıkmadı")
    check_format(d)
    return run(d, compare=compare)


def status():
    return f"rol: {ROLES_MODULE} · not: {NOTES_MODULE} · ses: {ASR_MODULE}"


if __name__ == "__main__":  # python -m app.pipeline   (repo kökünden)
    print(status())
    d, notes, notices = run(parse_text(open("app/demo_metin.txt", encoding="utf-8").read()))
    for s in d["segments"]:
        print(f'{s["speaker"]:3} {s["role"]:7} {s["role_prob"]:.2f}  {s["text"]}')
    for m in notices:
        print("UYARI:", m)
    for k in "SOAP":
        print(f"{k}: {notes['rollu'][k]}")

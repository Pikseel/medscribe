"""Demo boru hattı testleri (GPU, LLM ve ses gerekmez).  python -m pytest app/test_app.py -q"""
import warnings

import pytest

from app import pipeline
from common import mocks
from common.format import check_format

ORNEK = open("app/demo_metin.txt", encoding="utf-8").read()


@pytest.fixture
def mocked(monkeypatch):
    """Rol ve not modüllerini sahteleriyle değiştirir; ses modülünü sahte bir fonksiyonla açar."""
    monkeypatch.setattr(pipeline, "assign_roles", mocks.assign_roles)
    monkeypatch.setattr(pipeline, "_generate_note", mocks.generate_note)

    def fake_transcribe(path, dialogue_id="asr", num_speakers=2):
        d = pipeline.parse_text("SPEAKER_00: Hello, how are you?\nSPEAKER_01: I have a cough.", dialogue_id)
        d["source"] = "asr"
        for i, s in enumerate(d["segments"]):
            s["start"], s["end"] = float(i), float(i) + 0.9
        return d

    monkeypatch.setattr(pipeline, "_transcribe", fake_transcribe)
    monkeypatch.setattr(pipeline, "ASR_AVAILABLE", True)


def test_parse_text_format():
    d = pipeline.parse_text(ORNEK)
    assert check_format(d)
    assert [s["speaker"] for s in d["segments"][:2]] == ["A", "B"]
    assert all(s["role"] is None for s in d["segments"])


def test_parse_text_joins_unlabelled_line():
    d = pipeline.parse_text("A: first line\ncontinues here\nB: answer")
    assert d["segments"][0]["text"] == "first line continues here"
    assert len(d["segments"]) == 2


@pytest.mark.parametrize("text", ["", "   \n", "no speaker label"])
def test_parse_text_rejects_bad_input(text):
    with pytest.raises(ValueError):
        pipeline.parse_text(text)


def test_run_text(mocked):
    d, notes, notices = pipeline.run(pipeline.parse_text(ORNEK))
    assert {s["role"] for s in d["segments"]} == {"Doctor", "Patient"}
    assert notes["rollu"]["condition"] == "role" and "rolsuz" not in notes
    assert notices == []


def test_run_compare_adds_rolsuz(mocked):
    _, notes, _ = pipeline.run(pipeline.parse_text(ORNEK), compare=True)
    assert set(notes) == {"rollu", "rolsuz"}
    assert notes["rolsuz"]["condition"] == "rolsuz"


def test_role_warnings_are_shown(mocked, monkeypatch):
    def warn_roles(d):
        warnings.warn("kısa konuşma", RuntimeWarning)
        return mocks.assign_roles(d)

    monkeypatch.setattr(pipeline, "assign_roles", warn_roles)
    _, _, notices = pipeline.run(pipeline.parse_text("A: hi\nB: hello"))
    assert notices == ["kısa konuşma"]


def test_llm_failure_falls_back_with_notice(mocked, monkeypatch):
    def broken(d, role_field):
        raise RuntimeError("Could not reach the Ollama server")

    monkeypatch.setattr(pipeline, "_generate_note", broken)
    _, notes, notices = pipeline.run(pipeline.parse_text(ORNEK))
    assert notes["rollu"]["model"] == "mock"
    assert any("LLM çalışmadı" in m for m in notices)


def test_run_audio(mocked):
    d, notes, _ = pipeline.run_audio("kayit.wav")
    assert d["source"] == "asr" and d["segments"][0]["start"] == 0.0
    assert d["segments"][0]["role"] == "Doctor"
    assert "rollu" in notes


def test_run_audio_without_asr(monkeypatch):
    monkeypatch.setattr(pipeline, "ASR_AVAILABLE", False)
    with pytest.raises(RuntimeError, match="Ses modülü"):
        pipeline.run_audio("kayit.wav")


def test_real_roles_on_demo_text():
    """Eğitilmiş rol modeli varsa: örnek metinde A doktor, B hasta olmalı."""
    pytest.importorskip("sklearn")
    from pathlib import Path
    if not Path("roles/models/role_classifier.joblib").exists():
        pytest.skip("rol modeli eğitilmemiş: python -m roles.train_roles")
    from roles.assign_roles import assign_roles
    d = assign_roles(pipeline.parse_text(ORNEK))
    roles = {s["speaker"]: s["role"] for s in d["segments"]}
    assert roles == {"A": "Doctor", "B": "Patient"}


def test_app_renders(mocked):
    gr = pytest.importorskip("gradio")  # noqa: F841
    from app import app
    d, notes, notices = pipeline.run(pipeline.parse_text(ORNEK), compare=True)
    out = app._outputs(d, notes, ["uyarı"])
    assert "Doktor" in out[1] and "Hasta" in out[1]
    assert "Subjective" in out[2] and "rolsüz" in out[3]
    assert "uyarı" in out[0]

"""Gradio demosu (Kişi 4). Repo kökünden çalıştır:  python -m app.app
Colab'da app/demo_colab.ipynb kullanılır; launch(share=True) bir gradio.live linki verir."""
import html
import json

import gradio as gr

from app.pipeline import ASR_AVAILABLE, ASR_MODULE, parse_text, run, run_audio, status

COLORS = {"Doctor": "#dbeafe", "Patient": "#dcfce7", None: "#f3f4f6"}
LABEL = {"Doctor": "Doktor", "Patient": "Hasta", None: "?"}
SECTIONS = {"S": "Subjective", "O": "Objective", "A": "Assessment", "P": "Plan"}
ORNEK = open("app/demo_metin.txt", encoding="utf-8").read()
KISA = "A: What brings you in?\nB: I have a sore throat since yesterday.\nA: Any fever?\nB: No."


def _time(s):
    if s["start"] is None:
        return ""
    return f' · {s["start"]:.1f}–{s["end"]:.1f} sn'


def render_transcript(d):
    rows = []
    for s in d["segments"]:
        p = "" if s["role_prob"] is None else f'{s["role_prob"]:.2f}'
        rows.append(
            f'<div style="background:{COLORS[s["role"]]};padding:6px 10px;margin:4px 0;border-radius:6px;color:#111">'
            f'<b>{LABEL[s["role"]]}</b> <small>({html.escape(s["speaker"])}, P(doktor)={p}{_time(s)})</small><br>'
            f'{html.escape(s["text"])}</div>')
    return "".join(rows)


def render_note(n, title):
    body = "\n\n".join(f"**{k} – {SECTIONS[k]}**\n\n{n[k]}" for k in "SOAP")
    return f"### {title}\n\n{body}\n\n<small>model: {n['model']} · koşul: {n['condition']}</small>"


def render_notices(notices):
    if not notices:
        return ""
    return "\n".join(f"> ⚠️ {m}" for m in notices)


def _outputs(d, notes, notices):
    rolsuz = render_note(notes["rolsuz"], "Not – rolsüz (karşılaştırma)") if "rolsuz" in notes else ""
    return (render_notices(notices), render_transcript(d),
            render_note(notes["rollu"], "Not – rollü"), rolsuz,
            json.dumps(d, ensure_ascii=False, indent=2))


def predict_text(text, compare):
    try:
        return _outputs(*run(parse_text(text), compare=compare))
    except Exception as e:
        raise gr.Error(str(e))


def predict_audio(path, compare):
    try:
        return _outputs(*run_audio(path, compare=compare))
    except Exception as e:
        raise gr.Error(str(e))


with gr.Blocks(title="MedScribe") as demo:
    gr.Markdown("# MedScribe\nDoktor–hasta konuşmasından konuşmacı rolü tespiti ve SOAP notu"
                f"\n\n<small>{html.escape(status())}</small>")
    with gr.Row():
        with gr.Column():
            with gr.Tab("Metin"):
                inp = gr.Textbox(label="Konuşma (her satır 'A: ...' veya 'B: ...'; İngilizce)",
                                 value=ORNEK, lines=14)
                gr.Examples([[ORNEK], [KISA]], inputs=inp, label="Örnekler (ikincisi kısa konuşma uyarısını gösterir)")
                btn_text = gr.Button("Metinden çalıştır", variant="primary")
            with gr.Tab("Ses"):
                audio = gr.Audio(label="Ses kaydı (İngilizce, iki konuşmacı)", type="filepath",
                                 sources=["upload", "microphone"], interactive=ASR_AVAILABLE)
                if not ASR_AVAILABLE:
                    gr.Markdown(f"<small>Ses modülü bu ortamda kapalı: {html.escape(ASR_MODULE)}. "
                                "Colab (T4 GPU) defterinde açılır.</small>")
                btn_audio = gr.Button("Sesten çalıştır", variant="primary", interactive=ASR_AVAILABLE)
            compare = gr.Checkbox(label="Rolsüz notu da üret (araştırma sorusu: roller notu iyileştiriyor mu?)",
                                  value=False)
        with gr.Column():
            notices = gr.Markdown()
            tr = gr.HTML(label="Rollü transkript")
            with gr.Row():
                note = gr.Markdown()
                note_rolsuz = gr.Markdown()
    with gr.Accordion("Ham JSON (ortak format)", open=False):
        raw = gr.Code(language="json")
    outs = [notices, tr, note, note_rolsuz, raw]
    btn_text.click(predict_text, [inp, compare], outs)
    btn_audio.click(predict_audio, [audio, compare], outs)

if __name__ == "__main__":
    demo.launch(share=True)

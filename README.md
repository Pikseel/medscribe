# MedScribe

Doktor–hasta konuşmasından konuşmacı rolü tespiti ve otomatik SOAP notu (CSE 484 NLP dersi projesi).

**Araştırma sorusu:** Doctor/Patient konuşmacı etiketleri, bir LLM'in transkriptten yazdığı SOAP notunu iyileştiriyor mu?
**Takım:** 17

**Ara sunum:** [`results/Team17_MidProject.pdf`](results/Team17_MidProject.pdf) (10 slayt + 4 slayt Project Card).

## Klasörler
| Klasör | Modül | İçerik |
|---|---|---|
| `asr/` | 1 · Ses → metin | `transcribe()` (WhisperX + pyannote), deney notebook'u, örnek çıktı |
| `roles/` | 2 · Rol ataması | `assign_roles()` (TF-IDF + LR), eğitim, testler, not deneyi için tahmini rollü diyaloglar (`roles/predicted/`) |
| `notes/` | 3 · SOAP notu | `generate_note()` (Qwen2.5-7B, dondurulmuş istem), 3×2 deney, bulgular |
| `app/` | 4 · Demo | Gradio arayüzü (metin ve ses girişi, rollü/rolsüz karşılaştırma), Colab demo notebook'u, testler, sunum üretici |
| `eval/` | Değerlendirme | ACI-Bench dondurulmuş test seti üzerinde rol değerlendirmesi, BERT karşılaştırması (`bert_role_eval.py`), PriMock57 / ASR üzerinde rol testi (`primock_role_eval.py`) |
| `common/` | Ortak | JSON format kontrolü, örnek diyalog, sahte (mock) fonksiyonlar |
| `results/` | Sonuçlar | Metrik tabloları, hata listesi, ara sunum |
| `report/` | Final rapor | Bölüm dosyaları (her üye kendi bölümü), birleştirme betiği |

Kurallar: herkes kendi modül klasörüne yazar; push etmeden önce `git pull`. Modeller ve ses kayıtları repoya girmez (`.gitignore`).

## Fonksiyon imzaları
```python
transcribe(audio_path)              -> dialogue   # asr/transcribe.py
assign_roles(dialogue)              -> dialogue   # roles/assign_roles.py
generate_note(dialogue, role_field) -> note       # notes/generate_note.py  role_field: "role" | "gold_role" | None
```
Ortak JSON formatı `common/format.py` içinde tanımlı; her dosya `python -m common.format dosya.json` ile kontrol edilir.

## Sonuçları yeniden üretme (repo kökünden)

Alan 8'deki rol sonuçlarını ve commitlenmiş altı dondurulmuş GPU notundan hesaplanan ROUGE değerlerini tek komutla yeniden üretir; ardından sunum kaynağını oluşturur:

```bash
make reproduce
```

Komut izole `.repro-venv` ortamını kurar, rol modelini eğitir, dondurulmuş test değerlendirmesini çalıştırır ve `results/Team17_MidProject.pptx` dosyasını üretir. İlk çalıştırmada açık ACI-Bench CSV dosyalarını indirir. SOAP notlarının yeniden üretilmesi bu komuta dahil değildir; GPU ister ve `notes/colab_soap.ipynb` (Colab, T4) ile yapılır.

Doğrulanan CPU ortamı: Python 3.12.4; scikit-learn 1.9.1; numpy 2.5.4; scipy 1.18.1; joblib 1.6.0; python-pptx 1.0.2; rouge-score 0.1.2. Python bağımlılıkları `requirements.txt` içinde sabitlenmiştir.

## Demo
Colab'da `app/demo_colab.ipynb` → Runtime: T4 GPU → hücreleri sırayla çalıştır. Son hücre bir `gradio.live` linki verir.
- **Metin** sekmesi: her satır `A: ...` / `B: ...` (İngilizce). **Ses** sekmesi: kayıt yükle ya da mikrofonla kaydet; Colab'da 2. adımda `HF_TOKEN` secret'ı ve WhisperX kurulduysa açılır.
- "Rolsüz notu da üret" kutusu aynı transkriptten rolsüz notu da yazar ve yan yana gösterir (araştırma sorusu).
- Rol modülünün uyarıları (10 cümleden kısa konuşma, tek konuşmacı) transkriptin üstünde gösterilir; LLM'e ulaşılamazsa örnek not gösterilir ve bu yazılır.

Yerelde, GPU olmadan (gerçek rol modeli + sahte not):
```bash
pip install gradio scikit-learn joblib
python -m roles.train_roles
MEDSCRIBE_NOTES=mock python -m app.app
```
Testler (GPU gerekmez): `python -m pytest app/test_app.py -q`

## Final rapor
`report/` klasöründe: her üyenin kendi bölüm dosyası (`report/sections/`), birleştirme `python report/build_report.py`. Kim neyi yazıyor ve ne kaldı: [`report/README.md`](report/README.md).

## Veri
- ACI-Bench (CC BY 4.0): train 67 / dev 20 / test 40 görüşme (`clinicalnlp_taskB_test1`, dondurulmuş). `eval/` ve `roles/` ilk çalıştırmada indirir.
- PriMock57 (CC BY 4.0; resmi `LICENSE.md` doğrulandı): 20 görüşme konuşmacı ayırma ölçümü için; 57 görüşmenin transkriptleri rol modelinin alan dışı testi için (`eval/primock_role_eval.py`, ilk çalıştırmada indirir).

Tam kaynakça, DOI/URL'ler ve veri lisansı bağlantıları için [`REFERENCES.md`](REFERENCES.md) dosyasına bakın.

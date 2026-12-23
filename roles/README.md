# Kişi 2 — konuşmacı rolü tespiti

Bu modül, konuşmadaki her konuşmacıyı `Doctor` veya `Patient` olarak etiketler.
`A`, `B` ya da `SPEAKER_00` gibi adları ezberlemez; aynı konuşmacının bütün
cümlelerini birleştirip metinden tahmin yapar.

## Hazır kurulum

Proje kökünden:

```bash
python3 -m venv roles/.venv
roles/.venv/bin/pip install -r roles/requirements.txt
roles/.venv/bin/python -m roles.train_roles
```

Son komut ACI-Bench eğitim CSV'sini `roles/data/_raw/` altına indirir, modeli
eğitir ve `roles/models/role_classifier.joblib` olarak kaydeder. Ham veri,
sanal ortam ve model Git'e eklenmez. Görüşme bazlı 5-fold cross-validation ve
holdout sonuçları `results/kisi2_role_metrics.json` dosyasına yazılır.

## Kullanım

Python içinden:

```python
from roles.assign_roles import assign_roles

dialogue = assign_roles(dialogue)
```

Dosya üzerinde:

```bash
roles/.venv/bin/python -m roles.assign_roles \
  common/ornek_diyalog.json -o roles/outputs/ornek_rollu.json
python -m common.format roles/outputs/ornek_rollu.json
```

Demo boru hattı:

```bash
roles/.venv/bin/python -m app.pipeline
```

`role_prob`, konuşmacının doktor olma olasılığıdır. Bir konuşmacının tüm
segmentleri aynı rolü alır. Karar kuralı:

| Konuşmacı sayısı | Karar |
|---|---|
| 1 (diarization iki kişiyi ayıramadı) | 0.5 eşiği; `RuntimeWarning` verilir |
| 2 | olasılıklar birlikte normalize edilir; tam olarak bir Doctor, bir Patient |
| 3+ (bir kişi bölündü ya da yakını katıldı) | P(Doctor) en yüksek olan Doctor, diğerleri Patient |

Sınırlar:

- 10 cümleden kısa konuşmalarda `RuntimeWarning` verilir. PriMock57'de ilk 4
  cümleyle doğruluk %70, ilk 10 cümleyle %98.
- Model İngilizce ACI-Bench ile eğitildi. **Türkçe girdi desteklenmez**,
  sonuç anlamsız olur.

## Final deneyleri

| Deney | Komut | Çıktı |
|---|---|---|
| BERT ve TF-IDF, dondurulmuş testte | `roles/.venv/bin/pip install -r roles/requirements-bert.txt` ve `roles/.venv/bin/python -m eval.bert_role_eval` | `results/kisi2_bert_role_eval.json`, `results/kisi2_bert_utterance_errors.csv` |
| PriMock57: alan dışı, kısa diyalog, diarization gürültüsü, gerçek ASR | `python -m eval.primock_role_eval` | `results/kisi2_primock_role_eval.json` |
| 30 hatanın incelenmesi ve etiket denetimi | (tek seferlik inceleme) | `results/kisi2_error_review.md`, `results/kisi2_error_review.csv` |
| Not deneyi için tahmini roller | `python -m roles.predict_aci` | `roles/predicted/`, `results/kisi2_predicted_roles_summary.json` |

### BERT ve TF-IDF (ACI-Bench, dondurulmuş test: 40 görüşme / 2032 cümle)

BERT: `bert-base-uncased`, tek tek cümlelerle ince ayar, sabit hiperparametreler, 3 seed. Konuşmacı kararı, cümle olasılıklarının konuşmacı başına ortalamasıyla verilir.

| Sistem | Cümle doğruluğu (test) | Konuşmacı doğruluğu (dev / test) |
|---|---|---|
| TF-IDF, konuşmacı metni birleştirilmiş (**kullanılan**) | – | 0.95 / **0.975** |
| TF-IDF, cümle bazlı | 0.868 [0.827, 0.904] | 0.95 / 0.975 |
| BERT, cümle bazlı (3 seed ortalaması) | **0.881** (0.877–0.885) | 0.90 / 0.95 |

- BERT, tek cümlede TF-IDF'ten biraz iyi ama güven aralıkları örtüşüyor. Hasta sorularındaki ve "you" hatalarını azaltıyor (18→8, 42→34), kısa onaylarda ise yardımcı olmuyor (97→101).
- Konuşmacı seviyesinde TF-IDF'i geçemiyor. Her seed'de D2N099 ve D2N076'yı fazladan kaçırıyor. Üstelik yaklaşık 400 MB model ve GPU/MPS gerektiriyor.
- Sonuç: ürün modeli TF-IDF olarak kalıyor. Testte kalan tek hata (D2N114) ACI-Bench'in ters etiketinden kaynaklanıyor; ayrıntı `results/kisi2_error_review.md` içinde.

### PriMock57 (57 görüşme, eğitimde hiç görülmedi)

| Koşul | Konuşmacı doğruluğu |
|---|---|
| Tam transkript (`first_speaker` / `you_ratio` / `assign_roles`) | 0.70 / 1.00 / **1.00** |
| İlk 1, 2, 3, 5 dakika | 1.00 |
| İlk 2 / 4 / 6 / 10 / 20 cümle | 0.46 / 0.70 / 0.91 / 0.98 / 1.00 |

Simüle diarization, ilk 5 dakika, 20 gürültü seed'i. Kişi 1'in ölçtüğü hata oranları "1×" olarak alındı: < 1 sn cümlelerde %12,2, diğerlerinde %3,3.

| Gürültü | Küme→rol eşleme | Cümle rol doğruluğu | Üst sınır (eşleme kusursuzsa) |
|---|---|---|---|
| 1× | 1.00 | 0.955 | 0.955 |
| 2× | 1.00 | 0.912 | 0.912 |
| 4× | 1.00 | 0.823 | 0.823 |
| 6× | 0.996 | 0.763 | 0.764 |

Gerçek ASR çıktısında (`asr/asr_001.json`, tek görüşme, 3 dakika) iki konuşmacı da doğru eşlendi. Cümle rol doğruluğu 0.875; < 1 sn parçalarda 0.85. Hataların hepsi diarization kaynaklı.

Çıkarım: ASR sonrası rol hatasının neredeyse tamamı diarization'dan geliyor, rol kararından değil. Asıl risk çok kısa konuşmalar.

## Notebook

```bash
roles/.venv/bin/jupyter lab roles/role_egitim.ipynb
```

Notebook veri indirme, eğitim, değerlendirme ve örnek tahmin adımlarını sırayla
çalıştırır. Eğitim/test ayrımı görüşme kimliğine göre yapılır; aynı görüşmenin
metni iki tarafa sızmaz. Ana rapor değeri, tek bir şanslı bölünmeye bağlı
kalmamak için 5-fold ortalama accuracy ve macro-F1 değerleridir.

## Sunum

```bash
roles/.venv/bin/python -m roles.build_slides
```

Komut dört ayrıntılı Kişi 2 slaydı üretir: yöntem, BERT karşılaştırması, etiket
denetimi ve PriMock57 dayanıklılığı. Çıktı `results/kisi2_slides.pptx` yereldir
(repoda tutulmaz); soru-cevap için yedek olarak kullanılabilir.

Final sunumun 5. ve 6. slaytları `roles/build_final_slides.py` içindedir ve
`python -m app.build_final_deck` tarafından çağrılır.

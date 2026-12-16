# Rol hataları: 30 örneklik inceleme ve etiket denetimi (Kişi 2)

Ara sunumda verilen söz: "Kategoriler kurallarla atandı; finalden önce 30 tanesini elle kontrol edeceğiz."

- Kaynak: `results/kisi4_utterance_errors.csv` (cümle seviyesindeki TF-IDF ablasyon modelinin dondurulmuş testteki 269 hatası).
- Örneklem: `random.Random(0).sample(range(269), 30)`, sıralı. Satır numaraları CSV'deki 0 tabanlı sıradır.
- Satır satır sonuç: `results/kisi2_error_review.csv` (`review_category`, `auto_category_ok`, `gold_label_ok`, `note`).
- İnceleme, her cümle ACI-Bench'teki bağlamıyla birlikte okunarak yapıldı. İnceleyen Claude (LLM). **Takımdan biri bu 30 satırı onaylamalı**; özellikle `gold_label_ok = hayır / belirsiz` olan 6 satır.

## Sonuç

| İnceleme kategorisi | n |
|---|---|
| Kısa onay ("okay", "bye", "really ?") | 17 |
| Diğer / içerik örtüşmesi | 5 |
| **ACI-Bench etiket hatası** (model doğru, gold yanlış) | 5 |
| Hasta doktora "you" diye hitap ediyor | 3 |

- Otomatik kategori 30 satırın 22'sinde doğru (%73).
- Kural hatası: `category()` kelime sayarken noktalamayı da sayıyor. ACI-Bench metni `"yeah , okay ."` biçiminde, yani 2 kelimelik onay 4 "kelime" oluyor ve "short backchannel" yerine "other" kategorisine düşüyor (satır 25 ve 37).
- 5 etiket hatasının hepsi, model hatası olarak sayılan cümleler: D2N114 (2), D2N125 (2), D2N106 (1).

## Etiket denetimi: speaker seviyesindeki tek hatalar veri hatası

Speaker seviyesindeki TF-IDF modeli (`tfidf_lr`) dev'de 1, testte 1 görüşmeyi yanlış biliyor. İkisinde de ACI-Bench'in `[doctor]` / `[patient]` etiketleri görüşmenin neredeyse tamamında ters:

| Görüşme | Bölüm | Kanıt ("Patient" etiketli satırlar) |
|---|---|---|
| D2N114 | test | "good morning julie how are you doing today", "i know you were sent here by your pcp", "there are number of medications that we can try" |
| D2N082 | dev | "hi kyle how are you today", "she referred you for a low immunoglobulin a level" |

İkisi de `[doctor] alright` satırıyla başlıyor. Kayıt başındaki bu tek satır, sonraki etiketleri bir kaydırmış gibi görünüyor.

- **Dondurulmuş test değiştirilmedi.** Resmi sayı aynı kalıyor: `tfidf_lr` test 0.975 (39/40).
- D2N114 düzeltilmiş kabul edilirse `tfidf_lr` ve `you_ratio` 40/40 olur. Bu ek bir analizdir; resmi sonuç değildir.
- D2N125'te etiketler ters değil ama turlar kaymış (bir satırda iki kişinin sözü birleşmiş). `first_speaker` bu görüşmeyi kaçırıyor.

## Final için çıkarımlar

1. Cümle bazında karar verilmemeli; kısa onaylar metinde rol sinyali taşımıyor. Konuşmacı bazında birleştirme (mevcut yöntem) doğru tercih.
2. Testte kalan "hatalar" veri gürültüsü olduğu için, ACI-Bench üzerinde TF-IDF ile BERT arasındaki farkı göstermek mümkün değil: ikisi de tavanda. Ayrım gücü olan testler PriMock57'deki kısa diyalog ve gürültü deneyleri (`results/kisi2_primock_role_eval.json`).
3. Not deneyinde `gold_role` kullanılırsa D2N114'ün notu ters rollerle üretilir. Tahmin edilen roller (`roles/predicted/test/D2N114.json`) bu görüşmede daha temiz bir girdi.

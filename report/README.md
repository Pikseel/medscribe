# Final rapor (Takım 17)

Teslim: **24 Aralık 2026** (final sunumla birlikte). Dil: İngilizce.

Herkes yalnızca **kendi bölüm dosyasını** düzenler; kimse başkasının dosyasına yazmaz (repo kuralıyla aynı). Birleştirme tek komut:

```bash
python report/build_report.py      # repo kökünden
```

Çıktı `report/Team17_FinalReport.md` (pandoc kuruluysa `.docx` de). Komut, dosyalarda kalan `TODO (Kişi N)` satırlarını kişi kişi listeler; liste boşalınca rapor tamamdır.

| Dosya | Bölüm | Sahibi | Durum |
|---|---|---|---|
| `sections/00_abstract.md` | Başlık, özet | Kişi 4 (Akif) | yazıldı; Kişi 3'ün sonucu gelince 1 cümle |
| `sections/01_introduction.md` | 1 Introduction | Kişi 4 | yazıldı |
| `sections/02_related_work.md` | 2 Related Work | **Kişi 3 (Ali)** (taslak: Kişi 4) | düzenlendi; 2024–2025 kaynakları eklendi |
| `sections/03_system.md` | 3 System Overview | Kişi 4 | yazıldı |
| `sections/04_asr.md` | 4 ASR + diarization | **Kişi 1 (Alp Enes)** | bekliyor |
| `sections/05_roles.md` | 5 Role classification | **Kişi 2 (Yusuf)** | bekliyor |
| `sections/06_notes.md` | 6 Notes + role experiment | **Kişi 3 (Ali)** | yazıldı (3 keşif diyaloğu); 40 diyalogluk dondurulmuş test tablosu bekliyor |
| `sections/07_demo.md` | 7 Demo | Kişi 4 | yazıldı; Colab ekran görüntüsü eklenecek |
| `sections/08_discussion.md` | 8 Discussion, limitations, conclusion | Kişi 4 | yazıldı; Kişi 3'ün sonucu gelince 2 cümle |
| `sections/09_contributions.md` | Team contributions | Kişi 4 | yazıldı; herkes kendi satırını kontrol eder |
| `sections/10_references.md` | References | otomatik | `REFERENCES.md`'den gelir |

Her "bekliyor" dosyasının içinde, repodaki hangi sonuç dosyalarının kullanılacağını yazan bir rehber var. Rehberi silip yerine metni yazmanız yeterli; başlığı koruyun. Yeni kaynak eklerseniz `REFERENCES.md`'ye ekleyin. Şekiller `report/figures/` altına.

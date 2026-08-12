# Yerel RAG Demo Akışı

Bu akış Summer School Foundry Local planındaki final sunum gereksinimi için 5–7 dakikalık, tekrarlanabilir bir gösterim sunar.

## Sunumdan önce

1. `python scripts\download_foundry_models.py` komutunun iki model için de hazır olduğunu doğrulayın.
2. `python -m pytest -q` çalıştırın.
3. `streamlit run src\app.py` ile uygulamayı açın.
4. Sol panelden **Hazır demo koleksiyonunu aç** ve ardından **Sohbet modelini şimdi hazırla** düğmelerini kullanın.

## Canlı demo

1. **Problem:** Kurum içi belgeler buluta gönderilmeden, kaynak gösteren yanıtlar üretmek.
2. **Bilgi tabanı:** Beş PDF'nin cihaz üzerinde parçalanıp embeddinglerinin SQLite'a yazıldığını Koleksiyon ve durum ekranında gösterin.
3. **Retrieval kanıtı:** Kanıt arama görünümünde “P1 yanıt hedefi” aramasını yapıp eşleşen dosya, sayfa ve benzerlik puanını gösterin.
4. **Kaynaklı yanıt:** “P1 seviyesindeki destek talebinin ilk yanıt hedefi nedir?” sorusunu sorun. Yanıtta kaynak numarası ve kullanılan belge görünmelidir.
5. **Güvenli fallback:** Güvenli mod açıkken “İzmir bugün kaç derece?” sorun. Sistem belge dışında tahmin yürütmemelidir.
6. **Genel bilgi ayrımı:** Genel bilgi modunu açıp “Denklem nedir?” sorun. Yanıt “Genel bilgi:” etiketiyle gelmeli ve belge kaynağı gibi sunulmamalıdır.
7. **Hızlı özet:** “Bu belgeyi özetle” sorun veya Koleksiyon özeti düğmesini kullanın. Özet model beklemeden kaynak numaralarıyla görünmelidir.

## Gösterilecek mimari

`Belge → chunk → Foundry embedding → SQLite → cosine + BM25 → reranker → Phi-4 → kaynaklı yanıt`

## Kabul kontrolü

- Uygulama internet bağlantısı olmadan yeniden açılabiliyor.
- Yanıtlanabilir soru doğru belgeyi getiriyor ve kaynak gösteriyor.
- Belgede olmayan soru güvenli modda reddediliyor.
- İlk model ısınmasından sonraki süre ekranda ölçülüyor.
- Soru alanı ekranın altındaki sabit sohbet girişinde kalıyor.
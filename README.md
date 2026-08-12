# Yerel Bilgi Çalışma Alanı

Microsoft Foundry Local ve RAG (Retrieval-Augmented Generation) kullanan, belge verisini cihazdan çıkarmadan çalışan bir bilgi asistanıdır. Ürün yalnızca sohbet sunmaz: aynı koleksiyonda kaynaklı soru-cevap, doğrudan kanıt arama, koleksiyon özeti, model sağlık durumu ve ölçülebilir retrieval değerlendirmesi sağlar.

## Öne çıkan özellikler

- PDF, TXT ve Markdown belgelerini cümle tabanlı veya sabit boyutlu parçalara ayırır.
- `qwen3-embedding-0.6b` embedding modelini Microsoft Foundry Local SDK ile cihazda çalıştırır.
- Metin, embedding, kaynak adı ve PDF sayfasını tek bir SQLite dosyasında kalıcı saklar.
- Cosine similarity, BM25 ve deterministik yeniden sıralamayı birleştirir.
- Doğrudan olgu sorularında güçlü kaynak cümlesini modelden önce döndürerek yanlış üretimi ve bekleme süresini azaltır.
- Çalışma planındaki temel kavramlar için cihaz içi mini sözlük sunar; genel yanıtlar belge yanıtlarından açıkça ayrılır.
- `phi-4-mini` ile yalnızca getirilen kanıtlara dayalı Türkçe yanıt üretir.
- Yanıtlarda `[1]`, `[2]` biçiminde kaynak numarası; arayüzde dosya adı ve sayfa gösterir.
- Yeterli kanıt yoksa modeli çağırmadan `Bu bilgi dokümanlarda bulunamadı.` sonucunu döndürür.
- Bilgi tabanı uygulama yeniden açıldığında korunur ve otomatik yüklenir.
- Hazır beş belgeli Türkçe demo koleksiyonu tek düğmeyle çalıştırılabilir.

## Mimari

```text
PDF / TXT / MD
      ↓
Cümle tabanlı chunking
      ↓
Foundry Local / qwen3-embedding-0.6b
      ↓
SQLite (metin + embedding + kaynak + sayfa)
      ↓
Cosine similarity + BM25 + yerel yeniden sıralama
      ↓
Kanıt arama ───────────────→ kullanıcı
      ↓
Foundry Local / phi-4-mini
      ↓
Kaynak numaralı yanıt
```

Her bileşen aynı bilgisayarda çalışır. İlk model indirmesi tamamlandıktan sonra soru, belge metni, embedding ve yanıt üretimi için ağ bağlantısı gerekmez.

## Gereksinimler

- Python 3.11 veya üzeri
- Windows x64/ARM64, macOS Apple Silicon veya Linux x64
- Phi-4 Mini için yeterli boş disk alanı ve tercihen 16 GB RAM

Windows'ta donanım hızlandırması için `foundry-local-sdk-winml`, macOS/Linux'ta çapraz platform `foundry-local-sdk` bağımlılığı otomatik seçilir.

## Kurulum

### Windows PowerShell

```powershell
cd C:\RAG-Project
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts\download_foundry_models.py
streamlit run src\app.py
```

### macOS / Linux

```bash
cd /proje/yolu/RAG-Project
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/download_foundry_models.py
streamlit run src/app.py
```

`download_foundry_models.py` yalnızca ilk hazırlıkta internet kullanır ve iki modeli proje içindeki `data/foundry_runtime` önbelleğine indirir. Sonraki kullanımlar çevrimdışıdır.

## Foundry Local sorun giderme

- Güncel CLI komutu `foundry server` biçimindedir; eski `foundry service` komutu bu sürümde yoktur. Uygulama doğrudan Python SDK kullandığı için normal kullanımda iki komuta da ihtiyaç duymaz.
- `Phi-4-mini-instruct-cuda-gpu:5` yalnızca CUDA execution provider bulunan cihazlarda yüklenebilir. Proje indirme ve çalışma sırasında `generic-cpu` varyantını açıkça seçer.
- İlk kurulumda `python scripts\download_foundry_models.py` komutunun iki model için de “hazır” sonucuyla bitmesini bekleyin. Yarım kalan indirme aynı komutla sürdürülür.
- Model tamamen indirilmiş fakat bellekte değilse ilk yükleme CPU ve disk hızına göre yaklaşık 30–60 saniye sürebilir. Sol paneldeki **Sohbet modelini şimdi hazırla** düğmesi bu beklemeyi ilk sorudan önce yapar.
- **Güvenli mod** yalnızca belgelerdeki bilgiyi cevaplar. “Denklem nedir?” gibi belgede tanımı bulunmayan genel sorular için **Belgede yoksa genel bilgi kullan** seçeneğini açın.
- “Belgeyi özetle” isteği hızlı ve kaynaklı bir çıkarımsal özet üretir; sohbet modelinin yüklenmesini beklemez.
## Hızlı demo

1. Uygulamayı açın.
2. Sol panelde **Hazır demo koleksiyonunu aç** düğmesine basın.
3. Şu soruları deneyin:

- `P1 seviyesindeki destek talebinin ilk yanıt hedefi nedir?`
- `Planlı izin talebi ne zaman girilmelidir?`
- `Müşteri verisini harici yapay zeka aracına yükleyebilir miyim?`
- `İzmir bugün kaç derece?` — güvenli fallback beklenir.

**Kanıt arama** sekmesi, LLM yanıtı üretmeden eşleşen belge parçalarını ve benzerlik puanlarını gösterir. Bu görünüm retrieval hatalarını ayıklamak ve sunum sırasında RAG akışını açıklamak için kullanılabilir.

## Komut satırı kullanımı

Tek komutla demo belgelerini indeksleyip soru sorun:

```powershell
python src\rag.py --documents data\demo_docs --question "P1 yanıt hedefi nedir?"
```

Yalnızca indeks oluşturun:

```powershell
python src\ingest.py data\demo_docs
```

Daha sonra etkileşimli terminal sohbetini açın:

```powershell
python src\rag.py
```

## Test ve değerlendirme

```powershell
python -m pytest -q
python eval\evaluate.py data\demo_docs
python eval\evaluate_answers.py
```

Birim testleri şunları doğrular:

- chunk örtüşmesinin ilerlemeyi durdurmaması,
- TXT/Markdown yükleme ve kaynak metadatası,
- SQLite kalıcılığı ve atomik koleksiyon yenileme,
- doğru kaynağın retrieval sonucunda öne çıkması,
- kaynak numarasının modele verilen bağlama eklenmesi,
- ilgisiz soruda LLM çağrısının atlanması.

Retrieval değerlendirmesi beş cevaplanabilir Türkçe soru için Top-3 terim kapsamını, kaynakları ve süreyi `eval/retrieval_results.json` dosyasına yazar. Uçtan uca kabul değerlendirmesi gerçek Phi-4 CPU modeliyle kaynaklı yanıt, güvenli fallback, özet ve ısınma sürelerini `eval/answer_results.json` dosyasına kaydeder.

## Summer School Foundry planı kapsamı

| Plan gereksinimi | Üründeki karşılığı |
|---|---|
| Foundry Local ile cihazda inference | Doğrudan Python SDK; eski `foundry service` komutuna bağımlılık yok |
| Embedding ve semantic search | `qwen3-embedding-0.6b` + cosine similarity |
| SQLite yerel veri katmanı | Kalıcı metin, vektör, kaynak ve sayfa şeması |
| Belge ingestion ve chunking | PDF/TXT/MD, iki chunking stratejisi, tekrar temizleme |
| Top-K retrieval | Vector + BM25 + yeniden sıralama |
| Prompt engineering ve güvenli yanıt | Yalnızca bağlama dayanma, kaynak numarası, bilinmiyor fallback'i |
| Basit kullanıcı arayüzü | Streamlit soru-cevap, kanıt arama ve koleksiyon ekranları |
| Test ve değerlendirme | Pytest paketi ve tekrarlanabilir retrieval raporu |
| Dokümantasyon ve demo | Bu README, tek tık demo koleksiyonu ve CLI |

## Proje yapısı

```text
src/app.py                 Streamlit ürünü
src/rag.py                 Komut satırı ürünü
src/rag_engine.py          Retrieval ve cevap orkestrasyonu
src/foundry_runtime.py     Foundry Local model yaşam döngüsü
src/document_loader.py     PDF/TXT/MD okuma
src/sqlite_store.py        Kalıcı yerel bilgi tabanı
src/chunker.py             Chunking stratejileri
src/hybrid_search.py       BM25 + vektör sonuç birleştirme
src/reranker.py            Çevrimdışı deterministik yeniden sıralama
eval/evaluate.py           Retrieval değerlendirmesi
tests/                     Birim ve davranış testleri
```

## Sınırlar

- Görüntü tabanlı, metin katmanı olmayan PDF'ler için OCR yoktur.
- Cosine similarity küçük/orta demo koleksiyonları için Python tarafında hesaplanır; çok büyük koleksiyonlar ayrı bir vektör indeksi gerektirir.
- İlk model indirmesi internet bağlantısı ister ve Phi-4 Mini birkaç GB disk kullanır.
- Foundry Local tek kullanıcı/cihaz kullanımına yöneliktir; çok kullanıcılı sunucu servisi değildir.

## Resmi kaynaklar

- [Microsoft Learn: Foundry Local ile başlama](https://learn.microsoft.com/en-us/azure/foundry-local/get-started)
- [Microsoft Foundry Local kaynak kodu ve SDK örnekleri](https://github.com/microsoft/Foundry-Local)
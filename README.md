# Local RAG with Microsoft Foundry Local

Belgelerinizi cihazdan çıkarmadan indeksleyen, kaynak gösteren yanıtlar üreten ve tamamen yerel çalışabilen bir RAG uygulaması.

Uygulama; Microsoft Foundry Local, Phi-4 Mini, Qwen3 Embedding, SQLite ve Streamlit kullanır. İlk model indirmesinden sonra belge işleme, arama ve yanıt üretme işlemleri internet bağlantısı olmadan gerçekleştirilebilir.

## Özellikler

- PDF, TXT ve Markdown belgelerini indeksleme
- Cümle tabanlı veya sabit boyutlu metin parçalama
- **qwen3-embedding-0.6b** ile yerel embedding üretimi
- SQLite üzerinde kalıcı metin, vektör, kaynak ve sayfa bilgisi
- Cosine similarity, BM25 ve yeniden sıralama kullanan hibrit arama
- **phi-4-mini** ile kaynaklara dayalı Türkçe yanıtlar
- Yanıtlarda dosya ve sayfa bilgisiyle kaynak gösterimi
- Belge dışında tahmin yürütmeyen varsayılan güvenli mod
- Model kullanmadan doğrudan kanıt arama
- Hızlı ve kaynaklı koleksiyon özeti
- İsteğe bağlı, belge yanıtlarından açıkça ayrılan genel bilgi modu
- Streamlit web arayüzü ve komut satırı desteği
- Hazır Türkçe demo koleksiyonu
- Birim testleri ve tekrarlanabilir değerlendirme raporları

## Nasıl çalışır?

~~~text
Belge
  ↓
Metin çıkarma ve parçalama
  ↓
Foundry Local / Qwen3 Embedding
  ↓
SQLite bilgi tabanı
  ↓
Cosine similarity + BM25 + yeniden sıralama
  ↓
Kanıtlar
  ├──→ Doğrudan kanıt arama / hızlı özet
  └──→ Foundry Local / Phi-4 Mini → kaynaklı yanıt
~~~

Tüm bileşenler aynı bilgisayarda çalışır. Model dosyaları GitHub reposuna dahil değildir; ilk kurulumda Microsoft Foundry katalogundan indirilir.

## Gereksinimler

- Git
- Python 3.11 veya üzeri
- Windows x64/ARM64, macOS Apple Silicon veya Linux x64
- Modeller için yaklaşık 6 GB boş disk alanı
- Önerilen: 16 GB RAM

Windows kurulumu **foundry-local-sdk-winml**, macOS ve Linux kurulumu **foundry-local-sdk** paketini otomatik seçer. Bu iki SDK paketini aynı sanal ortamda birlikte kurmayın; requirements dosyasındaki platform koşulları doğru paketi seçer.

## Kurulum

Önce repoyu bilgisayarınıza indirin:

~~~bash
git clone https://github.com/uguredgf/local-rag-foundry.git
cd local-rag-foundry
~~~

### Windows PowerShell

~~~powershell
python -m venv .venv
& ./.venv/Scripts/Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/download_foundry_models.py
streamlit run src/app.py
~~~

PowerShell sanal ortam aktivasyonunu engellerse yalnız açık terminal oturumu için şu komutu çalıştırabilirsiniz:

~~~powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
~~~

Ardından aktivasyon komutunu tekrar çalıştırın.

### macOS / Linux

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/download_foundry_models.py
streamlit run src/app.py
~~~

Model indirme betiği Qwen3 Embedding ve Phi-4 Mini modellerinin CPU uyumlu varyantlarını hazırlar. Yarım kalan indirme aynı komut yeniden çalıştırıldığında devam eder.

Uygulama başladıktan sonra terminalde gösterilen yerel adresi tarayıcınızda açın. Adres çoğunlukla **http://localhost:8501** olur.

## İlk kullanım

1. Sol panelden PDF, TXT veya Markdown belgelerinizi seçin.
2. **Seçili belgeleri indeksle** düğmesine basın.
3. İsterseniz ilk sorudan önce **Sohbet modelini şimdi hazırla** düğmesini kullanın.
4. **Soru-cevap**, **Kanıt arama** veya **Koleksiyon ve durum** görünümünü seçin.
5. Sorunuzu yazın ve yanıtın altındaki kaynakları inceleyin.

İndekslenen bilgi tabanı **data/rag_database.db** dosyasında yerel olarak tutulur. Bu dosya .gitignore kapsamındadır ve GitHub'a gönderilmez.

## Yanıt modları

### Güvenli mod

Varsayılan moddur. Yalnızca indekslenen belgelerde yeterli kanıt varsa cevap verir. Kanıt yoksa:

~~~text
Bu bilgi dokümanlarda bulunamadı.
~~~

### Genel bilgi modu

**Belgede yoksa genel bilgi kullan** seçeneği açıldığında belge dışında kalan sorular yerel model tarafından cevaplanabilir. Bu yanıtlar **Genel bilgi:** etiketiyle gösterilir ve belge kaynağı gibi sunulmaz.

### Kanıt arama

LLM çağırmadan eşleşen metin parçalarını, dosya adını, sayfayı ve benzerlik puanını gösterir. Retrieval davranışını incelemek ve doğru kaynağın bulunup bulunmadığını anlamak için kullanılabilir.

### Koleksiyon özeti

İndekslenen belgelerden kaynak numaralı, çıkarımsal bir özet üretir. Bu işlem sohbet modelinin yüklenmesini beklemez.

## Hazır demo

Kendi belgeniz olmadan denemek için sol panelde **Hazır demo koleksiyonunu aç** düğmesini kullanın.

Örnek sorular:

- P1 seviyesindeki destek talebinin ilk yanıt hedefi nedir?
- Planlı izin talebi ne zaman girilmelidir?
- Müşteri verisini harici yapay zeka aracına yükleyebilir miyim?
- İzmir bugün kaç derece? — güvenli modda belge dışı fallback beklenir.

Ayrıntılı sunum akışı için [DEMO.md](DEMO.md) dosyasına bakabilirsiniz.

## Komut satırı kullanımı

Demo belgelerini indeksleyip tek soru sorun:

~~~bash
python src/rag.py --documents data/demo_docs --question "P1 yanıt hedefi nedir?"
~~~

Yalnızca indeks oluşturun:

~~~bash
python src/ingest.py data/demo_docs
~~~

Mevcut bilgi tabanıyla etkileşimli terminal oturumu başlatın:

~~~bash
python src/rag.py
~~~

## Test ve değerlendirme

Model gerektirmeyen test paketini çalıştırın:

~~~bash
python -m pytest -q
~~~

Retrieval değerlendirmesi:

~~~bash
python eval/evaluate.py data/demo_docs
~~~

Gerçek Phi-4 CPU modeliyle uçtan uca kabul değerlendirmesi:

~~~bash
python eval/evaluate_answers.py
~~~

Güncel raporlar:

- **eval/retrieval_results.json**
- **eval/answer_results.json**

Değerlendirme dosyalarının açıklaması için [eval/README.md](eval/README.md) belgesine bakabilirsiniz.

## Proje yapısı

~~~text
src/app.py                         Streamlit web arayüzü
src/rag.py                         Komut satırı arayüzü
src/rag_engine.py                  Retrieval ve yanıt orkestrasyonu
src/foundry_runtime.py             Foundry Local model yaşam döngüsü
src/document_loader.py             PDF, TXT ve Markdown okuma
src/sqlite_store.py                Kalıcı yerel bilgi tabanı
src/chunker.py                     Metin parçalama stratejileri
src/hybrid_search.py               BM25 ve vektör sonuç birleştirme
src/reranker.py                    Yerel yeniden sıralama
scripts/download_foundry_models.py Model hazırlama
data/demo_docs/                    Hazır demo belgeleri
eval/                              Değerlendirme araçları ve raporlar
tests/                             Birim ve davranış testleri
~~~

## Sorun giderme

### foundry service komutu bulunamıyor

Güncel CLI'da eski **foundry service** komutu yoktur. Karşılığı **foundry server** komutudur. Ancak uygulama doğrudan Python SDK kullandığı için normal kullanımda sunucuyu manuel başlatmanız gerekmez.

### CUDA execution provider hatası

**Phi-4-mini-instruct-cuda-gpu:5** varyantını manuel yüklemeyin. Bu varyant CUDA execution provider gerektirir. Proje, farklı bilgisayarlarda daha güvenli çalışması için **Phi-4-mini-instruct-generic-cpu:5** varyantını otomatik seçer.

### İlk soru uzun sürüyor

İlk soru sırasında model diskten belleğe alınır. Süre donanıma göre değişebilir. Uygulamanın sol panelindeki **Sohbet modelini şimdi hazırla** düğmesiyle bu işlemi önceden yapabilirsiniz.

### Model indirmesi yarıda kaldı

Aynı komutu yeniden çalıştırın:

~~~bash
python scripts/download_foundry_models.py
~~~

İndirme tamamlanan parçalardan devam eder.

### PDF yükleniyor ancak metin bulunamıyor

Uygulama PDF içindeki metin katmanını okur. Yalnızca taranmış görüntülerden oluşan PDF'ler OCR işlemi gerektirir ve şu anda desteklenmez.

## Veri gizliliği

- Yüklenen belge metinleri ve embeddingler yerel SQLite dosyasında saklanır.
- Sorular Foundry Local üzerinden cihazda işlenir.
- Uygulama harici bir LLM API anahtarı gerektirmez.
- İlk model indirmesi dışında çalışma akışı internet bağlantısına ihtiyaç duymaz.

## Sınırlamalar

- Görüntü tabanlı PDF'ler için OCR bulunmaz.
- Vektör benzerliği küçük ve orta boy koleksiyonlar için Python tarafında hesaplanır.
- İlk model indirmesi internet bağlantısı ve birkaç GB disk alanı gerektirir.
- Foundry Local tek cihaz veya tek kullanıcı senaryolarına yöneliktir; çok kullanıcılı üretim sunucusu değildir.
- CPU yanıt süresi kullanılan donanıma göre değişir.

## Resmi kaynaklar

- [Microsoft Learn: Foundry Local ile başlama](https://learn.microsoft.com/en-us/azure/foundry-local/get-started)
- [Microsoft Foundry Local örnekleri](https://github.com/microsoft-foundry/foundry-samples)

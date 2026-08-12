# Değerlendirme Raporları

- `retrieval_results.json`: Güncel demo koleksiyonunda Top-3 retrieval kapsamı ve kaynaklar.
- `answer_results.json`: Güncel gerçek Phi-4 CPU kabul testi; kaynaklı olgu cevapları, güvenli fallback, özet ve süreler.
- `ragas_results.json`: Eski prototipten kalan tarihsel rapordur; mevcut veri koleksiyonunu ve güncel cevap hattını ölçmez, kabul sonucu olarak kullanılmaz.

Raporları yenilemek için:

```powershell
python eval\evaluate.py data\demo_docs
python eval\evaluate_answers.py
```
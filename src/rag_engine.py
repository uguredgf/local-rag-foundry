"""Streamlit ve CLI tarafından paylaşılan RAG orkestrasyon katmanı."""

from collections import Counter
import math
import re
import time

from hybrid_search import HybridSearch
from reranker import Reranker
from sqlite_store import has_relevant_results

FALLBACK_MESSAGE = "Bu bilgi dokümanlarda bulunamadı."
SUMMARY_MARKERS = (
    "özet",
    "özetle",
    "kısaca anlat",
    "genel bakış",
    "ana başlık",
    "ana konu",
    "belge ne hakkında",
    "doküman ne hakkında",
    "belgeler ne hakkında",
)
SUMMARY_BOOST_WORDS = {
    "amaç", "hedef", "kapsam", "program", "plan", "sonuç", "öncelik",
    "gereksinim", "öneri", "hafta", "konu", "uygulama", "değerlendirme",
}
STOPWORDS = {
    "ve", "veya", "ile", "için", "bu", "bir", "da", "de", "daha", "en",
    "olarak", "olan", "her", "gibi", "sonra", "önce", "üzerinden", "temel",
    "the", "and", "for", "with", "from", "that", "this", "are", "will",
}


GENERAL_GLOSSARY = {
    "denklem": "Denklem, iki matematiksel ifadenin eşit olduğunu bildiren ve genellikle bilinmeyen değerler içeren ifadedir; denklemin çözümü eşitliği doğru yapan değer veya değerlerdir.",
    "turev": "Türev, bir fonksiyonun belirli bir noktadaki anlık değişim hızını ve o noktadaki teğetin eğimini gösterir.",
    "integral": "İntegral, küçük parçaların toplamından birikmiş miktarı hesaplar; belirli integral geometrik olarak işaretli alanı temsil eder.",
    "kok bulma": "Kök bulma, bir f(x) fonksiyonu için f(x)=0 eşitliğini sağlayan x değerini analitik veya sayısal yöntemlerle belirleme işlemidir.",
    "karnaugh": "Karnaugh haritası, Boole ifadelerini komşu hücreleri gruplayarak sadeleştirmeye yarayan görsel bir yöntemdir.",
    "optimizasyon": "Optimizasyon, verilen kısıtlar altında bir amaç fonksiyonunu en küçük veya en büyük yapan çözümü bulma işlemidir.",
    "matris": "Matris, sayıları veya sembolleri satır ve sütunlar halinde düzenleyen dikdörtgen bir dizidir.",
    "algoritma": "Algoritma, bir problemi çözmek veya bir görevi tamamlamak için izlenen sonlu ve sıralı adımlar bütünüdür.",
    "sayisal yontem": "Sayısal yöntemler, kapalı biçimde çözülmesi zor matematiksel problemler için yaklaşık sonuçları hesaplama teknikleridir.",
    "flutter": "Flutter, tek kod tabanından çoklu platform kullanıcı arayüzleri geliştirmeye yarayan bir araç takımıdır; uygulama dili Dart'tır.",
    "dart": "Dart, özellikle Flutter uygulamalarında kullanılan, nesne yönelimli ve tür güvenli bir programlama dilidir.",
}

class RAGEngine:
    def __init__(self, runtime, store):
        self.runtime = runtime
        self.store = store
        self.hybrid_search = HybridSearch()
        self.reranker = Reranker()
        self.refresh_index()

    def refresh_index(self):
        records = self.store.get_all_records()
        self.hybrid_search.index([record["content"] for record in records])

    @staticmethod
    def is_summary_question(question):
        normalized = " ".join((question or "").casefold().split())
        return any(marker in normalized for marker in SUMMARY_MARKERS)

    @staticmethod
    def _tokens(text):
        return [
            token for token in re.findall(r"\w+", text.casefold(), flags=re.UNICODE)
            if len(token) > 2 and token not in STOPWORDS
        ]

    def _extractive_summary(self, max_items=5):
        """Belge cümlelerinden hızlı, çeşitli ve tamamen kaynaklı bir özet çıkarır."""
        candidates = []
        position = 0
        for record in self.store.get_all_records():
            prepared = (
                record["content"]
                .replace("\uf0b7", " • ")
                .replace("\u2022", " • ")
                .replace(" | ", ". ")
            )
            parts = re.split(r"(?<=[.!?])\s+|\s+•\s+", prepared)
            for part in parts:
                sentence = re.sub(r"\s+", " ", part).strip(" -–—•|\t\r\n")
                words = self._tokens(sentence)
                if 20 <= len(sentence) <= 260 and len(words) >= 4:
                    candidates.append(
                        {
                            "text": sentence,
                            "tokens": set(words),
                            "record": record,
                            "position": position,
                        }
                    )
                    position += 1

        if not candidates:
            records = self.store.get_all_records()[:max_items]
            sources = [dict(record) for record in records]
            lines = [
                f"- {record['content'][:220].strip()} [{number}]"
                for number, record in enumerate(records, start=1)
            ]
            return "\n".join(lines), sources

        frequencies = Counter(
            token for candidate in candidates for token in candidate["tokens"]
        )
        for candidate in candidates:
            tokens = candidate["tokens"]
            centrality = sum(math.log1p(frequencies[token]) for token in tokens)
            centrality /= math.sqrt(max(len(tokens), 1))
            boost = 1.5 if tokens & SUMMARY_BOOST_WORDS else 0.0
            candidate["score"] = centrality + boost

        selected = []
        for candidate in sorted(candidates, key=lambda item: item["score"], reverse=True):
            if any(
                len(candidate["tokens"] & chosen["tokens"])
                / max(len(candidate["tokens"] | chosen["tokens"]), 1)
                > 0.55
                for chosen in selected
            ):
                continue
            selected.append(candidate)
            if len(selected) == max_items:
                break

        selected.sort(key=lambda item: item["position"])
        sources = [dict(candidate["record"]) for candidate in selected]
        lines = [
            f"- {candidate['text']} [{number}]"
            for number, candidate in enumerate(selected, start=1)
        ]
        return "\n".join(lines), sources

    def retrieve(self, question, top_n=3):
        question = (question or "").strip()
        if not question:
            raise ValueError("Soru boş olamaz.")
        vector_records = self.store.search_with_metadata(
            self.runtime.embed_single(question), top_k=max(10, top_n * 3)
        )
        if not has_relevant_results(vector_records):
            return []

        vector_texts = [record["content"] for record in vector_records]
        candidates = self.hybrid_search.hybrid_search(
            question, vector_texts, n=max(6, top_n * 2)
        )
        ranked_texts = self.reranker.rerank(question, candidates, top_n=top_n)
        all_records = {record["content"]: record for record in self.store.get_all_records()}
        vector_scores = {record["content"]: record["score"] for record in vector_records}
        results = []
        for text in ranked_texts:
            record = dict(
                all_records.get(
                    text,
                    {"content": text, "source": "Bilinmeyen kaynak", "page_number": None},
                )
            )
            record["score"] = vector_scores.get(text)
            results.append(record)
        return results

    @staticmethod
    def _source_label(source):
        if source.get("page_number"):
            return f"{source['source']}, sayfa {source['page_number']}"
        return source["source"]

    def _context_blocks(self, sources):
        return [
            f"[{number}] Kaynak: {self._source_label(source)}\n{source['content']}"
            for number, source in enumerate(sources, start=1)
        ]

    @staticmethod
    def _clean_answer(answer, max_sentences=4):
        text = (answer or "").replace("\x00", " ").strip()
        if not text:
            return text
        sentences = re.split(r"(?<=[.!?])\s+", text)
        unique_sentences = []
        seen = set()
        for sentence in sentences:
            clean = sentence.strip()
            key = re.sub(r"\W+", " ", clean.casefold()).strip()
            if clean and key and key not in seen:
                seen.add(key)
                unique_sentences.append(clean)
        return " ".join(unique_sentences[:max_sentences])

    @staticmethod
    def _model_says_missing(answer):
        normalized = (answer or "").casefold()
        return "dokümanlarda bulunamadı" in normalized or normalized.startswith("kaynak bulunamadı")

    @staticmethod
    def _fold_token(token):
        return token.translate(str.maketrans("çğıöşü", "cgiosu"))

    def _extractive_fallback(self, question, sources):
        """Küçük model kanıtı reddederse güçlü eşleşen kaynak cümlesini döndürür."""
        query_tokens = [self._fold_token(token) for token in self._tokens(question)]
        best = None
        for source_number, source in enumerate(sources, start=1):
            parts = re.split(r"(?<=[.!?])\s+|\s+[•]\s+", source["content"])
            for part in parts:
                sentence = re.sub(r"\s+", " ", part).strip(" -–—•|\t\r\n")
                sentence_tokens = [
                    self._fold_token(token) for token in self._tokens(sentence)
                ]
                matches = sum(
                    1
                    for query_token in query_tokens
                    if any(
                        query_token == token
                        or (
                            min(len(query_token), len(token)) >= 4
                            and query_token[:4] == token[:4]
                        )
                        for token in sentence_tokens
                    )
                )
                answer_signals = {"saat", "dakika", "gun", "hafta", "once", "sonra", "yil"}
                has_answer_signal = any(
                    token.isdigit() or token in answer_signals for token in sentence_tokens
                )
                candidate = (
                    matches + (2 if has_answer_signal else 0),
                    matches,
                    source.get("score") or 0.0,
                    -source_number,
                    sentence,
                )
                if sentence and (best is None or candidate > best):
                    best = candidate
        if best is None or best[1] < 2 or best[2] < 0.35:
            return None
        return f"{best[4]} [{-best[3]}]"

    def _general_answer(self, question):
        normalized_question = self._fold_token(question.casefold())
        for term, definition in GENERAL_GLOSSARY.items():
            if term in normalized_question:
                return f"Genel bilgi: {definition}"

        answer = self.runtime.chat(
            [
                {
                    "role": "system",
                    "content": (
                        "Answer in Turkish as a precise teacher. Use at most two short sentences. "
                        "For definition questions, give the definition in the first sentence. "
                        "Do not repeat yourself and do not make a list."
                    ),
                },
                {"role": "user", "content": question},
            ],
            max_tokens=80,
        )
        answer = self._clean_answer(answer, max_sentences=2)
        if not answer:
            return FALLBACK_MESSAGE
        if not answer.casefold().startswith("genel bilgi:"):
            answer = f"Genel bilgi: {answer}"
        return answer

    def answer(
        self,
        question,
        history=None,
        history_turns=2,
        allow_general_knowledge=False,
    ):
        started_at = time.perf_counter()
        question = (question or "").strip()
        if not question:
            raise ValueError("Soru boş olamaz.")

        if self.is_summary_question(question):
            summary, sources = self._extractive_summary(max_items=5)
            if not summary:
                return FALLBACK_MESSAGE, [], time.perf_counter() - started_at
            return summary, sources, time.perf_counter() - started_at

        sources = self.retrieve(question, top_n=3)
        if not sources:
            if allow_general_knowledge:
                return self._general_answer(question), [], time.perf_counter() - started_at
            return FALLBACK_MESSAGE, [], time.perf_counter() - started_at

        normalized_question = question.casefold()
        direct_fact_markers = ("ne zaman", "kaç", "nedir", "kimdir", "hangisi")
        if any(marker in normalized_question for marker in direct_fact_markers):
            extractive_answer = self._extractive_fallback(question, sources)
            if extractive_answer:
                return extractive_answer, sources, time.perf_counter() - started_at
            if allow_general_knowledge:
                return self._general_answer(question), [], time.perf_counter() - started_at
            return FALLBACK_MESSAGE, [], time.perf_counter() - started_at

        context = "\n\n".join(self._context_blocks(sources))
        history = history or []
        recent_history = history[-history_turns * 2 :] if history_turns else []
        answer = self.runtime.chat(
            [
                {
                    "role": "system",
                    "content": (
                        "You are a local document assistant. Answer in Turkish using only the supplied "
                        "sources. Append the relevant source number such as [1] to every factual sentence. "
                        f"If the sources are insufficient, output exactly '{FALLBACK_MESSAGE}'. "
                        "Answer directly in at most four short sentences."
                    ),
                },
                *recent_history,
                {
                    "role": "user",
                    "content": f"Kaynaklar:\n\n{context}\n\nSoru: {question}",
                },
            ],
            max_tokens=180,
        )
        answer = self._clean_answer(answer, max_sentences=4)
        if self._model_says_missing(answer) or not answer:
            extractive_answer = self._extractive_fallback(question, sources)
            if extractive_answer:
                return extractive_answer, sources, time.perf_counter() - started_at
            if allow_general_knowledge:
                return self._general_answer(question), [], time.perf_counter() - started_at
            return FALLBACK_MESSAGE, [], time.perf_counter() - started_at
        return answer, sources, time.perf_counter() - started_at

    def summarize(self):
        summary, _ = self._extractive_summary(max_items=5)
        return summary or FALLBACK_MESSAGE
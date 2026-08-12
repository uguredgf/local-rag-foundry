import re


class Reranker:
    """İlk adayları çevrimdışı, deterministik sözcük örtüşmesiyle yeniden sıralar."""

    @staticmethod
    def _tokens(text):
        return set(re.findall(r"\w+", (text or "").lower(), flags=re.UNICODE))

    def rerank(self, query, chunks, top_n=3):
        if not chunks or top_n <= 0:
            return []
        query_tokens = self._tokens(query)
        ranked = []
        for index, chunk in enumerate(chunks):
            chunk_tokens = self._tokens(chunk)
            overlap = len(query_tokens & chunk_tokens) / max(len(query_tokens), 1)
            original_rank = 1.0 / (index + 1)
            ranked.append((chunk, overlap * 0.65 + original_rank * 0.35))
        ranked.sort(key=lambda item: item[1], reverse=True)
        return [chunk for chunk, _ in ranked[:top_n]]
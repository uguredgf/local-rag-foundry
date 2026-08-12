import re


def fixed_chunker(text, chunk_size=700, overlap=100):
    """Metni sabit karakter aralıklarıyla, güvenli örtüşme kullanarak böler."""
    if chunk_size <= 0:
        raise ValueError("chunk_size pozitif olmalı")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap, 0 ile chunk_size arasında olmalı")
    normalized = " ".join((text or "").split())
    if not normalized:
        return []
    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(normalized), step):
        chunk = normalized[start : start + chunk_size].strip()
        if chunk:
            chunks.append(chunk)
        if start + chunk_size >= len(normalized):
            break
    return chunks


def sentence_chunker(text, sentences_per_chunk=5, overlap=1):
    """Cümle ortasında kesmeden metni parçalara ayırır."""
    if sentences_per_chunk <= 0:
        raise ValueError("sentences_per_chunk pozitif olmalı")
    if overlap < 0 or overlap >= sentences_per_chunk:
        raise ValueError("overlap, sentences_per_chunk değerinden küçük olmalı")
    sentences = re.split(r"(?<=[.!?])\s+", (text or "").strip())
    sentences = [" ".join(sentence.split()) for sentence in sentences if sentence.strip()]
    if not sentences:
        return []

    chunks = []
    step = sentences_per_chunk - overlap
    for start in range(0, len(sentences), step):
        chunk = " ".join(sentences[start : start + sentences_per_chunk]).strip()
        if chunk:
            chunks.append(chunk)
        if start + sentences_per_chunk >= len(sentences):
            break
    return chunks


def deduplicate_chunks(chunks):
    """Aynı metni tekrar indekslemeyi engeller; ilk kaydı korur."""
    unique = []
    seen = set()
    for chunk in chunks:
        normalized = " ".join((chunk or "").lower().split())
        if normalized and normalized not in seen:
            seen.add(normalized)
            unique.append(chunk.strip())
    return unique
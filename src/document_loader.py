"""Desteklenen yerel belgeleri RAG kayıtlarına dönüştürür."""

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader

from chunker import fixed_chunker, sentence_chunker

SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".md"}


def _split(text, strategy):
    if strategy == "sentence":
        return sentence_chunker(text)
    if strategy == "fixed":
        return fixed_chunker(text)
    raise ValueError(f"Bilinmeyen parçalama yöntemi: {strategy}")


def _decode_text(data):
    for encoding in ("utf-8-sig", "utf-16", "cp1254"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def extract_records(name, data, strategy="sentence"):
    """Bir PDF/TXT/MD dosyasından içerik, kaynak ve sayfa kayıtları çıkarır."""
    source = Path(name).name
    extension = Path(source).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError(f"Desteklenmeyen dosya türü: {extension or 'uzantısız'}")

    sections = []
    if extension == ".pdf":
        reader = PdfReader(BytesIO(data))
        sections = [((page.extract_text() or ""), number) for number, page in enumerate(reader.pages, 1)]
    else:
        sections = [(_decode_text(data), None)]

    records = []
    seen = set()
    for text, page_number in sections:
        for chunk in _split(text, strategy):
            key = " ".join(chunk.lower().split())
            if key and key not in seen:
                seen.add(key)
                records.append(
                    {"content": chunk, "source": source, "page_number": page_number}
                )
    return records


def extract_paths(paths, strategy="sentence"):
    records = []
    names = []
    for path_value in paths:
        path = Path(path_value)
        file_records = extract_records(path.name, path.read_bytes(), strategy)
        if file_records:
            records.extend(file_records)
            names.append(path.name)
    return records, names
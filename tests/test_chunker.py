import pytest

from chunker import fixed_chunker, sentence_chunker


def test_sentence_chunker_keeps_one_sentence_overlap():
    text = "Bir. Iki. Uc. Dort. Bes. Alti."
    chunks = sentence_chunker(text, sentences_per_chunk=5, overlap=1)
    assert len(chunks) == 2
    assert "Bir." in chunks[0]
    assert "Bes." in chunks[0]
    assert chunks[1].startswith("Bes.")
    assert "Alti." in chunks[1]


def test_chunkers_ignore_empty_text():
    assert sentence_chunker("  ") == []
    assert fixed_chunker("\n\t") == []


def test_chunkers_reject_non_progressing_overlap():
    with pytest.raises(ValueError):
        sentence_chunker("Bir. Iki.", sentences_per_chunk=2, overlap=2)
    with pytest.raises(ValueError):
        fixed_chunker("metin", chunk_size=10, overlap=10)
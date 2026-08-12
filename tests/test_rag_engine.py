from rag_engine import FALLBACK_MESSAGE, RAGEngine
from sqlite_store import SQLiteStore


class FakeRuntime:
    def __init__(self, query_vector, response="İlk yanıt hedefi 1 saattir. [1]"):
        self.query_vector = query_vector
        self.response = response
        self.messages = None
        self.embed_calls = 0

    def embed_single(self, _text):
        self.embed_calls += 1
        return self.query_vector

    def chat(self, messages, max_tokens=250):
        self.messages = messages
        return self.response


def make_store(tmp_path):
    store = SQLiteStore(str(tmp_path / "rag.db"))
    store.add_chunks(
        ["P1 destek talebinin ilk yanıt hedefi 1 saattir.", "Planlı izin beş gün önce girilir."],
        [[1.0, 0.0], [0.0, 1.0]],
        ["destek.pdf", "izin.pdf"],
        [2, 4],
    )
    return store


def test_engine_returns_source_grounded_answer(tmp_path):
    runtime = FakeRuntime([1.0, 0.0])
    engine = RAGEngine(runtime, make_store(tmp_path))
    answer, sources, _ = engine.answer("P1 yanıt hedefini açıkla.")
    assert "1 saattir" in answer
    assert sources[0]["source"] == "destek.pdf"
    assert "[1] Kaynak: destek.pdf, sayfa 2" in runtime.messages[-1]["content"]


def test_engine_skips_llm_for_unrelated_question(tmp_path):
    runtime = FakeRuntime([-1.0, 0.0])
    engine = RAGEngine(runtime, make_store(tmp_path))
    answer, sources, _ = engine.answer("Hava nasıl?")
    assert answer == FALLBACK_MESSAGE
    assert sources == []
    assert runtime.messages is None


def test_summary_uses_representative_collection_without_embedding_search(tmp_path):
    runtime = FakeRuntime([-1.0, 0.0], response="• Destek hedefleri [1]\n• İzin süreci [2]")
    engine = RAGEngine(runtime, make_store(tmp_path))
    answer, sources, _ = engine.answer("Belgeleri özetle")
    assert answer.startswith("-")
    assert len(sources) == 2
    assert runtime.embed_calls == 0
    assert runtime.messages is None


def test_general_knowledge_mode_can_answer_without_documents(tmp_path):
    runtime = FakeRuntime([1.0], response="Genel bilgi: Denklem, iki ifadenin eşitliğidir.")
    store = SQLiteStore(str(tmp_path / "empty.db"))
    engine = RAGEngine(runtime, store)
    answer, sources, _ = engine.answer(
        "Gökkuşağı nedir?", allow_general_knowledge=True
    )
    assert answer.startswith("Genel bilgi:")
    assert sources == []
    assert runtime.messages is not None

def test_engine_uses_strong_extractive_evidence_when_model_rejects_it(tmp_path):
    runtime = FakeRuntime([0.0, 1.0], response=FALLBACK_MESSAGE)
    engine = RAGEngine(runtime, make_store(tmp_path))
    answer, sources, _ = engine.answer("Planlı izin ne zaman girilir?")
    assert "beş gün önce" in answer
    assert answer.endswith("[1]")
    assert sources[0]["source"] == "izin.pdf"

def test_general_knowledge_uses_local_study_glossary_for_equation(tmp_path):
    runtime = FakeRuntime([1.0], response="yanlış model cevabı")
    store = SQLiteStore(str(tmp_path / "empty.db"))
    engine = RAGEngine(runtime, store)
    answer, sources, _ = engine.answer("Denklem nedir?", allow_general_knowledge=True)
    assert "iki matematiksel ifadenin eşit" in answer
    assert sources == []
    assert runtime.messages is None

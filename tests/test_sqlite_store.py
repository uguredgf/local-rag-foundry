from sqlite_store import SQLiteStore, has_relevant_results


def test_sqlite_store_returns_nearest_chunk_with_source(tmp_path):
    store = SQLiteStore(str(tmp_path / "rag.db"))
    store.add_chunks(
        ["Yapay zeka metinleri analiz eder.", "Blokzincir kayıtları dağıtıktır."],
        [[1.0, 0.0], [0.0, 1.0]],
        ["yapay_zeka.pdf", "blokzincir.pdf"],
        [2, 5],
    )
    result = store.search_with_metadata([0.9, 0.1], top_k=1)
    assert len(result) == 1
    assert result[0]["content"] == "Yapay zeka metinleri analiz eder."
    assert result[0]["source"] == "yapay_zeka.pdf"
    assert result[0]["page_number"] == 2
    assert result[0]["score"] > 0.9


def test_relevance_threshold_rejects_unrelated_results():
    assert has_relevant_results([{"score": 0.35}])
    assert not has_relevant_results([{"score": 0.34}])
    assert not has_relevant_results([])


def test_replace_chunks_is_persistent_and_updates_source_stats(tmp_path):
    database = tmp_path / "rag.db"
    store = SQLiteStore(str(database))
    store.add_chunks(["eski"], [[1.0]], ["eski.txt"], [None])
    store.replace_chunks(
        ["yeni bir", "yeni iki"],
        [[1.0, 0.0], [0.0, 1.0]],
        ["yeni.txt", "yeni.txt"],
        [1, 2],
    )
    reopened = SQLiteStore(str(database))
    assert reopened.count() == 2
    assert reopened.list_sources() == [
        {"source": "yeni.txt", "chunk_count": 2, "page_count": 2}
    ]
from hybrid_search import HybridSearch


def test_empty_index_returns_no_results():
    search = HybridSearch()
    search.index([])
    assert search.keyword_search("herhangi bir soru") == []
    assert search.hybrid_search("soru", [], n=3) == []
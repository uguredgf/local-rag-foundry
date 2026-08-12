from document_loader import extract_records


def test_extracts_utf8_text_with_source_metadata():
    records = extract_records(
        "notlar.txt",
        "Birinci bilgi. İkinci bilgi.".encode("utf-8"),
        strategy="sentence",
    )
    assert records
    assert records[0]["source"] == "notlar.txt"
    assert records[0]["page_number"] is None
    assert "Birinci bilgi" in records[0]["content"]


def test_rejects_unsupported_extension():
    try:
        extract_records("veri.csv", b"a,b", strategy="sentence")
    except ValueError as error:
        assert "Desteklenmeyen" in str(error)
    else:
        raise AssertionError("Desteklenmeyen uzantı kabul edildi")
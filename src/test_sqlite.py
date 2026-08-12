"""SQLite katmanı için bağımsız, model gerektirmeyen hızlı kontrol."""

from pathlib import Path
import tempfile

from sqlite_store import SQLiteStore


with tempfile.TemporaryDirectory() as directory:
    store = SQLiteStore(str(Path(directory) / "smoke.db"))
    store.add_chunks(
        ["Yapay zeka metinleri analiz eder.", "Blokzincir kayıtları dağıtıktır."],
        [[1.0, 0.0], [0.0, 1.0]],
        ["yapay_zeka.txt", "blokzincir.txt"],
        [None, None],
    )
    result = store.search_with_metadata([0.9, 0.1], top_k=1)[0]
    assert result["source"] == "yapay_zeka.txt"
    print("SQLite smoke testi başarılı.")
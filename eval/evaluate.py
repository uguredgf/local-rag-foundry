"""SQLite + Foundry embedding retrieval değerlendirmesi.

Kullanım: python eval/evaluate.py data/demo_docs
"""

import json
import sys
import time
from pathlib import Path

from pypdf import PdfReader

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from chunker import sentence_chunker
from foundry_runtime import FoundryRuntime
from sqlite_store import SQLiteStore


def load_cases():
    return json.loads((Path(__file__).with_name("test_cases.json")).read_text(encoding="utf-8"))


def pdf_paths(input_path):
    path = Path(input_path)
    if path.is_file() and path.suffix.lower() == ".pdf":
        return [path]
    if path.is_dir():
        paths = sorted(path.glob("*.pdf"))
        if paths:
            return paths
    raise ValueError("PDF dosyası veya en az bir PDF içeren klasör belirtin.")


def evaluate(input_path):
    records = []
    for pdf_path in pdf_paths(input_path):
        reader = PdfReader(pdf_path)
        for page_number, page in enumerate(reader.pages, start=1):
            records.extend(
                {
                    "content": chunk,
                    "page_number": page_number,
                    "source": pdf_path.name,
                }
                for chunk in sentence_chunker(page.extract_text() or "")
            )
    if not records:
        raise ValueError("PDF'lerde okunabilir metin bulunamadı.")

    runtime = FoundryRuntime()
    store = SQLiteStore(str(PROJECT_ROOT / "data" / "eval_database.db"))
    store.clear()
    started_at = time.perf_counter()
    store.add_chunks(
        [record["content"] for record in records],
        runtime.embed([record["content"] for record in records]),
        [record["source"] for record in records],
        [record["page_number"] for record in records],
    )

    results = []
    for case in load_cases():
        retrieved = store.search_with_metadata(runtime.embed_single(case["question"]), top_k=3)
        found = " ".join(item["content"].lower() for item in retrieved)
        expected = [term.lower() for term in case["expected_terms"]]
        matched = [term for term in expected if term in found]
        results.append(
            {
                "question": case["question"],
                "top_3_term_coverage": round(len(matched) / len(expected), 2),
                "matched_terms": matched,
                "sources": [f"{item['source']} p.{item['page_number']}" for item in retrieved],
            }
        )

    report = {
        "document_count": len({record["source"] for record in records}),
        "chunk_count": len(records),
        "retrieval_duration_seconds": round(time.perf_counter() - started_at, 2),
        "average_top_3_term_coverage": round(
            sum(item["top_3_term_coverage"] for item in results) / len(results), 2
        ),
        "results": results,
    }
    output = Path(__file__).with_name("retrieval_results.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Kullanım: python eval/evaluate.py data/demo_docs")
    evaluate(sys.argv[1])

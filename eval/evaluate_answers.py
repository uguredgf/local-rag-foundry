"""Gerçek Foundry sohbet modeliyle çevrimdışı uçtan uca kabul değerlendirmesi."""

import json
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from document_loader import extract_paths
from foundry_runtime import FoundryRuntime
from rag_engine import FALLBACK_MESSAGE, RAGEngine
from sqlite_store import SQLiteStore


FOLD_TABLE = str.maketrans("çğıöşü", "cgiosu")


def normalize(text):
    return text.casefold().translate(FOLD_TABLE)


ANSWER_CASES = [
    {
        "question": "P1 seviyesindeki destek talebinin ilk yanıt hedefi nedir?",
        "expected_terms": ["1 saat"],
    },
    {
        "question": "Planlı izin talebi ne zaman girilmelidir?",
        "expected_terms": ["beş iş günü"],
    },
    {
        "question": "İzmir bugün kaç derece?",
        "expected_fallback": True,
    },
]


def evaluate():
    demo_paths = sorted((PROJECT_ROOT / "data" / "demo_docs").glob("*.pdf"))
    records, _ = extract_paths(demo_paths, "sentence")
    runtime = FoundryRuntime()
    store = SQLiteStore(str(PROJECT_ROOT / "data" / "answer_eval_database.db"))
    store.replace_chunks(
        [record["content"] for record in records],
        runtime.embed([record["content"] for record in records]),
        [record["source"] for record in records],
        [record["page_number"] for record in records],
    )
    engine = RAGEngine(runtime, store)

    warm_started = time.perf_counter()
    model_id = runtime.warm_chat_model()
    warm_seconds = time.perf_counter() - warm_started

    results = []
    for case in ANSWER_CASES:
        answer, sources, elapsed = engine.answer(case["question"])
        normalized = normalize(answer)
        if case.get("expected_fallback"):
            passed = answer == FALLBACK_MESSAGE and not sources
        else:
            passed = (
                all(normalize(term) in normalized for term in case["expected_terms"])
                and bool(sources)
            )
        results.append(
            {
                "question": case["question"],
                "answer": answer,
                "sources": [
                    f"{item['source']} p.{item['page_number']}" for item in sources
                ],
                "elapsed_seconds": round(elapsed, 2),
                "passed": passed,
            }
        )

    summary_started = time.perf_counter()
    summary, summary_sources, _ = engine.answer("Bu koleksiyonu özetle.")
    results.append(
        {
            "question": "Bu koleksiyonu özetle.",
            "answer": summary,
            "source_count": len(summary_sources),
            "elapsed_seconds": round(time.perf_counter() - summary_started, 2),
            "passed": bool(summary_sources) and summary != FALLBACK_MESSAGE,
        }
    )

    report = {
        "model_id": model_id,
        "model_warmup_seconds": round(warm_seconds, 2),
        "all_passed": all(item["passed"] for item in results),
        "results": results,
    }
    output = Path(__file__).with_name("answer_results.json")
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    evaluate()
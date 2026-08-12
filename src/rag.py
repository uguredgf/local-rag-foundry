"""Yerel RAG ürününün komut satırı arayüzü."""

import argparse
from pathlib import Path

from document_loader import SUPPORTED_EXTENSIONS, extract_paths
from foundry_runtime import FoundryRuntime
from rag_engine import RAGEngine
from sqlite_store import SQLiteStore

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATABASE = PROJECT_ROOT / "data" / "rag_database.db"


def document_paths(value):
    path = Path(value)
    if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS:
        return [path]
    if path.is_dir():
        paths = sorted(
            item for item in path.iterdir() if item.is_file() and item.suffix.lower() in SUPPORTED_EXTENSIONS
        )
        if paths:
            return paths
    raise ValueError("PDF, TXT, MD dosyası veya bu dosyaları içeren bir klasör belirtin.")


def build_parser():
    parser = argparse.ArgumentParser(description="Microsoft Foundry Local tabanlı yerel RAG")
    parser.add_argument("--documents", help="İndekslenecek belge veya klasör")
    parser.add_argument("--question", help="Tek soru sor ve çık")
    parser.add_argument("--fixed-chunks", action="store_true", help="Sabit boyutlu chunking kullan")
    parser.add_argument("--prepare-only", action="store_true", help="İndekslemeden sonra soru sorma")
    parser.add_argument("--database", default=str(DEFAULT_DATABASE), help="SQLite dosyası")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    runtime = FoundryRuntime()
    store = SQLiteStore(args.database)

    if args.documents:
        strategy = "fixed" if args.fixed_chunks else "sentence"
        records, names = extract_paths(document_paths(args.documents), strategy)
        if not records:
            raise SystemExit("Belgelerde indekslenebilir metin bulunamadı.")
        print(f"{len(names)} belge için embedding üretiliyor...")
        embeddings = runtime.embed([record["content"] for record in records])
        store.replace_chunks(
            [record["content"] for record in records],
            embeddings,
            [record["source"] for record in records],
            [record["page_number"] for record in records],
        )
        print(f"{len(records)} bilgi parçası SQLite'a kaydedildi.")

    if args.prepare_only:
        return
    if not store.count():
        raise SystemExit("Bilgi tabanı boş. Önce --documents ile belge veya klasör belirtin.")

    engine = RAGEngine(runtime, store)

    def ask(question):
        answer, sources, elapsed = engine.answer(question, history=[], history_turns=0)
        print(f"\nYanıt: {answer}")
        for number, source in enumerate(sources, start=1):
            page = f", sayfa {source['page_number']}" if source.get("page_number") else ""
            print(f"  [{number}] {source['source']}{page}")
        print(f"  Süre: {elapsed:.1f} sn\n")

    if args.question:
        ask(args.question)
        return

    print("Sorunuzu yazın; çıkmak için 'exit'.")
    while True:
        question = input("Soru: ").strip()
        if question.lower() in {"exit", "quit", "çık", "cik"}:
            break
        if question:
            ask(question)


if __name__ == "__main__":
    main()
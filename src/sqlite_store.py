import json
import math
import os
import sqlite3

RELEVANCE_THRESHOLD = 0.35


def has_relevant_results(records, threshold=RELEVANCE_THRESHOLD):
    """En iyi cosine skoru düşükse kaynakları soruyla ilgisiz kabul eder."""
    return bool(records) and records[0]["score"] >= threshold


class SQLiteStore:
    """Yerel RAG bilgisini SQLite içinde saklar ve cosine araması uygular."""

    def __init__(self, db_path="data/rag_database.db"):
        self.db_path = db_path
        directory = os.path.dirname(db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    content TEXT NOT NULL,
                    embedding TEXT NOT NULL,
                    source TEXT NOT NULL,
                    page_number INTEGER
                )
            """)
            columns = {row[1] for row in conn.execute("PRAGMA table_info(documents)")}
            if "page_number" not in columns:
                conn.execute("ALTER TABLE documents ADD COLUMN page_number INTEGER")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_documents_source ON documents(source)")

    def clear(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM documents")

    @staticmethod
    def _validate_rows(chunks, embeddings, sources, page_numbers):
        lengths = {len(chunks), len(embeddings), len(sources), len(page_numbers)}
        if len(lengths) != 1:
            raise ValueError("chunks, embeddings, sources ve page_numbers aynı uzunlukta olmalı")
        if embeddings:
            dimension = len(embeddings[0])
            if dimension == 0 or any(len(vector) != dimension for vector in embeddings):
                raise ValueError("Tüm embedding vektörleri aynı ve sıfırdan büyük boyutta olmalı")

    def add_chunks(self, chunks, embeddings, sources, page_numbers=None):
        if page_numbers is None:
            page_numbers = [None] * len(chunks)
        self._validate_rows(chunks, embeddings, sources, page_numbers)
        rows = [
            (chunk, json.dumps(embedding), source, page_number)
            for chunk, embedding, source, page_number in zip(
                chunks, embeddings, sources, page_numbers
            )
        ]
        with sqlite3.connect(self.db_path) as conn:
            conn.executemany(
                "INSERT INTO documents (content, embedding, source, page_number) VALUES (?, ?, ?, ?)",
                rows,
            )

    def replace_chunks(self, chunks, embeddings, sources, page_numbers=None):
        """Bilgi tabanını tek transaction içinde güvenle yeniler."""
        if page_numbers is None:
            page_numbers = [None] * len(chunks)
        self._validate_rows(chunks, embeddings, sources, page_numbers)
        rows = [
            (chunk, json.dumps(embedding), source, page_number)
            for chunk, embedding, source, page_number in zip(
                chunks, embeddings, sources, page_numbers
            )
        ]
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM documents")
            conn.executemany(
                "INSERT INTO documents (content, embedding, source, page_number) VALUES (?, ?, ?, ?)",
                rows,
            )

    @staticmethod
    def _cosine_similarity(vec1, vec2):
        if len(vec1) != len(vec2):
            return 0.0
        dot = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = math.sqrt(sum(a * a for a in vec1))
        norm2 = math.sqrt(sum(b * b for b in vec2))
        return 0.0 if norm1 == 0 or norm2 == 0 else dot / (norm1 * norm2)

    def search_with_metadata(self, query_embedding, top_k=5):
        if top_k <= 0:
            return []
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT content, embedding, source, page_number FROM documents"
            ).fetchall()
        scored = []
        for content, embedding_json, source, page_number in rows:
            score = self._cosine_similarity(query_embedding, json.loads(embedding_json))
            scored.append(
                {
                    "content": content,
                    "source": source,
                    "page_number": page_number,
                    "score": score,
                }
            )
        return sorted(scored, key=lambda item: item["score"], reverse=True)[:top_k]

    def get_records_for_contents(self, contents):
        if not contents:
            return []
        placeholders = ",".join("?" for _ in contents)
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                f"SELECT content, source, page_number FROM documents WHERE content IN ({placeholders})",
                list(contents),
            ).fetchall()
        return [
            {"content": content, "source": source, "page_number": page_number}
            for content, source, page_number in rows
        ]

    def get_all_records(self):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT content, source, page_number FROM documents ORDER BY id"
            ).fetchall()
        return [
            {"content": content, "source": source, "page_number": page_number}
            for content, source, page_number in rows
        ]

    def list_sources(self):
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT source, COUNT(*) AS chunk_count, MAX(page_number) AS page_count
                FROM documents
                GROUP BY source
                ORDER BY source
                """
            ).fetchall()
        return [
            {"source": source, "chunk_count": chunk_count, "page_count": page_count}
            for source, chunk_count, page_count in rows
        ]

    def count(self):
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
"""Geriye uyumlu belge hazırlama komutu.

Kullanım: python src/ingest.py data/demo_docs
"""

import sys

from rag import main


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Kullanım: python src/ingest.py <belge-veya-klasör>")
    main(["--documents", sys.argv[1], "--prepare-only"])
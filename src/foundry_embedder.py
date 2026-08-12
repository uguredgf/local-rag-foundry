"""Geriye uyumlu Foundry embedding sağlayıcısı."""

from foundry_runtime import EMBEDDING_MODEL, FoundryRuntime


class FoundryEmbedder:
    def __init__(self, model=EMBEDDING_MODEL):
        if model != EMBEDDING_MODEL:
            raise ValueError(f"Bu ürünün desteklediği embedding modeli: {EMBEDDING_MODEL}")
        self.runtime = FoundryRuntime()

    def embed(self, texts):
        return self.runtime.embed(texts)

    def embed_single(self, text):
        return self.runtime.embed_single(text)
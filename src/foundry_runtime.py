"""Microsoft Foundry Local için tek, tamamen yerel çalışma zamanı katmanı."""

from pathlib import Path
import time

from foundry_local_sdk import Configuration, FoundryLocalManager
from foundry_local_sdk.logging_helper import LogLevel

EMBEDDING_MODEL = "qwen3-embedding-0.6b"
CHAT_MODEL = "phi-4-mini"


class FoundryRuntime:
    def __init__(self):
        if FoundryLocalManager.instance is None:
            app_data = Path("data") / "foundry_runtime"
            FoundryLocalManager.initialize(
                Configuration(
                    app_name="local-rag-assistant",
                    app_data_dir=str(app_data.resolve()),
                    log_level=LogLevel.ERROR,
                )
            )
        self.manager = FoundryLocalManager.instance

    def resolve_model(self, alias):
        """Önce önbellekteki CPU varyantını seçerek EP uyuşmazlığını önler."""
        model = self.manager.catalog.get_model(alias)
        if model is None:
            raise RuntimeError(f"Foundry kataloğunda '{alias}' modeli bulunamadı.")
        variants = list(getattr(model, "variants", []) or [])
        cpu_variants = [variant for variant in variants if "generic-cpu" in variant.id.lower()]
        cached_cpu = next((variant for variant in cpu_variants if variant.is_cached), None)
        return cached_cpu or (cpu_variants[0] if cpu_variants else model)

    def _get_loaded_model(self, alias):
        model = self.resolve_model(alias)
        if not model.is_cached:
            model.download()
        if not model.is_loaded:
            model.load()
        return model

    def embed(self, texts):
        if isinstance(texts, str):
            texts = [texts]
        if not texts:
            return []

        last_error = None
        for attempt in range(3):
            model = None
            try:
                model = self._get_loaded_model(EMBEDDING_MODEL)
                response = model.get_embedding_client().generate_embeddings(texts)
                return [item.embedding for item in response.data]
            except Exception as error:
                last_error = error
                if attempt == 2:
                    break
                try:
                    if model is not None and model.is_loaded:
                        model.unload()
                except Exception:
                    pass
                time.sleep(attempt + 1)

        raise RuntimeError(
            "Embedding modeli üç denemeden sonra yanıt veremedi. "
            "Foundry Local kurulumunu kontrol edip tekrar deneyin."
        ) from last_error

    def embed_single(self, text):
        if not text or not text.strip():
            raise ValueError("Embedding için boş metin kullanılamaz.")
        return self.embed([text])[0]

    def warm_chat_model(self):
        """İlk soru öncesi sohbet modelini belleğe alır ve seçilen varyantı döndürür."""
        return self._get_loaded_model(CHAT_MODEL).id

    def chat(self, messages, max_tokens=250):
        model = self._get_loaded_model(CHAT_MODEL)
        client = model.get_chat_client()
        # Phi-4 CPU varyantında özel örnekleme ayarları bozuk token çıktısı üretebildiği
        # için Foundry model varsayılanlarını koru.
        client.settings.max_tokens = max_tokens
        response = client.complete_chat(messages)
        return response.choices[0].message.content.strip()

    def model_status(self):
        """Arayüz ve sağlık kontrolleri için yerel model durumunu döndürür."""
        status = {}
        for label, alias in (("embedding", EMBEDDING_MODEL), ("chat", CHAT_MODEL)):
            model = self.resolve_model(alias)
            status[label] = {
                "alias": alias,
                "id": model.id,
                "cached": model.is_cached,
                "loaded": model.is_loaded,
            }
        return status
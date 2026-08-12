"""Çevrimdışı kullanım öncesi gerekli Foundry Local modellerini indirir."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from foundry_runtime import CHAT_MODEL, EMBEDDING_MODEL, FoundryRuntime


def download_with_progress(model):
    last_reported = {"value": -5}

    def report(percent):
        current = int(percent)
        if current >= last_reported["value"] + 5 or current == 100:
            last_reported["value"] = current
            print(f"  %{current}", flush=True)

    model.download(progress_callback=report)


def main():
    runtime = FoundryRuntime()
    for alias in (EMBEDDING_MODEL, CHAT_MODEL):
        # CUDA/NPU desteği olmayan cihazlarda da aynı, güvenli CPU varyantını indir.
        model = runtime.resolve_model(alias)
        if model.is_cached:
            print(f"{alias}: zaten hazır", flush=True)
            continue
        print(f"{alias}: indirme doğrulanıyor ve kaldığı yerden sürdürülüyor...", flush=True)
        download_with_progress(model)
        print(f"{alias}: hazır", flush=True)
    print("Tüm modeller hazır. Uygulama artık ağ bağlantısı olmadan kullanılabilir.", flush=True)


if __name__ == "__main__":
    main()
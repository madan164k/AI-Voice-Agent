import argparse
import sys
import urllib.request
from pathlib import Path

PIPER_VOICE_CATALOG = {
    "en_US-lessac-medium": {
        "onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx",
        "json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_US/lessac/medium/en_US-lessac-medium.onnx.json",
        "desc": "US English, Lessac (medium quality, 22.05kHz)",
    },
    "en_IN-catherine-medium": {
        "onnx": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_IN/catherine/medium/en_IN-catherine-medium.onnx",
        "json": "https://huggingface.co/rhasspy/piper-voices/resolve/main/en/en_IN/catherine/medium/en_IN-catherine-medium.onnx.json",
        "desc": "Indian English, Catherine (22.05kHz)",
    },
}

DEFAULT_VOICE = "en_US-lessac-medium"


def _download_file(url: str, dest_path: Path):
    if dest_path.exists() and dest_path.stat().st_size > 0:
        print(f"  Already exists: {dest_path.name}")
        return

    print(f"  Downloading: {dest_path.name}...")

    def _progress(count, block_size, total_size):
        if total_size > 0:
            percent = int(count * block_size * 100 / total_size)
            sys.stdout.write(f"\r  Progress: {percent}%")
            sys.stdout.flush()

    dest_path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = dest_path.with_suffix(dest_path.suffix + ".tmp")
    try:
        urllib.request.urlretrieve(url, temp_path, reporthook=_progress)
        print()
        temp_path.rename(dest_path)
        print(f"  Saved {dest_path.name}")
    except Exception as exc:
        if temp_path.exists():
            temp_path.unlink()
        raise RuntimeError(f"Download failed for {url}: {exc}") from exc


def download_piper_voice(voice_name: str = DEFAULT_VOICE, target_dir: Path = Path("models/piper")):
    if voice_name not in PIPER_VOICE_CATALOG:
        print(f"Unknown voice: '{voice_name}'. Available voices: {', '.join(PIPER_VOICE_CATALOG.keys())}")
        sys.exit(1)

    voice_meta = PIPER_VOICE_CATALOG[voice_name]
    print(f"\nDownloading Piper voice: {voice_name} ({voice_meta['desc']})")

    onnx_file = target_dir / f"{voice_name}.onnx"
    json_file = target_dir / f"{voice_name}.onnx.json"

    _download_file(voice_meta["onnx"], onnx_file)
    _download_file(voice_meta["json"], json_file)
    print("Piper voice files ready.")


def prewarm_whisper(model_size: str = "tiny"):
    print(f"\nPre-caching Faster-Whisper ({model_size})...")
    try:
        from faster_whisper import WhisperModel
        WhisperModel(model_size, device="cpu", compute_type="int8")
        print("Whisper model cached.")
    except ImportError:
        print("Note: 'faster-whisper' is not installed yet. Run: pip install faster-whisper")
    except Exception as err:
        print(f"Could not cache Whisper model: {err}")


def main():
    parser = argparse.ArgumentParser(description="Download voice models for MCP Voice Agent.")
    parser.add_argument(
        "--voice",
        default=DEFAULT_VOICE,
        choices=list(PIPER_VOICE_CATALOG.keys()),
        help=f"Piper voice model name (default: {DEFAULT_VOICE})",
    )
    parser.add_argument(
        "--whisper-model",
        default="tiny",
        help="Whisper model size to cache (default: 'tiny')",
    )
    parser.add_argument(
        "--skip-whisper",
        action="store_true",
        help="Skip downloading Whisper model",
    )
    args = parser.parse_args()

    download_piper_voice(args.voice)
    if not args.skip_whisper:
        prewarm_whisper(args.whisper_model)

    print("\nModel setup completed successfully.")


if __name__ == "__main__":
    main()

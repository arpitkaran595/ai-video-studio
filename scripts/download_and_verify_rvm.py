"""
scripts/download_and_verify_rvm.py — Secure downloader and SHA-256 authenticator
for RobustVideoMatting MobileNetV3 FP32 ONNX weights.
"""

import datetime
import hashlib
import json
from pathlib import Path
import sys
import urllib.request

EXPECTED_URL = "https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx"
EXPECTED_SHA256 = "88d4531297118f595bf2fd60f6f566aec2e559393802d1f436c380f0cbbd2828"
EXPECTED_SIZE_BYTES = 14990000

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "assets" / "models"
TARGET_FILE = MODELS_DIR / "rvm_mobilenetv3_fp32.onnx"
TEMP_FILE = MODELS_DIR / "rvm_mobilenetv3_fp32.onnx.tmp"
QUARANTINE_FILE = MODELS_DIR / "rvm_mobilenetv3_fp32.quarantine"
METADATA_FILE = MODELS_DIR / "rvm_mobilenetv3_fp32.json"


def download_and_verify() -> None:
    print(f"[Preflight] Project root: {PROJECT_ROOT}")
    MODELS_DIR.mkdir(parents=True, exist_ok=True)

    if TARGET_FILE.exists():
        print(f"[Check] Target file already exists at {TARGET_FILE}. Verifying SHA-256...")
        hasher = hashlib.sha256()
        with open(TARGET_FILE, "rb") as f:
            while chunk := f.read(65536):
                hasher.update(chunk)
        actual_hash = hasher.hexdigest().lower()
        if actual_hash == EXPECTED_SHA256.lower():
            print(f"[Verified] Existing file SHA-256 MATCHES expected:\n  {actual_hash}")
            write_metadata(actual_hash, TARGET_FILE.stat().st_size, "VERIFIED_AUTHENTIC_EXISTING")
            return
        else:
            print(f"[ERROR] Existing file SHA-256 MISMATCH: {actual_hash} vs {EXPECTED_SHA256}")
            sys.exit(1)

    print(f"[Download] Downloading official weights from {EXPECTED_URL}...")
    req = urllib.request.Request(
        EXPECTED_URL,
        headers={"User-Agent": "AI-Video-Studio-RVM-Downloader/1.0"}
    )

    hasher = hashlib.sha256()
    total_bytes = 0

    with urllib.request.urlopen(req) as resp, open(TEMP_FILE, "wb") as out_f:
        while chunk := resp.read(65536):
            hasher.update(chunk)
            out_f.write(chunk)
            total_bytes += len(chunk)

    actual_hash = hasher.hexdigest().lower()
    print(f"[Download] Complete. Downloaded {total_bytes:,} bytes.")
    print(f"[Verify] Computed SHA-256: {actual_hash}")
    print(f"[Verify] Expected SHA-256: {EXPECTED_SHA256.lower()}")

    if actual_hash != EXPECTED_SHA256.lower():
        print("[CRITICAL ERROR] SHA-256 mismatch! Quarantining file...")
        TEMP_FILE.rename(QUARANTINE_FILE)
        write_metadata(actual_hash, total_bytes, "QUARANTINED_HASH_MISMATCH")
        raise RuntimeError(f"SHA-256 verification failed! {actual_hash} != {EXPECTED_SHA256}")

    print("[Success] SHA-256 character-for-character verification passed.")
    TEMP_FILE.rename(TARGET_FILE)
    print(f"[Saved] Authentic model stored at: {TARGET_FILE}")
    write_metadata(actual_hash, total_bytes, "VERIFIED_AUTHENTIC")


def write_metadata(sha256_hash: str, size_bytes: int, status: str) -> None:
    metadata = {
        "model_name": "rvm_mobilenetv3_fp32.onnx",
        "model_architecture": "RobustVideoMatting MobileNetV3 FP32",
        "official_repo": "https://github.com/PeterL1n/RobustVideoMatting",
        "release_tag": "v1.0.0",
        "download_url": EXPECTED_URL,
        "license": "GPL-3.0",
        "file_path": str(TARGET_FILE),
        "file_size_bytes": size_bytes,
        "expected_sha256": EXPECTED_SHA256,
        "verified_sha256": sha256_hash,
        "status": status,
        "verification_timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "input_tensor_names": ["src", "r1i", "r2i", "r3i", "r4i", "downsample_ratio"],
        "output_tensor_names": ["fgr", "pha", "r1o", "r2o", "r3o", "r4o"],
        "execution_provider": "CPUExecutionProvider"
    }
    with open(METADATA_FILE, "w", encoding="utf-8") as f:
        json.dump(metadata, f, indent=2)
    print(f"[Metadata] Metadata recorded at: {METADATA_FILE}")


if __name__ == "__main__":
    download_and_verify()

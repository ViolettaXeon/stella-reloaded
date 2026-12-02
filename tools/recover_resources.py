"""Recover the supplied Stella APK's resources for private porting research.

The resource container format and resource key are corroborated against
LambdaEd1th/angrybirdsstella-rehost, commit
a806e565f126edae30cb4c993e9b760c1a3de371 (AGPL-3.0-or-later).
This script does not modify or execute the original APK.
"""
from collections import Counter
from pathlib import Path, PurePosixPath
import hashlib
import io
import json
import re
import zipfile

from cryptography.hazmat.primitives import padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
import py7zr
from py7zr.io import BytesIOFactory

ROOT = Path(__file__).resolve().parent
APK = ROOT / "Stella-1.1.5.apk"
OUTPUT = ROOT / "recovered"
PUBLIC_REFERENCE = ROOT / "rehost/crates/stella-assets/src/crypto.rs"
KEY = re.search(rb'RESOURCE_KEY:.*?b"([^"]+)"', PUBLIC_REFERENCE.read_bytes()).group(1)
SEVEN_Z = bytes.fromhex("377abcaf271c")


def decode(data):
    if not data or len(data) % 16:
        return data, "plain"
    decryptor = Cipher(algorithms.AES(KEY), modes.CBC(bytes(16))).decryptor()
    candidate = decryptor.update(data) + decryptor.finalize()
    try:
        unpadder = padding.PKCS7(128).unpadder()
        candidate = unpadder.update(candidate) + unpadder.finalize()
    except ValueError:
        return data, "plain"
    if not candidate.startswith(SEVEN_Z):
        return data, "plain"
    with py7zr.SevenZipFile(io.BytesIO(candidate), "r") as archive:
        entries = [entry for entry in archive.list() if not entry.is_directory]
        if len(entries) != 1 or entries[0].uncompressed > 64 * 1024 * 1024:
            raise ValueError("Expected a single resource smaller than 64 MiB")
        factory = BytesIOFactory(limit=64 * 1024 * 1024)
        archive.extractall(factory=factory)
        stream = factory.get(entries[0].filename)
        stream.seek(0)
        return stream.read(), "AES256-CBC/PKCS7/7z"


def main():
    OUTPUT.mkdir(exist_ok=True)
    records = []
    errors = []
    with zipfile.ZipFile(APK) as archive:
        for entry in archive.infolist():
            if not entry.filename.startswith("assets/") or entry.is_dir():
                continue
            relative = PurePosixPath(entry.filename).relative_to("assets")
            if relative.is_absolute() or ".." in relative.parts:
                raise ValueError("Unexpected resource path")
            original = archive.read(entry)
            try:
                recovered, encoding = decode(original)
            except Exception as exc:
                errors.append({"file": str(relative), "error": str(exc)})
                continue
            target = OUTPUT.joinpath(*relative.parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(recovered)
            records.append({
                "file": str(relative), "encoding": encoding,
                "input_bytes": len(original), "output_bytes": len(recovered),
                "input_sha256": hashlib.sha256(original).hexdigest(),
                "output_sha256": hashlib.sha256(recovered).hexdigest(),
                "lua_header": recovered[:12].hex() if recovered.startswith(b"\x1bLua") else None,
            })
    lua = [r for r in records if r["file"].endswith(".lua")]
    summary = {
        "apk_sha256": hashlib.file_digest(APK.open("rb"), "sha256").hexdigest(),
        "resources_recovered": len(records), "errors": errors,
        "container_counts": dict(Counter(r["encoding"] for r in records)),
        "lua_files": len(lua), "lua_bytecode_files": sum(bool(r["lua_header"]) for r in lua),
        "lua_headers": dict(Counter(r["lua_header"] for r in lua)),
        "output_bytes": sum(r["output_bytes"] for r in records),
    }
    (ROOT / "resource-recovery.json").write_text(json.dumps({"summary": summary, "files": records}, indent=2))
    print(json.dumps(summary, indent=2), flush=True)
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

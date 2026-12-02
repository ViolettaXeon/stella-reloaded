"""Build the native asset pack directly from the recovered original APK data."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parent
destination = ROOT / "native-android/assets/runtime"
destination.mkdir(parents=True, exist_ok=True)
sources = {}
for source in (ROOT / "recovered/data").rglob("*"):
    if source.is_file():
        relative = source.relative_to(ROOT / "recovered/data")
        name = "data/" + relative.as_posix()
        if source.name.endswith(".pvr.zip"):
            name = name.removesuffix(".zip")
        sources[name] = source
for source in (ROOT / "recovered/skynestdata").rglob("*"):
    if source.is_file():
        sources["data/skynestdata/" + source.relative_to(ROOT / "recovered/skynestdata").as_posix()] = source
for name in ("OpenSans-Regular.ttf", "OpenSans-CondBold.ttf"):
    sources["data/skynestdata/fonts/" + name] = ROOT / "recovered" / name
for source in (ROOT / "rehost/web/fonts").iterdir():
    if source.is_file():
        sources["host-fonts/" + source.name] = source

# Presentation-only replacements are layered over the recovered APK resources.
# The original extraction remains intact for provenance and reproducibility.
for version in ("0.3", "0.4", "0.5", "0.6"):
    overrides = ROOT / "mods" / version / "data"
    if overrides.is_dir():
        for source in overrides.rglob("*"):
            if source.is_file():
                sources["data/" + source.relative_to(overrides).as_posix()] = source

files = []
digest = hashlib.sha256()
with (destination / "data.pack").open("wb") as output:
    for name, source in sorted(sources.items()):
        if ".." in Path(name).parts or Path(name).is_absolute():
            raise ValueError("Unexpected resource path")
        start = output.tell()
        if source.name.endswith(".pvr.zip"):
            with zipfile.ZipFile(source) as archive:
                entries = [entry for entry in archive.infolist() if not entry.is_dir()]
                if len(entries) != 1 or entries[0].file_size > 64 * 1024 * 1024:
                    raise ValueError("Expected a single bounded PVR texture")
                data = archive.read(entries[0])
        else:
            data = source.read_bytes()
        output.write(data)
        digest.update(data)
        files.append({"path": name, "start": start, "end": output.tell()})
    size = output.tell()
(destination / "files.json").write_text(json.dumps({
    "version": "stella-android-1152", "fingerprint": digest.hexdigest(),
    "size": size, "files": files,
}, separators=(",", ":")))
print("Staged", len(files), "native resources;", size, "bytes; SHA-256", digest.hexdigest())

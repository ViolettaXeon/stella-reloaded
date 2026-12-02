"""Namespace and reuse the APK's exact pig sprite geometry and animation data.

No frames are recreated from GIF references. Only resource identifiers change.
The original startup bytecode is retained losslessly before the presentation patch.
"""
from pathlib import Path
from collections import defaultdict
from PIL import Image
import hashlib
import json
import shutil
import struct
import subprocess

ROOT = Path(__file__).resolve().parent
ORIGINAL = ROOT / "recovered/data"
OUTPUT = ROOT / "mods/0.3/data"
IMAGES = OUTPUT / "images/1024x768"
ANIMATIONS = OUTPUT / "animations"
IMAGES.mkdir(parents=True, exist_ok=True)
ANIMATIONS.mkdir(parents=True, exist_ok=True)


def parse_sheet(path):
    data = path.read_bytes()
    if data[:4] != b"KA3D":
        raise ValueError("Expected original KA3D sprite metadata")
    offset, sprites = 8, {}

    def u16():
        nonlocal offset
        value, = struct.unpack_from(">H", data, offset)
        offset += 2
        return value

    def string():
        nonlocal offset
        size = u16()
        result = data[offset:offset + size].decode()
        offset += size
        return result

    while offset < len(data):
        tag, length = struct.unpack_from(">4sI", data, offset)
        offset += 8
        if tag != b"SPRT":
            offset += length
            continue
        if u16() != 1:
            raise ValueError("Unknown original sprite format")
        texture = string()
        for _ in range(u16()):
            name = string()
            geometry = struct.unpack_from(">6h", data, offset)
            offset += 12
            sprites[name] = (texture, geometry)
    return sprites


def text(value):
    encoded = value.encode()
    return struct.pack(">H", len(encoded)) + encoded


sprites = {}
for name in ("INGAME_BLOCKS_BASIC_1.dat", "INGAME_BLOCKS_MISC_2.dat"):
    sprites.update(parse_sheet(ORIGINAL / "images/1024x768" / name))
documents = {}
requested = set()
for kind, base in (("helipig", "PIGGYPEDIA_HELIPIG"), ("spacepig", "PIGGYPEDIA_SPACE_PIG")):
    for extension in ("anim.json", "skins.json"):
        document = json.loads((ORIGINAL / "animations" / f"{base}.{extension}").read_text())
        documents[(kind, extension)] = document

        def collect(value):
            if isinstance(value, dict):
                for key, child in value.items():
                    if key in sprites:
                        requested.add(key)
                    collect(child)
            elif isinstance(value, list):
                for child in value:
                    collect(child)
            elif isinstance(value, str) and value in sprites:
                requested.add(value)
        collect(document)

aliases = {name: "REVAMPED_LOAD_" + name for name in requested}
names = dict(aliases)
names.update({"SLOT_" + original: "SLOT_" + renamed for original, renamed in aliases.items()})


def rename(value, mapping):
    if isinstance(value, dict):
        return {mapping.get(key, key): rename(child, mapping) for key, child in value.items()}
    if isinstance(value, list):
        return [rename(child, mapping) for child in value]
    return mapping.get(value, value) if isinstance(value, str) else value


slots = {}
for kind, stem in (("helipig", "HELIPIG"), ("spacepig", "SPACE_PIG")):
    for extension in ("anim.json", "skins.json"):
        original = documents[(kind, extension)]
        modified = rename(original, names)
        assert rename(modified, {v: k for k, v in names.items()}) == original
        (ANIMATIONS / f"REVAMPED_LOADING_{stem}.{extension}").write_text(json.dumps(modified, separators=(",", ":")))
        if extension == "anim.json":
            found = set()

            def find_slots(value):
                if isinstance(value, dict):
                    name = value.get("name")
                    if isinstance(name, str) and name.startswith("SLOT_"):
                        found.add(name)
                    for child in value.values():
                        find_slots(child)
                elif isinstance(value, list):
                    for child in value:
                        find_slots(child)
            find_slots(modified)
            slots[kind] = sorted(found)

background = ROOT / "loading-background-user-0.3.png"
if not background.exists():
    raise SystemExit("The supplied panoramic background must be prepared first")
with Image.open(background) as image:
    width, height = image.size
shutil.copyfile(background, IMAGES / "REVAMPED_LOADING_BACKGROUND.png")
groups = defaultdict(list)
for original, renamed in sorted(aliases.items()):
    texture, geometry = sprites[original]
    groups[texture].append((renamed, geometry))
groups["REVAMPED_LOADING_BACKGROUND.png"].append((
    "REVAMPED_LOADING_BACKGROUND", (0, 0, width, height, width // 2, height // 2)
))
sheets = []
for index, (texture, entries) in enumerate(sorted(groups.items())):
    body = struct.pack(">H", 1) + text(texture) + struct.pack(">H", len(entries))
    for name, geometry in entries:
        body += text(name) + struct.pack(">6h", *geometry)
    # A native Purple sheet has one current texture; a later SPRT replaces it.
    # Separate descriptors retain the original atlas texture for every part.
    chunk = b"SPRT" + struct.pack(">I", len(body)) + body
    filename = f"REVAMPED_LOADING_SHEET_{index}.dat"
    (IMAGES / filename).write_bytes(b"KA3D" + struct.pack(">I", len(chunk)) + chunk)
    sheets.append("images/1024x768/" + filename)
old_combined = IMAGES / "REVAMPED_LOADING_SHEET.dat"
old_combined.unlink(missing_ok=True)

wrapper = ROOT / "startup-original-native64.lua"
transcoded = ROOT / "startup-original-native64.luac"
subprocess.run([
    str(ROOT / "rehost/target/android/stella-tool"), "transcode-lua",
    str(ORIGINAL / "scripts/menus/StartSequencePage.lua"), str(transcoded),
], check=True)
subprocess.run([
    str(ROOT / "rehost/target/android/stella-tool"), "wrap-lua-text",
    str(transcoded), str(wrapper),
    "--chunk-name", "@original/StartSequencePage.lua",
], check=True)
source = wrapper.read_text()
# The engine's standard wrapper marker intentionally unwraps to bytecode.
# Use an ordinary Lua loader so the appended presentation changes execute too.
source = "-- Stella Revamped: lossless original startup and presentation extension\n" + source.split("\n", 1)[1]
source = source.replace("return __stella_chunk(...)", "__stella_chunk(...)")
overlay = (ROOT / "revamped-loading-overlay.lua").read_text()
overlay = overlay.replace("__REVAMPED_BACKGROUND_WIDTH__", str(width)).replace("__REVAMPED_BACKGROUND_HEIGHT__", str(height))

def lua_array(values):
    return "{" + ",".join(json.dumps(value) for value in values) + "}"
overlay = overlay.replace("__REVAMPED_LOADING_SLOTS__", "{helipig=" + lua_array(slots["helipig"]) + ",spacepig=" + lua_array(slots["spacepig"]) + "}")
overlay = overlay.replace("__REVAMPED_LOADING_SHEETS__", lua_array(sheets))
(OUTPUT / "scripts/menus").mkdir(parents=True, exist_ok=True)
(OUTPUT / "scripts/menus/StartSequencePage.lua").write_text(source + "\n" + overlay)
report = {
    "background_size": [width, height], "original_sprite_parts": len(aliases),
    "namespaced_sprites": aliases, "original_timelines_and_skins_preserved": True,
    "source_animation_sha256": {str(path.relative_to(ORIGINAL)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (ORIGINAL / "animations").glob("PIGGYPEDIA_*.json")
        if path.name.startswith(("PIGGYPEDIA_HELIPIG.", "PIGGYPEDIA_SPACE_PIG."))},
}
(ROOT / "loading-original-assets-0.3.json").write_text(json.dumps(report, indent=2))
print(json.dumps({key: value for key, value in report.items() if key != "namespaced_sprites"}, indent=2))

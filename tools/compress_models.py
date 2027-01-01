"""Recompress embedded GLB textures so the published folder stays small."""
import io
import json
import os
import struct
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_DIR = os.path.join(ROOT, "assets", "models")
JPEG_QUALITY = 88


def _pad4(n):
    return (n + 3) & ~3


def _read_glb(path):
    data = open(path, "rb").read()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError("not a glTF 2 GLB: " + path)
    offset = 12
    js = None
    blob = b""
    while offset < length:
        clen, ctype = struct.unpack_from("<I4s", data, offset)
        offset += 8
        chunk = data[offset:offset + clen]
        offset += clen
        if ctype == b"JSON":
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == b"BIN\x00":
            blob = chunk
    if js is None:
        raise ValueError("missing JSON chunk: " + path)
    return js, blob


def _write_glb(path, js, blob):
    json_bytes = json.dumps(js, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    json_bytes += b" " * (_pad4(len(json_bytes)) - len(json_bytes))
    blob += b"\x00" * (_pad4(len(blob)) - len(blob))
    length = 12 + 8 + len(json_bytes) + 8 + len(blob)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, length))
        fh.write(struct.pack("<I4s", len(json_bytes), b"JSON"))
        fh.write(json_bytes)
        fh.write(struct.pack("<I4s", len(blob), b"BIN\x00"))
        fh.write(blob)


def _jpeg_bytes(raw):
    image = Image.open(io.BytesIO(raw)).convert("RGB")
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=JPEG_QUALITY, optimize=True, progressive=False)
    return out.getvalue()


def compress_glb(path):
    js, blob = _read_glb(path)
    views = js.get("bufferViews", [])
    image_views = {}
    for image in js.get("images", []):
        if "bufferView" not in image:
            continue
        image_views[image["bufferView"]] = image

    new_blob = bytearray()
    for index, view in enumerate(views):
        start = view.get("byteOffset", 0)
        raw = blob[start:start + view["byteLength"]]
        if index in image_views:
            raw = _jpeg_bytes(raw)
            image_views[index]["mimeType"] = "image/jpeg"
        while len(new_blob) % 4:
            new_blob.append(0)
        view["byteOffset"] = len(new_blob)
        view["byteLength"] = len(raw)
        new_blob.extend(raw)

    js["buffers"][0]["byteLength"] = len(new_blob)
    before = os.path.getsize(path)
    _write_glb(path, js, bytes(new_blob))
    after = os.path.getsize(path)
    return before, after


def compress_dir(directory=MODEL_DIR):
    total_before = 0
    total_after = 0
    names = sorted(name for name in os.listdir(directory) if name.endswith(".glb"))
    for name in names:
        before, after = compress_glb(os.path.join(directory, name))
        total_before += before
        total_after += after
        print("%s  %.2f -> %.2f MB" % (name, before / 1024 / 1024, after / 1024 / 1024))
    print("models %.2f -> %.2f MB" % (total_before / 1024 / 1024, total_after / 1024 / 1024))
    return total_before, total_after


if __name__ == "__main__":
    target = sys.argv[1] if len(sys.argv) > 1 else MODEL_DIR
    if os.path.isdir(target):
        compress_dir(target)
    else:
        before, after = compress_glb(target)
        print("%s  %.2f -> %.2f MB" % (target, before / 1024 / 1024, after / 1024 / 1024))

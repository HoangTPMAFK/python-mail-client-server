from __future__ import annotations
import json

def pack(obj: dict) -> bytes:
    return (json.dumps(obj, separators=(",", ":")) + "\n").encode()

def unpack_lines(buffer: bytearray):
    while True:
        nl = buffer.find(b"\n")
        if nl == -1:
            break
        line = buffer[:nl]
        del buffer[:nl+1]
        if not line.strip():
            continue
        yield json.loads(line.decode())

#!/usr/bin/env python3
from __future__ import annotations
import socket
import eel
import pathlib
from common import pack, unpack_lines

SERVER_HOST = "127.0.0.1"
SERVER_PORT = 50555

class MailClient:
    def __init__(self):
        self.sock: socket.socket | None = None
        self.buf = bytearray()
        self.logged_in_user: str | None = None

    def _ensure(self):
        if self.sock is None:
            self.sock = socket.create_connection((SERVER_HOST, SERVER_PORT))

    def _rpc(self, obj: dict) -> dict:
        self._ensure()
        self.sock.sendall(pack(obj))
        while True:
            data = self.sock.recv(4096)
            if not data:
                raise RuntimeError("Server disconnected")
            self.buf.extend(data)
            for msg in unpack_lines(self.buf):
                return msg

    def login(self, username: str, password: str) -> dict:
        res = self._rpc({"action": "login", "username": username, "password": password})
        if res.get("ok"):
            self.logged_in_user = res.get("user")
        return res

    def send(self, to: str, title: str, content: str) -> dict:
        return self._rpc({"action": "send", "to": to, "title": title, "content": content})

    def list(self) -> dict:
        return self._rpc({"action": "list"})

    def get(self, mid: int) -> dict:
        return self._rpc({"action": "get", "id": mid})

mc = MailClient()

@eel.expose
def py_login(username: str, password: str):
    return mc.login(username, password)

@eel.expose
def py_send(to: str, title: str, content: str):
    return mc.send(to, title, content)

@eel.expose
def py_list():
    return mc.list()

@eel.expose
def py_get(mid):
    return mc.get(mid)

@eel.expose
def py_signup(username: str, password: str):
    return mc._rpc({"action": "signup", "username": username, "password": password})

def main():
    import socket

    web_dir = pathlib.Path(__file__).parent / "web"
    eel.init(str(web_dir))

    # Tự động tìm cổng trống bắt đầu từ 8000
    port = 8000
    while True:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("localhost", port))
                s.close()
                break  # tìm thấy cổng trống
            except OSError:
                port += 1

    print(f"[INFO] Starting Eel on port {port}")
    eel.start("index.html", size=(1000, 700), port=port)

if __name__ == "__main__":
    main()

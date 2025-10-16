#!/usr/bin/env python3
from __future__ import annotations
import socket
import threading
import datetime as dt
import os
from common import pack, unpack_lines

HOST = "0.0.0.0"
PORT = 50555

BASE_DIR = "users"
os.makedirs(BASE_DIR, exist_ok=True)
LOCK = threading.Lock()

def user_dir(username: str) -> str:
    return os.path.join(BASE_DIR, username)

def register_file(username: str) -> str:
    return os.path.join(user_dir(username), "register.txt")

def sent_dir(username: str) -> str:
    return os.path.join(user_dir(username), "sent")

# ===== Load existing users =====
def load_users() -> dict[str, str]:
    users = {}
    if not os.path.exists(BASE_DIR):
        return users
    for name in os.listdir(BASE_DIR):
        path = register_file(name)
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                lines = f.read().splitlines()
                if len(lines) >= 3:
                    users[lines[1].split(": ", 1)[1]] = lines[2].split(": ", 1)[1]
    return users

USERS = load_users()

def save_register(username: str, password: str):
    os.makedirs(sent_dir(username), exist_ok=True)
    with open(register_file(username), "w", encoding="utf-8") as f:
        f.write(f"Registered at: {dt.datetime.now().isoformat(timespec='seconds')}\n")
        f.write(f"Username: {username}\n")
        f.write(f"Password: {password}\n")

def write_mail_file(path: str, mail: dict):
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"From: {mail['from_user']} ({mail['from_ip']})\n")
        f.write(f"To: {mail['to']}\n")
        f.write(f"Time: {mail['time']}\n")
        f.write(f"Title: {mail['title']}\n")
        f.write(f"Content:\n{mail['content']}\n")

def list_mail_files(username: str) -> list[dict]:
    """Danh sách mail mà user nhận được (từ thư mục sent của người khác có to=username)."""
    mails = []
    for sender in os.listdir(BASE_DIR):
        sdir = sent_dir(sender)
        if not os.path.exists(sdir):
            continue
        for fname in os.listdir(sdir):
            fpath = os.path.join(sdir, fname)
            try:
                with open(fpath, "r", encoding="utf-8") as f:
                    lines = f.read().splitlines()
                if any(l.strip() == f"To: {username}" for l in lines):
                    from_user = sender
                    title_line = next((l for l in lines if l.startswith("Title:")), "")
                    title = title_line.split(":", 1)[1].strip() if ":" in title_line else "(No title)"
                    mails.append({
                        "id": f"{sender}/{fname}",
                        "from_user": from_user,
                        "title": title
                    })
            except Exception:
                continue
    return mails

def read_mail_file(sender: str, fname: str) -> dict:
    path = os.path.join(sent_dir(sender), fname)
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    info = {"content": ""}
    for i, line in enumerate(lines):
        if line.startswith("From:"):
            info["from_user"] = line.split(":", 1)[1].strip()
        elif line.startswith("To:"):
            info["to"] = line.split(":", 1)[1].strip()
        elif line.startswith("Time:"):
            info["time"] = line.split(":", 1)[1].strip()
        elif line.startswith("Title:"):
            info["title"] = line.split(":", 1)[1].strip()
            info["content"] = "\n".join(lines[i+1:])
            break
    return info

def next_mail_filename(dir_path: str) -> str:
    existing = [int(f.split("_")[1].split(".")[0]) for f in os.listdir(dir_path) if f.startswith("mail_") and f.endswith(".txt")]
    next_id = max(existing, default=0) + 1
    return os.path.join(dir_path, f"mail_{next_id}.txt")

class ClientState:
    def __init__(self, sock: socket.socket, addr):
        self.sock = sock
        self.addr = addr
        self.username: str | None = None
        self.buf = bytearray()
    def send(self, obj: dict):
        self.sock.sendall(pack(obj))

def handle_client(sock: socket.socket, addr):
    cs = ClientState(sock, addr)
    peer_ip = addr[0]
    try:
        while True:
            data = sock.recv(4096)
            if not data:
                break
            cs.buf.extend(data)
            for msg in unpack_lines(cs.buf):
                action = msg.get("action")

                # ==== SIGNUP ====
                if action == "signup":
                    user = msg.get("username", "").strip()
                    pw = msg.get("password", "")
                    if not user or not pw:
                        cs.send({"ok": False, "error": "Missing username or password"})
                        continue
                    if user in USERS:
                        cs.send({"ok": False, "error": "Username already exists"})
                        continue
                    USERS[user] = pw
                    save_register(user, pw)
                    cs.send({"ok": True, "msg": f"Account '{user}' created successfully"})

                # ==== LOGIN ====
                elif action == "login":
                    user = msg.get("username", "")
                    pw = msg.get("password", "")
                    if USERS.get(user) == pw:
                        cs.username = user
                        cs.send({"ok": True, "user": user})
                    else:
                        cs.send({"ok": False, "error": "Invalid credentials"})

                else:
                    if not cs.username:
                        cs.send({"ok": False, "error": "Not authenticated"})
                        continue

                    # ==== SEND MAIL ====
                    if action == "send":
                        to = msg.get("to", "")
                        title = msg.get("title", "")
                        content = msg.get("content", "")
                        if to not in USERS:
                            cs.send({"ok": False, "error": "Recipient not found"})
                            continue
                        mail = {
                            "from_user": cs.username,
                            "from_ip": peer_ip,
                            "to": to,
                            "title": title,
                            "content": content,
                            "time": dt.datetime.now().isoformat(timespec="seconds"),
                        }
                        os.makedirs(sent_dir(cs.username), exist_ok=True)
                        path = next_mail_filename(sent_dir(cs.username))
                        write_mail_file(path, mail)
                        print(f"\n[MAIL] {cs.username} → {to} ({title})\n")
                        cs.send({"ok": True, "msg": "Mail sent"})

                    # ==== LIST MAIL ====
                    elif action == "list":
                        mails = list_mail_files(cs.username)
                        cs.send({"ok": True, "items": mails})

                    # ==== GET MAIL ====
                    elif action == "get":
                        mid = msg.get("id", "")
                        # mid có dạng "sender/mail_1.txt"
                        if "/" not in mid:
                            cs.send({"ok": False, "error": "Invalid mail ID"})
                            continue
                        sender, fname = mid.split("/", 1)
                        fpath = os.path.join(sent_dir(sender), fname)
                        if not os.path.exists(fpath):
                            cs.send({"ok": False, "error": "Message not found"})
                        else:
                            info = read_mail_file(sender, fname)
                            cs.send({"ok": True, "message": info})

                    else:
                        cs.send({"ok": False, "error": f"Unknown action: {action}"})
    except ConnectionResetError:
        pass
    finally:
        sock.close()

def main():
    print(f"Server listening on {HOST}:{PORT}")
    with socket.create_server((HOST, PORT), reuse_port=True) as s:
        s.listen()
        while True:
            client_sock, addr = s.accept()
            t = threading.Thread(target=handle_client, args=(client_sock, addr), daemon=True)
            t.start()

if __name__ == "__main__":
    main()

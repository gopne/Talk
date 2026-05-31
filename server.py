import socket
import threading
import json
from datetime import datetime

HOST = "127.0.0.1"
PORT = 65432

clients = {}
lock = threading.Lock()


def now():
    return datetime.now().strftime("%H:%M")


def clean_name(name):
    name = str(name).strip()
    name = name.replace("@", "").replace("\n", "")
    return name if name else "ANONIM"


def recv_exact(sock, size):
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            return None
        data += chunk
    return data


def receive_json(sock):
    raw_len = recv_exact(sock, 4)
    if not raw_len:
        return None
    msg_len = int.from_bytes(raw_len, "big")
    raw_data = recv_exact(sock, msg_len)
    if not raw_data:
        return None
    return json.loads(raw_data.decode("utf-8"))


def send_json(sock, data):
    raw = json.dumps(data, ensure_ascii=False).encode("utf-8")
    header = len(raw).to_bytes(4, "big")
    sock.sendall(header + raw)


def broadcast(data):
    broken = []
    with lock:
        sockets = list(clients.keys())
    for sock in sockets:
        try:
            send_json(sock, data)
        except Exception:
            broken.append(sock)
    for sock in broken:
        remove_client(sock)


def remove_client(sock):
    with lock:
        username = clients.pop(sock, None)
    try:
        sock.close()
    except Exception:
        pass
    if username:
        print(f"[-] {username} відключився")
        broadcast({"type": "system", "text": f"{username} вийшов(ла) з чату", "time": now() })


def handle_client(sock, addr):
    print(f"[+] Підключення: {addr}")
    with lock:
        clients[sock] = "ANONIM"
    try:
        while True:
            msg = receive_json(sock)
            if msg is None:
                break
            msg_type = msg.get("type")
            if msg_type == "register":
                username = clean_name(msg.get("username", "ANONIM"))
                with lock:
                    clients[sock] = username
                print(f"[REGISTER] {username}")
                broadcast({"type": "system", "text": f"{username} приєднався(лась) до чату", "time": now()})
            elif msg_type == "text":
                text = str(msg.get("text", "")).strip()
                if not text:
                    continue
                with lock:
                    username = clients.get(sock, "ANONIM")
                print(f"[TEXT] {username}: {text}")
                broadcast({"type": "text", "username": username, "text": text, "time": now()})
            elif msg_type == "image":
                with lock:
                    username = clients.get(sock, "ANONIM")
                broadcast({"type": "image", "username": username, "data": msg.get("data", ""), "ext": msg.get("ext", ""), "time": now()})
            elif msg_type == "rename":
                new_name = clean_name(msg.get("new_name", "ANONIM"))
                with lock:
                    old_name = clients.get(sock, "ANONIM")
                    clients[sock] = new_name
                print(f"[RENAME] {old_name} -> {new_name}")
                broadcast({"type": "system", "text": f"{old_name} змінив(ла) ім'я на {new_name}", "time": now()})
    except Exception as e:
        print(f"[!] Помилка клієнта {addr}: {e}")
    finally:
        remove_client(sock)


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen()
    print(f"LogiTalk сервер запущено на {HOST}:{PORT}")
    try:
        while True:
            sock, addr = server.accept()
            threading.Thread(target=handle_client,args=(sock, addr),daemon=True).start()
    except KeyboardInterrupt:
        print("\nСервер зупинено.")
    finally:
        server.close()

if __name__ == "__main__":
    main()
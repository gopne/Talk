"""
LogiTalk — клієнт чату
Спочатку запусти server.py, потім цей файл.
"""

from customtkinter import *
from PIL import Image, ImageTk
import socket
import threading
import json
import base64
import os
import tkinter as tk
from tkinter import filedialog
from datetime import datetime

HOST = "127.0.0.1"
PORT = 65432
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


# ──────────────────────  Мережева обгортка  ──────────────────────
class Network:
    def __init__(self):
        self.sock = None
        self.connected = False

    def connect(self, username):
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((HOST, PORT))
            self.connected = True
            self._send({"type": "register", "username": username})
            return True
        except Exception as e:
            print(f"Помилка підключення: {e}")
            return False

    def _send(self, data_dict):
        if not self.connected:
            return
        raw = json.dumps(data_dict, ensure_ascii=False).encode("utf-8")
        header = len(raw).to_bytes(4, "big")
        self.sock.sendall(header + raw)

    def send_text(self, text):
        self._send({"type": "text", "text": text})

    def send_image(self, path):
        with open(path, "rb") as f:
            b64 = base64.b64encode(f.read()).decode("ascii")

        ext = os.path.splitext(path)[1].lower()

        self._send({
            "type": "image",
            "data": b64,
            "ext": ext
        })

    def send_rename(self, new_name):
        self._send({"type": "rename", "new_name": new_name})

    def receive(self):
        """Блокуючий виклик — повертає dict або None."""
        try:
            raw_len = self.sock.recv(4)
            if not raw_len:
                return None
            msg_len = int.from_bytes(raw_len, "big")
            data = b""
            while len(data) < msg_len:
                chunk = self.sock.recv(min(4096, msg_len - len(data)))
                if not chunk:
                    return None
                data += chunk
            return json.loads(data.decode("utf-8"))
        except Exception:
            return None

    def close(self):
        self.connected = False
        try:
            self.sock.close()
        except Exception:
            pass


# ──────────────────────  Головне вікно  ──────────────────────
class App(CTk):
    def __init__(self):
        super().__init__()
        self.title("LogiTalk")
        self.geometry("800x520")
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.net = Network()
        self.username = ""
        self.settings_open = False

        self._build_login()
    
    def send_image(self):
        path = filedialog.askopenfilename(
            filetypes=[("Зображення", "*.png *.jpg *.jpeg *.gif *.bmp *.webp")]
        )

        if path:
            self.net.send_image(path)

    # ═══════════════════  ЕКРАН ВХОДУ  ═══════════════════
    def _build_login(self):
        self.login_frame = CTkFrame(self, width=800, height=520, fg_color="#f0f0f0", corner_radius=0)
        self.login_frame.place(x=0, y=0)
        try:
            self.bg_img = CTkImage(
                light_image=Image.open(os.path.join(BASE_DIR, "bg.png")),
                size=(400, 520),
            )
            CTkLabel(self.login_frame, image=self.bg_img, text="").place(x=0, y=0)
        except Exception:
            filler = CTkFrame(self.login_frame, width=400, height=520, fg_color="#7B2D8E")
            filler.place(x=0, y=0)
        CTkLabel(self.login_frame, text="Welcome", font=("Arial", 40, "bold"),text_color="white", bg_color="transparent",).place(x=100, y=400)
        right = CTkFrame(self.login_frame, width=400, height=520, fg_color="white", corner_radius=0)
        right.place(x=400, y=0)
        CTkLabel(right, text="LogiTalk", font=("Arial", 32, "bold"), text_color="#7B2D8E").place(relx=0.5, y=80, anchor="center")
        self.name_entry = CTkEntry(right, width=260, height=44, placeholder_text="\U0001F60A  Введіть ім'я",corner_radius=22, fg_color="#E8D5F5", border_width=0, font=("Arial", 14),)
        self.name_entry.place(relx=0.5, y=200, anchor="center")
        self.name_entry.bind("<Return>", lambda e: self.do_login())
        self.error_label = CTkLabel(right, text="", text_color="red", font=("Arial", 12))
        self.error_label.place(relx=0.5, y=235, anchor="center")
        CTkButton(right, text="УВІЙТИ", width=220, height=46, corner_radius=23,fg_color="#D45FA0", hover_color="#C04E8E", text_color="white",font=("Arial", 16, "bold"), command=self.do_login,).place(relx=0.5, y=300, anchor="center")

    def do_login(self):
        name = self.name_entry.get().strip()
        if not name:
            self.error_label.configure(text="Введіть ім'я!")
            return
        if not self.net.connect(name):
            self.error_label.configure(text="Сервер недоступний!")
            return
        self.username = name
        self.login_frame.destroy()
        self._build_chat()
        threading.Thread(target=self._listen, daemon=True).start()

    # ═══════════════════  ЕКРАН ЧАТУ  ═══════════════════
    def _build_chat(self):
        topbar = CTkFrame(self, height=50, fg_color="#7B2D8E", corner_radius=0)
        topbar.pack(fill="x")
        CTkLabel(topbar, text="LogiTalk", font=("Arial", 18, "bold"), text_color="white").pack(side="left", padx=16)
        CTkLabel(topbar, text=f"👤 {self.username}", font=("Arial", 13), text_color="#E0C8F0").pack(side="left", padx=8)
        try:
            self.gear_img = CTkImage(light_image=Image.open(os.path.join(BASE_DIR, "setting.png")), size=(22, 22))
            CTkButton(topbar, image=self.gear_img, text="", width=36, height=36,fg_color="transparent", hover_color="#9B4DB8", command=self.toggle_settings,).pack(side="right", padx=12)
        except Exception:
            CTkButton(topbar, text="⚙", width=36, height=36, font=("Arial", 18),fg_color="transparent", hover_color="#9B4DB8", command=self.toggle_settings,).pack(side="right", padx=12)
        body = CTkFrame(self, fg_color="#F5F0FA", corner_radius=0)
        body.pack(fill="both", expand=True)
        self.sidebar = CTkFrame(body, width=220, fg_color="#2E1A47", corner_radius=0)
        self._build_sidebar()
        self.chat_area = CTkFrame(body, fg_color="#F5F0FA", corner_radius=0)
        self.chat_area.pack(side="left", fill="both", expand=True)
        self.messages_box = CTkTextbox(self.chat_area, font=("Arial", 13), fg_color="white",corner_radius=12, border_width=1, border_color="#D5C8E8",state="disabled", wrap="word",)
        self.messages_box.pack(padx=12, pady=(12, 6), fill="both", expand=True)
        bottom = CTkFrame(self.chat_area, fg_color="#F5F0FA", height=56, corner_radius=0)
        bottom.pack(fill="x", padx=12, pady=(0, 12))
        CTkButton(bottom, text="📎", width=40, height=40, corner_radius=20,fg_color="#E8D5F5", hover_color="#D4BFE8", text_color="#7B2D8E",font=("Arial", 18), command=self.send_image,).pack(side="left", padx=(0, 6))
        self.msg_entry = CTkEntry(bottom, height=40, placeholder_text="Написати повідомлення...",corner_radius=20, fg_color="white", border_width=1, border_color="#D5C8E8",font=("Arial", 13),)
        self.msg_entry.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.msg_entry.bind("<Return>", lambda e: self.send_text())
        CTkButton(bottom, text="➤", width=60, height=40, corner_radius=20,fg_color="#D45FA0", hover_color="#C04E8E", text_color="white",font=("Arial", 18), command=self.send_text,).pack(side="right")

    # ═══════════════════  БОКОВЕ МЕНЮ  ═══════════════════
    def _build_sidebar(self):
        pad = {"padx": 14, "pady": (16, 0)}
        CTkLabel(self.sidebar, text="⚙  Налаштування", font=("Arial", 16, "bold"), text_color="white").pack(**pad, anchor="w")
        CTkLabel(self.sidebar, text="Змінити ім'я:", font=("Arial", 12), text_color="#C8B0E0").pack(padx=14, pady=(20, 4), anchor="w")
        self.rename_entry = CTkEntry(self.sidebar, width=190, height=34, corner_radius=17,fg_color="#3E2A57", border_width=0, text_color="white",placeholder_text="Нове ім'я", font=("Arial", 12),)
        self.rename_entry.pack(padx=14)
        self.rename_entry.bind("<Return>", lambda e: self.do_rename())
        CTkButton(self.sidebar, text="Зберегти", width=190, height=34, corner_radius=17,fg_color="#D45FA0", hover_color="#C04E8E", font=("Arial", 13),command=self.do_rename,).pack(padx=14, pady=(8, 0))
        CTkLabel(self.sidebar, text="Тема:", font=("Arial", 12), text_color="#C8B0E0").pack(padx=14, pady=(24, 4), anchor="w")
        self.theme_switch = CTkSwitch(self.sidebar, text="Темна тема", font=("Arial", 12),text_color="white", command=self.toggle_theme,progress_color="#D45FA0",)
        self.theme_switch.pack(padx=14, anchor="w")
        self.status_label = CTkLabel(self.sidebar, text="● Підключено", font=("Arial", 11),text_color="#6FCF97",)
        self.status_label.pack(side="bottom", padx=14, pady=16, anchor="w")

    def toggle_settings(self):
        if self.settings_open:
            self.sidebar.pack_forget()
            self.settings_open = False
        else:
            self.sidebar.pack(side="right", fill="y")
            self.settings_open = True

    def toggle_theme(self):
        mode = "dark" if self.theme_switch.get() else "light"
        set_appearance_mode(mode)

    def do_rename(self):
        new = self.rename_entry.get().strip()
        if not new:
            return
        self.net.send_rename(new)
        self.username = new
        self.rename_entry.delete(0, "end")

    # ═══════════════════  НАДСИЛАННЯ  ═══════════════════
    def send_text(self):
        text = self.msg_entry.get().strip()
        if not text:
            return
        self.msg_entry.delete(0, "end")
        self.net.send_text(text)

    def send_image(self):
        path = filedialog.askopenfilename(
            filetypes=[("Зображення", "*.png *.jpg *.jpeg *.gif *.bmp *.webp")],)
        if path:
            self.net.send_image(path)

    # ═══════════════════  ПРИЙОМ ПОВІДОМЛЕНЬ  ═══════════════════
    def _listen(self):
        while self.net.connected:
            msg = self.net.receive()
            if msg is None:
                break
            self.after(0, self._display_message, msg)
        self.after(0, self._on_disconnect)

    def _display_message(self, msg):
        self.messages_box.configure(state="normal")
        mtype = msg.get("type", "text")
        time_str = msg.get("time", datetime.now().strftime("%H:%M"))

        if mtype == "system":
            self.messages_box.insert("end", f"  ── {msg['text']} ──\n", "system")
            self.messages_box.tag_config("system", foreground="#999999", justify="center")

        elif mtype == "text":
            name = msg.get("username", "?")
            text = msg.get("text", "")
            tag = "my" if name == self.username else "other"
            self.messages_box.insert("end", f"[{time_str}] {name}:  {text}\n", tag)
            self.messages_box.tag_config("my", foreground="#7B2D8E")
            self.messages_box.tag_config("other", foreground="#333333")

        elif mtype == "image":
            name = msg.get("username", "?")
            self.messages_box.insert("end", f"[{time_str}] {name}: [картинка]\n")
            try:
                raw = base64.b64decode(msg["data"])
                import io
                pil_img = Image.open(io.BytesIO(raw))
                pil_img.thumbnail((250, 250))
                tk_img = ImageTk.PhotoImage(pil_img)
                self.messages_box.image_create("end", image=tk_img)
                self.messages_box.insert("end", "\n")
                if not hasattr(self, "_img_refs"):
                    self._img_refs = []
                self._img_refs.append(tk_img)
            except Exception:
                pass

        self.messages_box.configure(state="disabled")
        self.messages_box.see("end")

    def _on_disconnect(self):
        self.status_label.configure(text="● Відключено", text_color="#EB5757")

    def on_close(self):
        self.net.close()
        self.destroy()


if __name__ == "__main__":
    App().mainloop()
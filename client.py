from customtkinter import *
import socket
import threading


class Window(CTk):
    def __init__(self, fg_color=None, **kwargs):
        super().__init__(fg_color, **kwargs)
        self.geometry("500x500")
        self.title("LogiTalk")
        self.host = "localhost"
        self.port = 65432
        self.name = "ANONIM"
        self.sock = None
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.show_login_screen()

    def show_login_screen(self):
        self.login_frame = CTkFrame(self)
        self.login_frame.pack(expand=True)
        self.login_title = CTkLabel(self.login_frame,text="LogiTalk",font=("Arial", 28, "bold"))
        self.login_title.pack(pady=20)
        self.name_entry = CTkEntry(self.login_frame,width=300,placeholder_text="Введіть ваше ім'я")
        self.name_entry.pack(pady=10)
        self.login_button = CTkButton(self.login_frame,text="Увійти в чат",command=self.login)
        self.login_button.pack(pady=10)
        self.error_label = CTkLabel(self.login_frame,text="",text_color="red")
        self.error_label.pack(pady=5)
        self.name_entry.bind("<Return>", lambda event: self.login())

    def login(self):
        name = self.name_entry.get().strip()
        if not name:
            name = "ANONIM"
        name = name.replace("@", "")
        name = name.replace("\n", "")
        if not name:
            name = "ANONIM"
        self.name = name
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.host, self.port))
            self.login_frame.destroy()
            self.show_chat_screen()
            self.sock.sendall(
                f"TEXT@{self.name}@{self.name} приєднався до чату\n".encode("utf-8"))
            threading.Thread(target=self.recv_msg, daemon=True).start()

        except Exception as e:
            self.error_label.configure(text="Не вдалося підключитися до сервера")
            print("Connection error:", e)

    def show_chat_screen(self):
        self.text = CTkTextbox(self,width=450,height=300,text_color="red",fg_color="white")
        self.text.configure(state="disabled")
        self.text.pack(pady=5)
        self.sent_text = CTkEntry(self,width=300,placeholder_text="Введіть повідомлення")
        self.sent_text.place(x=20, y=350)
        self.sent = CTkButton(self,text="Відправити",command=self.send_message)
        self.sent.place(x=350, y=350)
        self.sent_text.bind("<Return>", lambda event: self.send_message())

    def recv_msg(self):
        buffer = ""
        while True:
            try:
                chunk = self.sock.recv(4096)
                if not chunk:
                    break
                buffer += chunk.decode("utf-8", errors="ignore")
                while "\n" in buffer:
                    line, buffer = buffer.split("\n", 1)
                    self.handle_line(line.strip())
            except Exception as e:
                print("Server error:", e)
                break
        try:
            self.sock.close()
        except Exception:
            pass

    def handle_line(self, line):
        if not line:
            return
        parts = line.split("@", 2)
        if len(parts) < 3:
            return
        msg_type = parts[0]
        author = parts[1]
        message = parts[2]
        if msg_type == "TEXT":
            self.after(0, self.add_message, f"{author}: {message}")
        elif msg_type == "PIC":
            pass

    def add_message(self, text):
        self.text.configure(state="normal")
        self.text.insert(END, text + "\n")
        self.text.configure(state="disabled")
        self.text.see(END)

    def send_message(self):
        message = self.sent_text.get().strip()
        if message:
            self.add_message(f"{self.name}: {message}")
            data = f"TEXT@{self.name}@{message}\n"
            try:
                self.sock.sendall(data.encode("utf-8"))
            except Exception as e:
                print("Error in sending message:", e)
        self.sent_text.delete(0, END)

    def on_close(self):
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass
        self.destroy()


Window().mainloop()
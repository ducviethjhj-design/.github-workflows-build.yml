"""Giao diện app RoK Bot (Windows). Chạy: python app.py"""
import base64, queue, threading, tkinter as tk
from tkinter import messagebox, ttk

import cv2

import rokbot

RES_LABELS = [("res_farm", "Lương"), ("res_wood", "Gỗ"), ("res_stone", "Đá"), ("res_gold", "Vàng")]


class Cropper(tk.Toplevel):
    """Chụp màn hình giả lập, kéo chuột chọn nút, lưu thành ảnh mẫu."""

    def __init__(self, master, bot):
        super().__init__(master)
        self.title("Cắt ảnh mẫu")
        self.bot = bot
        self.img = None
        self.scale = 1.0
        self.sel = None
        self.rect = None
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=6)
        ttk.Button(top, text="Chụp màn hình", command=self.shot).pack(side="left")
        self.cb = ttk.Combobox(top, state="readonly", width=48)
        self.cb.pack(side="left", padx=8)
        ttk.Button(top, text="Lưu vùng đã chọn", command=self.save).pack(side="left")
        ttk.Label(self, text="Bước: đưa game tới màn hình có nút -> Chụp -> kéo chuột bao sát nút -> chọn tên -> Lưu.").pack(anchor="w", padx=8)
        self.canvas = tk.Canvas(self, cursor="cross", bg="#222", width=640, height=360)
        self.canvas.pack(padx=8, pady=8)
        self.canvas.bind("<ButtonPress-1>", self.press)
        self.canvas.bind("<B1-Motion>", self.drag)
        self.canvas.bind("<ButtonRelease-1>", self.release)
        self.refresh_names()
        self.shot()

    def refresh_names(self):
        vals = []
        for n, d, _ in rokbot.TEMPLATE_INFO:
            ok = (self.bot.templates / f"{n}.png").exists()
            vals.append(f"{'✔' if ok else '✖'} {n} - {d}")
        cur = self.cb.current() if self.cb.get() else 0
        self.cb["values"] = vals
        self.cb.current(max(cur, 0))

    def shot(self):
        try:
            self.img = self.bot.screenshot()
        except Exception as e:
            messagebox.showerror("Lỗi", str(e), parent=self)
            return
        h, w = self.img.shape[:2]
        self.scale = min(1.0, 1100 / w, 640 / h)
        small = cv2.resize(self.img, (int(w * self.scale), int(h * self.scale)))
        ok, buf = cv2.imencode(".png", small)
        self.photo = tk.PhotoImage(data=base64.b64encode(buf.tobytes()))
        self.canvas.config(width=small.shape[1], height=small.shape[0])
        self.canvas.delete("all")
        self.canvas.create_image(0, 0, anchor="nw", image=self.photo)
        self.sel = None

    def press(self, e):
        self.x0, self.y0 = e.x, e.y
        if self.rect:
            self.canvas.delete(self.rect)
        self.rect = self.canvas.create_rectangle(e.x, e.y, e.x, e.y, outline="#00f59b", width=2)

    def drag(self, e):
        self.canvas.coords(self.rect, self.x0, self.y0, e.x, e.y)

    def release(self, e):
        x0, x1 = sorted((self.x0, e.x))
        y0, y1 = sorted((self.y0, e.y))
        self.sel = (x0, y0, x1, y1)

    def save(self):
        if not self.sel or self.img is None:
            messagebox.showwarning("Chưa chọn", "Kéo chuột chọn vùng quanh nút trước.", parent=self)
            return
        x0, y0, x1, y1 = [int(v / self.scale) for v in self.sel]
        if x1 - x0 < 6 or y1 - y0 < 6:
            messagebox.showwarning("Vùng quá nhỏ", "Chọn lại vùng lớn hơn.", parent=self)
            return
        name = self.cb.get().split()[1]
        cv2.imwrite(str(self.bot.templates / f"{name}.png"), self.img[y0:y1, x0:x1])
        self.bot.reload_templates()
        self.refresh_names()
        messagebox.showinfo("Đã lưu", f"Đã lưu {name}.png", parent=self)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("RoK Bot - Auto thu mỏ")
        self.geometry("640x560")
        self.q = queue.Queue()
        self.bot = None
        self.thread = None

        dev = ttk.LabelFrame(self, text="1. Kết nối giả lập")
        dev.pack(fill="x", padx=10, pady=6)
        self.dev_cb = ttk.Combobox(dev, state="readonly", width=24)
        self.dev_cb.grid(row=0, column=0, padx=6, pady=6)
        ttk.Button(dev, text="Làm mới", command=self.refresh_devices).grid(row=0, column=1)
        self.addr = ttk.Entry(dev, width=18)
        self.addr.insert(0, "127.0.0.1:5555")
        self.addr.grid(row=0, column=2, padx=(14, 4))
        ttk.Button(dev, text="Kết nối địa chỉ", command=self.connect_addr).grid(row=0, column=3)

        cfg = ttk.LabelFrame(self, text="2. Cấu hình")
        cfg.pack(fill="x", padx=10, pady=6)
        self.res_vars = {}
        for i, (key, label) in enumerate(RES_LABELS):
            v = tk.BooleanVar(value=True)
            self.res_vars[key] = v
            ttk.Checkbutton(cfg, text=label, variable=v).grid(row=0, column=i, padx=8, pady=4)
        ttk.Label(cfg, text="Độ giống (0.7-0.95):").grid(row=1, column=0, columnspan=2, sticky="e")
        self.thr = ttk.Entry(cfg, width=6)
        self.thr.insert(0, "0.80")
        self.thr.grid(row=1, column=2, sticky="w")
        ttk.Label(cfg, text="Chờ khi hết đội (giây):").grid(row=2, column=0, columnspan=2, sticky="e")
        self.wait = ttk.Entry(cfg, width=6)
        self.wait.insert(0, "300")
        self.wait.grid(row=2, column=2, sticky="w", pady=(0, 6))

        act = ttk.Frame(self)
        act.pack(fill="x", padx=10, pady=6)
        ttk.Button(act, text="Cắt ảnh mẫu", command=self.open_cropper).pack(side="left")
        self.start_btn = ttk.Button(act, text="▶ Bắt đầu", command=self.start)
        self.start_btn.pack(side="right")
        self.stop_btn = ttk.Button(act, text="■ Dừng", command=self.stop, state="disabled")
        self.stop_btn.pack(side="right", padx=6)

        self.logbox = tk.Text(self, height=18, state="disabled", bg="#111", fg="#d1fae5")
        self.logbox.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self.refresh_devices()
        self.after(150, self.poll)

    # ---------- tiện ích ----------
    def log(self, msg):
        self.q.put(msg)

    def poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                self.logbox.config(state="normal")
                self.logbox.insert("end", msg + "\n")
                self.logbox.see("end")
                self.logbox.config(state="disabled")
        except queue.Empty:
            pass
        if self.thread and not self.thread.is_alive():
            self.thread = None
            self.start_btn.config(state="normal")
            self.stop_btn.config(state="disabled")
        self.after(150, self.poll)

    def refresh_devices(self):
        devs = rokbot.list_devices()
        self.dev_cb["values"] = devs
        if devs:
            self.dev_cb.current(0)
        self.log(f"Thiết bị tìm thấy: {', '.join(devs) if devs else 'không có (bật ADB trong giả lập rồi bấm Kết nối địa chỉ)'}")

    def connect_addr(self):
        self.log(rokbot.connect(self.addr.get().strip()))
        self.refresh_devices()

    def make_bot(self):
        dev = self.dev_cb.get() or None
        if not dev:
            messagebox.showwarning("Chưa có giả lập", "Hãy kết nối giả lập trước.")
            return None
        try:
            thr = float(self.thr.get())
            wait = int(self.wait.get())
        except ValueError:
            messagebox.showwarning("Sai số", "Độ giống và thời gian chờ phải là số.")
            return None
        res = [k for k, v in self.res_vars.items() if v.get()]
        if not res:
            messagebox.showwarning("Chưa chọn mỏ", "Chọn ít nhất một loại mỏ.")
            return None
        return rokbot.Bot(dev, res, thr, wait, self.log)

    def open_cropper(self):
        bot = self.make_bot()
        if bot:
            Cropper(self, bot)

    def start(self):
        bot = self.make_bot()
        if not bot:
            return
        self.bot = bot
        self.thread = threading.Thread(target=bot.run, daemon=True)
        self.thread.start()
        self.start_btn.config(state="disabled")
        self.stop_btn.config(state="normal")

    def stop(self):
        if self.bot:
            self.bot.stop_flag.set()
            self.log("Đang dừng...")


if __name__ == "__main__":
    App().mainloop()

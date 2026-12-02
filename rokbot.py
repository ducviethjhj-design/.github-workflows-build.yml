"""Lõi của bot RoK: điều khiển giả lập qua ADB + nhận diện hình ảnh (OpenCV)."""
import os, random, subprocess, sys, threading, time
from pathlib import Path

import cv2
import numpy as np

FLAGS = 0x08000000 if os.name == "nt" else 0  # ẩn cửa sổ cmd khi chạy adb

# (tên file, mô tả hiển thị, bắt buộc?)
TEMPLATE_INFO = [
    ("btn_search", "Nút kính lúp tìm kiếm (ở bản đồ)", True),
    ("res_farm", "Biểu tượng Lương (trong bảng tìm kiếm)", False),
    ("res_wood", "Biểu tượng Gỗ", False),
    ("res_stone", "Biểu tượng Đá", False),
    ("res_gold", "Biểu tượng Vàng", False),
    ("btn_search_go", "Nút Tìm kiếm xác nhận", True),
    ("btn_gather", "Nút Thu thập (khi chọn mỏ)", True),
    ("btn_new_troops", "Nút Quân mới (nếu game có hiện)", False),
    ("btn_march", "Nút Xuất quân", True),
    ("no_march", "Thông báo hết đội (tùy chọn)", False),
]


def base_dir():
    return Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent


def adb_path():
    bundled = Path(getattr(sys, "_MEIPASS", base_dir())) / "adb" / "adb.exe"
    local = base_dir() / "adb" / "adb.exe"
    for p in (local, bundled):
        if p.exists():
            return str(p)
    return "adb"


def run_adb(*args, device=None, binary=False):
    cmd = [adb_path()] + (["-s", device] if device else []) + list(args)
    out = subprocess.run(cmd, capture_output=True, creationflags=FLAGS)
    return out.stdout if binary else out.stdout.decode(errors="ignore")


def list_devices():
    lines = run_adb("devices").splitlines()[1:]
    return [l.split("\t")[0] for l in lines if l.strip().endswith("device")]


def connect(addr):
    return run_adb("connect", addr).strip()


class Bot:
    def __init__(self, device=None, resources=None, threshold=0.80, wait_no_march=300, log=print):
        self.device = device
        self.resources = resources or ["res_farm", "res_wood", "res_stone", "res_gold"]
        self.threshold = threshold
        self.wait_no_march = wait_no_march
        self.log = log
        self.stop_flag = threading.Event()
        self.templates = base_dir() / "templates"
        self.templates.mkdir(exist_ok=True)
        self._cache = {}

    # ---------- cơ bản ----------
    def screenshot(self):
        raw = run_adb("exec-out", "screencap", "-p", device=self.device, binary=True)
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
        if img is None:
            raise RuntimeError("Không chụp được màn hình giả lập. Kiểm tra đã kết nối ADB chưa.")
        return img

    def sleep(self, sec):
        end = time.time() + sec
        while time.time() < end and not self.stop_flag.is_set():
            time.sleep(min(0.2, max(0, end - time.time())))

    def pause(self, a=0.8, b=1.6):
        self.sleep(random.uniform(a, b))

    def load(self, name):
        if name not in self._cache:
            p = self.templates / f"{name}.png"
            self._cache[name] = cv2.imread(str(p), cv2.IMREAD_COLOR) if p.exists() else None
        return self._cache[name]

    def reload_templates(self):
        self._cache.clear()

    def find(self, name, screen=None):
        tpl = self.load(name)
        if tpl is None:
            return None
        screen = screen if screen is not None else self.screenshot()
        if tpl.shape[0] > screen.shape[0] or tpl.shape[1] > screen.shape[1]:
            return None
        res = cv2.matchTemplate(screen, tpl, cv2.TM_CCOEFF_NORMED)
        _, score, _, loc = cv2.minMaxLoc(res)
        if score >= self.threshold:
            h, w = tpl.shape[:2]
            return loc[0] + w // 2, loc[1] + h // 2
        return None

    def tap(self, x, y):
        x += random.randint(-4, 4)
        y += random.randint(-4, 4)
        run_adb("shell", "input", "tap", str(x), str(y), device=self.device)

    def back(self):
        run_adb("shell", "input", "keyevent", "4", device=self.device)

    def wait_and_tap(self, name, timeout=8, required=True):
        end = time.time() + timeout
        while time.time() < end and not self.stop_flag.is_set():
            pos = self.find(name)
            if pos:
                self.tap(*pos)
                self.pause()
                return True
            self.sleep(0.6)
        if required and not self.stop_flag.is_set():
            self.log(f"  ! Không thấy '{name}' sau {timeout}s")
        return False

    # ---------- một vòng thu mỏ ----------
    def one_cycle(self, resource):
        self.log(f"-> Tìm mỏ: {resource}")
        for step, t in (("btn_search", 6), (resource, 6), ("btn_search_go", 6)):
            if not self.wait_and_tap(step, t):
                return "lost"
        self.pause(2, 3)
        if not self.wait_and_tap("btn_gather", 8):
            return "lost"
        self.pause(1, 2)
        if self.find("no_march"):
            return "full"
        self.wait_and_tap("btn_new_troops", 3, required=False)
        if not self.wait_and_tap("btn_march", 6):
            return "full"
        self.log("   Đã gửi đội đi thu.")
        return "ok"

    def missing(self):
        need = {n for n, _, req in TEMPLATE_INFO if req} | set(self.resources)
        return [n for n in need if not (self.templates / f"{n}.png").exists()]

    def run(self, max_cycles=0):
        miss = self.missing()
        if miss:
            self.log("Thiếu ảnh mẫu: " + ", ".join(sorted(miss)))
            return
        self.log("Bắt đầu chạy.")
        done = i = 0
        try:
            while not self.stop_flag.is_set() and (max_cycles == 0 or done < max_cycles):
                result = self.one_cycle(self.resources[i % len(self.resources)])
                if result == "ok":
                    i += 1
                    done += 1
                    self.pause(2, 4)
                elif result == "full":
                    self.log(f"   Hết đội rảnh. Chờ {self.wait_no_march}s...")
                    self.back()
                    self.sleep(self.wait_no_march)
                else:
                    if self.stop_flag.is_set():
                        break
                    self.log("   Bị lạc màn hình, bấm Back và thử lại.")
                    self.back()
                    self.pause(2, 3)
        except Exception as e:  # noqa
            self.log(f"LỖI: {e}")
        self.log("Đã dừng.")

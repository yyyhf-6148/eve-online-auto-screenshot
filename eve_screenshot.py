# -*- coding: utf-8 -*-
"""
EVE Online 客户端定时截图工具

功能：
  1. 自动扫描标题形如 "EVE - 角色名" 且类名为 trinityWindow 的游戏窗口
     （自动排除 EVE-O-Preview 的缩略图窗口）
  2. 勾选需要截图的客户端
  3. 设定间隔秒数，自动循环截图
  4. 按角色名分文件夹保存
  5. 使用 PrintWindow + PW_RENDERFULLCONTENT，窗口在后台/被遮挡时同样可截
  6. 自动清理（二选一）：按保留时长（小时）或每角色文件夹容量上限（GB）删旧图
  7. 全部设置存 %APPDATA%/EVE-Screenshot/config.json，exe 放哪都能读到
  8. 游戏重开后按角色名自动重连新窗口，无需手动刷新列表
"""

import ctypes
import datetime
import json
import os
import queue
import re
import sys
import threading
import time
from ctypes import wintypes

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from PIL import Image, ImageStat

# --------------------------------------------------------------------------
# 界面语言：默认英文，用户选择会写入配置文件
# --------------------------------------------------------------------------
TRANSLATIONS = {
    "en": {
        "app_name": "EVE Auto Screenshot",
        "window_title": "EVE Client Auto Screenshot",
        "background_capture": "Background capture supported",
        "language": "Language",
        "clients": "Clients",
        "clients_count": "Clients: {count}",
        "refresh_list": "Refresh",
        "select_none": "Select none",
        "select_all": "Select all",
        "capture_interval": "Capture interval",
        "seconds": "seconds",
        "save_directory": "Save directory",
        "browse": "Browse",
        "image_format": "Image format",
        "client_only": "Capture game area only (remove title bar)",
        "auto_cleanup": "Auto cleanup",
        "clean_none": "Disabled",
        "clean_hours": "By age (hours)",
        "clean_gb": "By size (GB)",
        "start": "Start auto capture",
        "stop": "Stop",
        "capture_once": "Capture once",
        "ready": "Ready",
        "no_clients": "No EVE client windows found\n(Make sure the game is running, not just the launcher)",
        "minimized": "Minimized",
        "status_running": "Running · {selected} selected · {count} captured · every {interval:g} seconds",
        "status_selected": "{count} client(s) selected",
        "select_save_directory": "Select screenshot save directory",
        "client_not_running": "{name}: client is not running; skipped",
        "stopping": "Stop in progress. Please wait before starting again.",
        "select_one": "Select at least one client.",
        "interval_number": "Enter a numeric capture interval in seconds.",
        "interval_min": "Capture interval must be at least 1 second.",
        "mkdir_failed": "Unable to create save directory:\n{error}",
        "start_log": "Started: {count} client(s), every {interval:g} seconds",
        "saved_to": "Save directory: {path}",
        "keep_recent": "Keep last {hours:g} hours",
        "per_character_limit": "{size:g} GB per character",
        "auto_cleanup_log": "Auto cleanup: {rules}",
        "clean_number": "Auto cleanup value must be numeric.",
        "clean_positive": "Auto cleanup value must be greater than 0.",
        "unit_hours": "hours (older images are deleted automatically)",
        "unit_gb": "GB per character (oldest images are deleted first)",
        "stopped": "Stopped",
        "manual_capture": "Manual capture",
        "window_closed": "Window closed",
        "window_position": "Unable to read window position",
        "window_size": "Invalid window size (window may be minimized)",
        "printwindow_failed": "PrintWindow failed",
        "getdibits_failed": "GetDIBits failed",
        "cleanup_failed": "Cleanup failed for {name}: {error}",
        "engine_error": "Engine error: {error}",
        "window_reconnected": "{name}: window reconnected (game restarted)",
        "window_closed_skip": "{name}: window closed; skipped",
        "warning_minimized": "Window minimized; image may be black",
        "warning_blank": "Image appears blank",
        "cleanup_log": "{name}: deleted {count} image(s), freed {size:.1f} MB",
    },
    "zh": {
        "app_name": "EVE 自动截图",
        "window_title": "EVE 客户端自动截图",
        "background_capture": "后台窗口可截",
        "language": "语言",
        "clients": "客户端",
        "clients_count": "客户端：{count} 个",
        "refresh_list": "刷新列表",
        "select_none": "全不选",
        "select_all": "全选",
        "capture_interval": "截图间隔",
        "seconds": "秒",
        "save_directory": "保存目录",
        "browse": "浏览",
        "image_format": "图片格式",
        "client_only": "只截游戏画面（去掉标题栏）",
        "auto_cleanup": "自动清理",
        "clean_none": "不清理",
        "clean_hours": "按时间（小时）",
        "clean_gb": "按容量（GB）",
        "start": "开始自动截图",
        "stop": "停止",
        "capture_once": "立即截一次",
        "ready": "就绪",
        "no_clients": "未找到 EVE 客户端窗口\n（请确认游戏已启动，不是仅打开启动器）",
        "minimized": "已最小化",
        "status_running": "运行中 · 已勾选 {selected} 个 · 已截图 {count} 张 · 间隔 {interval:g} 秒",
        "status_selected": "已勾选 {count} 个客户端",
        "select_save_directory": "选择截图保存目录",
        "client_not_running": "{name}：客户端未运行，已跳过",
        "stopping": "正在停止中，请稍候再开始。",
        "select_one": "请至少勾选一个客户端。",
        "interval_number": "截图间隔请填数字（秒）。",
        "interval_min": "截图间隔不能小于 1 秒。",
        "mkdir_failed": "无法创建保存目录：\n{error}",
        "start_log": "开始：{count} 个客户端，每 {interval:g} 秒一次",
        "saved_to": "保存到 {path}",
        "keep_recent": "保留最近 {hours:g} 小时",
        "per_character_limit": "每角色上限 {size:g} GB",
        "auto_cleanup_log": "自动清理：{rules}",
        "clean_number": "自动清理数值请填数字。",
        "clean_positive": "自动清理数值必须大于 0。",
        "unit_hours": "小时（超时自动删除）",
        "unit_gb": "GB（每角色文件夹上限，超出删最旧）",
        "stopped": "已停止",
        "manual_capture": "手动截图一次",
        "window_closed": "窗口已关闭",
        "window_position": "无法读取窗口位置",
        "window_size": "窗口尺寸无效（可能已最小化）",
        "printwindow_failed": "PrintWindow 失败",
        "getdibits_failed": "GetDIBits 失败",
        "cleanup_failed": "清理失败 {name}：{error}",
        "engine_error": "引擎异常：{error}",
        "window_reconnected": "{name}：窗口已重连（游戏重开）",
        "window_closed_skip": "{name}：窗口已关闭，跳过",
        "warning_minimized": "窗口最小化，画面可能为黑屏",
        "warning_blank": "画面疑似空白",
        "cleanup_log": "{name}：清理 {count} 张，释放 {size:.1f} MB",
    },
}
CURRENT_LANGUAGE = "en"


def tr(key, **kwargs):
    """按当前语言返回文本；未知语言或键回退到英文。"""
    text = TRANSLATIONS.get(CURRENT_LANGUAGE, TRANSLATIONS["en"]).get(
        key, TRANSLATIONS["en"].get(key, key))
    return text.format(**kwargs) if kwargs else text


def set_language(language):
    global CURRENT_LANGUAGE
    CURRENT_LANGUAGE = language if language in TRANSLATIONS else "en"


# --------------------------------------------------------------------------
# 常量
# --------------------------------------------------------------------------
WINDOW_CLASS = "trinityWindow"           # EVE 客户端真实窗口类名
TITLE_RE = re.compile(r"^EVE\s+-\s*(.+)$")

PW_RENDERFULLCONTENT = 0x00000002        # 让 DirectX 窗口也能被 PrintWindow 抓取

APP_NAME = "EVE Auto Screenshot"
if getattr(sys, "frozen", False):
    APP_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

# 配置保存在用户目录下，exe 放哪都能读到同一份设置
CONFIG_DIR = os.path.join(os.environ.get("APPDATA") or APP_DIR,
                          "EVE-Screenshot")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")
# 旧版本把配置放在 exe 旁边，首次启动自动迁移
LEGACY_CONFIG_FILE = os.path.join(APP_DIR, "eve_screenshot_config.json")


def load_config():
    """读取上次的界面配置，文件缺失/损坏时返回空 dict。"""
    for path in (CONFIG_FILE, LEGACY_CONFIG_FILE):
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
                if isinstance(cfg, dict):
                    return cfg
        except Exception:
            continue
    return {}


def save_config(cfg):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

# 配色（暗色 / EVE 风格）
C_BG = "#0d1117"
C_PANEL = "#151b24"
C_CARD = "#1b2431"
C_BORDER = "#2b3644"
C_TEXT = "#d8e0ea"
C_MUTED = "#78899c"
C_ACCENT = "#22d3ee"
C_OK = "#34d399"
C_WARN = "#fbbf24"
C_ERR = "#f87171"
C_START = "#0e7490"
C_STOP = "#9f1239"

FONT = "Microsoft YaHei UI"

# --------------------------------------------------------------------------
# Win32
# --------------------------------------------------------------------------
user32 = ctypes.WinDLL("user32", use_last_error=True)
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.ClientToScreen.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
user32.IsWindow.argtypes = [wintypes.HWND]
user32.IsIconic.argtypes = [wintypes.HWND]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [("bmiHeader", BITMAPINFOHEADER), ("bmiColors", wintypes.DWORD * 3)]


def enable_dpi_awareness():
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)   # per-monitor aware
    except Exception:
        try:
            user32.SetProcessDPIAware()
        except Exception:
            pass


def set_dark_titlebar(hwnd):
    """Windows 10/11 深色标题栏，让窗口和暗色 UI 融为一体。"""
    try:
        v = ctypes.c_int(1)
        for attr in (20, 19):        # 20: 新版, 19: 旧版 1809
            if ctypes.windll.dwmapi.DwmSetWindowAttribute(
                    wintypes.HWND(hwnd), attr, ctypes.byref(v),
                    ctypes.sizeof(v)) == 0:
                break
    except Exception:
        pass


def enum_eve_windows():
    """返回 [(hwnd, 角色名), ...]，按角色名排序。"""
    found = []
    proto = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _cb(hwnd, _):
        n = user32.GetWindowTextLengthW(hwnd)
        if n <= 4:
            return True
        buf = ctypes.create_unicode_buffer(n + 1)
        user32.GetWindowTextW(hwnd, buf, n + 1)
        title = buf.value
        m = TITLE_RE.match(title)
        if not m:
            return True
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(hwnd, cls, 64)
        if cls.value != WINDOW_CLASS:
            return True
        found.append((hwnd, m.group(1).strip()))
        return True

    user32.EnumWindows(proto(_cb), 0)
    return sorted(found, key=lambda x: x[1].lower())


def find_hwnd_by_name(name):
    """按角色名在当前 EVE 窗口里找 hwnd，找不到返回 None。"""
    for hwnd, n in enum_eve_windows():
        if n == name:
            return hwnd
    return None


def window_rect(hwnd):
    r = wintypes.RECT()
    if not user32.GetWindowRect(hwnd, ctypes.byref(r)):
        return None
    return r


def capture_window(hwnd, client_only=True):
    """抓取窗口位图，返回 PIL.Image。窗口在后台也能抓到画面。"""
    if not user32.IsWindow(hwnd):
        raise RuntimeError(tr("window_closed"))

    wr = window_rect(hwnd)
    if wr is None:
        raise RuntimeError(tr("window_position"))
    w, h = wr.right - wr.left, wr.bottom - wr.top
    if w <= 0 or h <= 0:
        raise RuntimeError(tr("window_size"))

    hdc_screen = user32.GetDC(0)
    hdc_mem = gdi32.CreateCompatibleDC(hdc_screen)
    hbmp = gdi32.CreateCompatibleBitmap(hdc_screen, w, h)
    old = gdi32.SelectObject(hdc_mem, hbmp)
    try:
        if not user32.PrintWindow(hwnd, hdc_mem, PW_RENDERFULLCONTENT):
            raise RuntimeError(tr("printwindow_failed"))

        bi = BITMAPINFO()
        bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
        bi.bmiHeader.biWidth = w
        bi.bmiHeader.biHeight = -h          # 负数 = 自上而下
        bi.bmiHeader.biPlanes = 1
        bi.bmiHeader.biBitCount = 32
        bi.bmiHeader.biCompression = 0

        buf = ctypes.create_string_buffer(w * h * 4)
        if gdi32.GetDIBits(hdc_mem, hbmp, 0, h, buf, ctypes.byref(bi), 0) == 0:
            raise RuntimeError(tr("getdibits_failed"))
        img = Image.frombuffer("RGB", (w, h), buf, "raw", "BGRX", 0, 1).copy()
    finally:
        gdi32.SelectObject(hdc_mem, old)
        gdi32.DeleteObject(hbmp)
        gdi32.DeleteDC(hdc_mem)
        user32.ReleaseDC(0, hdc_screen)

    # 裁掉标题栏与边框，只留游戏画面
    if client_only:
        cr = wintypes.RECT()
        pt = wintypes.POINT(0, 0)
        if user32.GetClientRect(hwnd, ctypes.byref(cr)) and \
                user32.ClientToScreen(hwnd, ctypes.byref(pt)):
            ox, oy = pt.x - wr.left, pt.y - wr.top
            box = (max(0, ox), max(0, oy),
                   min(w, ox + cr.right), min(h, oy + cr.bottom))
            if box[2] > box[0] and box[3] > box[1]:
                img = img.crop(box)
    return img


def looks_blank(img):
    """检测是否整幅近似纯色（最小化时常见）。"""
    try:
        small = img.convert("L").resize((80, 45))
        return ImageStat.Stat(small).stddev[0] < 3.0
    except Exception:
        return False


def safe_filename(name):
    s = re.sub(r'[\\/:*?"<>|\r\n\t]', "_", name).strip().strip(".")
    return s or "unknown"


def make_app_icon(size=256):
    """生成应用图标：深色底 + 青色准星。"""
    from PIL import ImageDraw
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    k = size / 256.0

    def px(*v):
        return [int(round(x * k)) for x in v]

    d.rounded_rectangle(px(6, 6, 250, 250), radius=int(46 * k), fill="#0d1117")
    d.ellipse(px(52, 52, 204, 204), outline="#22d3ee", width=max(2, int(11 * k)))
    d.ellipse(px(110, 110, 146, 146), fill="#22d3ee")
    w = max(2, int(9 * k))
    d.line(px(128, 22, 128, 54), fill="#22d3ee", width=w)
    d.line(px(128, 202, 128, 234), fill="#22d3ee", width=w)
    d.line(px(22, 128, 54, 128), fill="#22d3ee", width=w)
    d.line(px(202, 128, 234, 128), fill="#22d3ee", width=w)
    return img


IMG_EXTS = (".png", ".jpg", ".jpeg")

# 自动清理方式（二选一），配置中保存稳定的键而非界面语言文本
CLEAN_MODE_KEYS = ("none", "hours", "gb")
LEGACY_CLEAN_MODES = {
    "不清理": "none",
    "按时间（小时）": "hours",
    "按容量（GB）": "gb",
    "Disabled": "none",
    "By age (hours)": "hours",
    "By size (GB)": "gb",
}


def cleanup_folder(folder, keep_hours=0.0, max_gb=0.0, log_cb=None):
    """按时间与容量清理单个角色文件夹，返回 (删除数, 释放字节数)。"""
    try:
        files = []
        for fn in os.listdir(folder):
            if not fn.lower().endswith(IMG_EXTS):
                continue
            p = os.path.join(folder, fn)
            if not os.path.isfile(p):
                continue
            try:
                st = os.stat(p)
                files.append((st.st_mtime, st.st_size, p))
            except OSError:
                continue
    except OSError:
        return 0, 0
    if not files:
        return 0, 0

    files.sort()                # 按修改时间升序，最旧在前
    doomed = set()
    now = time.time()

    # 规则1：超过保留时长的删除
    if keep_hours > 0:
        cutoff = now - keep_hours * 3600.0
        for mt, _, p in files:
            if mt < cutoff:
                doomed.add(p)

    # 规则2：超过容量上限，从最旧的开始删
    if max_gb > 0:
        limit = max_gb * (1024 ** 3)
        total = sum(sz for mt, sz, p in files if p not in doomed)
        if total > limit:
            for mt, sz, p in files:
                if total <= limit:
                    break
                if p in doomed:
                    continue
                doomed.add(p)
                total -= sz

    deleted, freed = 0, 0
    for mt, sz, p in files:
        if p not in doomed:
            continue
        try:
            os.remove(p)
            deleted += 1
            freed += sz
        except OSError as e:
            if log_cb:
                log_cb("✗ " + tr("cleanup_failed",
                                  name=os.path.basename(p), error=e), "err")
    return deleted, freed


# --------------------------------------------------------------------------
# 后台截图引擎
# --------------------------------------------------------------------------
class ShotEngine:
    def __init__(self, log_cb, done_cb):
        self._log = log_cb
        self._done = done_cb
        self._stop = threading.Event()
        self._thread = None
        self._lock = threading.Lock()
        self.interval = 60.0
        self.outdir = os.path.join(APP_DIR, "screenshots")
        self.fmt = "PNG"
        self.client_only = True
        self.keep_hours = 0.0     # 0 = 不按时间清理
        self.max_gb = 0.0         # 0 = 不按容量清理
        self.targets = []           # [(hwnd, name)]
        self.count = 0

    @property
    def running(self):
        return self._thread is not None and self._thread.is_alive()

    def start(self, targets, interval, outdir, fmt, client_only,
              keep_hours=0.0, max_gb=0.0):
        if self.running:
            return
        self.targets = list(targets)
        self.interval = interval
        self.outdir = outdir
        self.fmt = fmt
        self.client_only = client_only
        self.keep_hours = keep_hours
        self.max_gb = max_gb
        self.count = 0
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()

    def shoot_once_now(self):
        threading.Thread(target=self._shoot_all, daemon=True).start()

    def _run(self):
        try:
            while not self._stop.is_set():
                t0 = time.time()
                self._shoot_all()
                # 扣掉截图耗时，让实际间隔贴近设定值
                wait = max(0.2, self.interval - (time.time() - t0))
                if self._stop.wait(wait):
                    break
        except Exception as e:
            self._log("✗ " + tr("engine_error", error=e), "err")
        finally:
            self._done()

    def _shoot_all(self):
        with self._lock:
            for i, (hwnd, name) in enumerate(self.targets):
                if self._stop.is_set():
                    return
                try:
                    if not user32.IsWindow(hwnd):
                        # 游戏重开后 hwnd 失效，按角色名自动重连新窗口
                        new = find_hwnd_by_name(name)
                        if new:
                            self.targets[i] = (new, name)
                            hwnd = new
                            self._log("↻ " + tr("window_reconnected", name=name), "ok")
                        else:
                            self._log("✗ " + tr("window_closed_skip", name=name), "err")
                            continue
                    # 标题可能随角色切换变化，以当前标题为准
                    n = user32.GetWindowTextLengthW(hwnd)
                    buf = ctypes.create_unicode_buffer(n + 1)
                    user32.GetWindowTextW(hwnd, buf, n + 1)
                    m = TITLE_RE.match(buf.value)
                    cur = m.group(1).strip() if m else name
                    if cur != name:
                        # 同窗口换了角色：更新名字，后续重连按新名字找
                        self.targets[i] = (hwnd, cur)
                        name = cur

                    minimized = bool(user32.IsIconic(hwnd))
                    img = capture_window(hwnd, self.client_only)

                    folder = os.path.join(self.outdir, safe_filename(cur))
                    os.makedirs(folder, exist_ok=True)
                    ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
                    ext = "jpg" if self.fmt == "JPEG" else "png"
                    path = os.path.join(folder, f"{safe_filename(cur)}_{ts}.{ext}")

                    if ext == "jpg":
                        img.save(path, "JPEG", quality=92)
                    else:
                        img.save(path, "PNG")

                    self.count += 1
                    size_kb = os.path.getsize(path) // 1024
                    warn = ""
                    if minimized:
                        warn = " ⚠" + tr("warning_minimized")
                    elif looks_blank(img):
                        warn = " ⚠" + tr("warning_blank")
                    self._log(f"✓ {cur}  {img.width}x{img.height}  {size_kb} KB{warn}",
                              "warn" if warn else "ok")
                except Exception as e:
                    self._log(f"✗ {name}：{e}", "err")
            self._cleanup_all()

    def _cleanup_all(self):
        """每轮截图后按时间/容量规则清理所有角色文件夹。"""
        if self.keep_hours <= 0 and self.max_gb <= 0:
            return
        try:
            subdirs = [os.path.join(self.outdir, d)
                       for d in os.listdir(self.outdir)]
        except OSError:
            return
        for folder in subdirs:
            if not os.path.isdir(folder):
                continue
            n, freed = cleanup_folder(folder, self.keep_hours, self.max_gb,
                                      log_cb=self._log)
            if n:
                name = os.path.basename(folder)
                self._log("− " + tr("cleanup_log", name=name, count=n,
                                      size=freed / (1024 ** 2)), "warn")


# --------------------------------------------------------------------------
# UI
# --------------------------------------------------------------------------
class App:
    def __init__(self, root):
        self.root = root
        self.cfg = load_config()
        set_language(self.cfg.get("language", "en"))
        self.logq = queue.Queue()
        self.clients = []           # dict: hwnd, name, var, size
        self.checked = set()        # 记住勾选状态
        self.engine = ShotEngine(self.push_log, self.on_engine_done)

        root.title(tr("app_name"))
        root.configure(bg=C_BG)
        root.geometry("660x760")
        root.minsize(600, 640)
        try:
            from PIL import ImageTk
            self._icon = ImageTk.PhotoImage(make_app_icon(64))
            root.iconphoto(True, self._icon)
        except Exception:
            pass

        self._build_style()
        self._build_ui()
        self.refresh_clients()
        root.after(10, self._apply_dark_frame)
        root.after(120, self._drain_log)
        root.protocol("WM_DELETE_WINDOW", self.on_close)

    def _apply_dark_frame(self):
        self.root.update_idletasks()
        try:
            set_dark_titlebar(int(self.root.wm_frame(), 16))
        except Exception:
            pass

    # ---------- 样式 ----------
    def _build_style(self):
        st = ttk.Style(self.root)
        try:
            st.theme_use("clam")
        except Exception:
            pass
        st.configure("TCombobox",
                     fieldbackground=C_CARD, background=C_CARD,
                     foreground=C_TEXT, arrowcolor=C_ACCENT,
                     bordercolor=C_BORDER, lightcolor=C_CARD, darkcolor=C_CARD,
                     selectbackground=C_CARD, selectforeground=C_TEXT)
        st.map("TCombobox", fieldbackground=[("readonly", C_CARD)],
               foreground=[("readonly", C_TEXT)])
        st.configure("Vertical.TScrollbar", background=C_CARD, troughcolor=C_PANEL,
                     bordercolor=C_PANEL, arrowcolor=C_MUTED, lightcolor=C_CARD,
                     darkcolor=C_CARD)
        # 去掉上下箭头，只留槽和滑块，全部自绘颜色
        st.layout("EVE.Vertical.TScrollbar", [
            ("Vertical.Scrollbar.trough", {
                "sticky": "ns",
                "children": [("Vertical.Scrollbar.thumb",
                              {"expand": "1", "sticky": "nswe"})]})
        ])
        st.configure("EVE.Vertical.TScrollbar",
                     troughcolor=C_PANEL, background="#232c39",
                     bordercolor=C_PANEL, lightcolor="#232c39",
                     darkcolor="#232c39", gripcount=0, relief="flat",
                     width=8)
        st.map("EVE.Vertical.TScrollbar",
               background=[("active", C_MUTED), ("pressed", C_ACCENT)])
        self.root.option_add("*TCombobox*Listbox.background", C_CARD)
        self.root.option_add("*TCombobox*Listbox.foreground", C_TEXT)
        self.root.option_add("*TCombobox*Listbox.selectBackground", C_ACCENT)
        self.root.option_add("*TCombobox*Listbox.selectForeground", C_BG)

    def _build_ui(self):
        outer = tk.Frame(self.root, bg=C_BG)
        outer.pack(fill="both", expand=True, padx=16, pady=14)

        # 标题与语言切换
        head = tk.Frame(outer, bg=C_BG)
        head.pack(fill="x")
        self.lbl_title = tk.Label(head, text=tr("window_title"), bg=C_BG, fg=C_TEXT,
                                  font=(FONT, 15, "bold"))
        self.lbl_title.pack(side="left")
        self.lbl_subtitle = tk.Label(head, text=tr("background_capture"),
                                     bg=C_BG, fg=C_MUTED, font=(FONT, 9))
        self.lbl_subtitle.pack(side="left", padx=(10, 0), pady=(6, 0))
        self.var_language = tk.StringVar(
            value="中文" if CURRENT_LANGUAGE == "zh" else "English")
        self.cb_language = ttk.Combobox(
            head, textvariable=self.var_language, values=["English", "中文"],
            state="readonly", width=9, font=(FONT, 9))
        self.cb_language.pack(side="right")
        self.cb_language.bind("<<ComboboxSelected>>", self._on_language)
        self.lbl_language = tk.Label(head, text=tr("language"), bg=C_BG,
                                     fg=C_MUTED, font=(FONT, 9))
        self.lbl_language.pack(side="right", padx=(0, 6))

        # ---- 客户端列表 ----
        bar = tk.Frame(outer, bg=C_BG)
        bar.pack(fill="x", pady=(14, 6))
        self.lbl_count = tk.Label(bar, text=tr("clients"), bg=C_BG, fg=C_MUTED,
                                  font=(FONT, 9))
        self.lbl_count.pack(side="left")
        self.btn_refresh = self._btn(bar, tr("refresh_list"), self.refresh_clients,
                                     bg=C_CARD, fg=C_TEXT, small=True)
        self.btn_refresh.pack(side="right")
        self.btn_none = self._btn(bar, tr("select_none"), lambda: self.set_all(False),
                                  bg=C_CARD, fg=C_TEXT, small=True)
        self.btn_none.pack(side="right", padx=(0, 6))
        self.btn_all = self._btn(bar, tr("select_all"), lambda: self.set_all(True),
                                 bg=C_CARD, fg=C_TEXT, small=True)
        self.btn_all.pack(side="right", padx=(0, 6))

        listwrap = tk.Frame(outer, bg=C_BORDER)
        listwrap.pack(fill="both", expand=False)
        self.canvas = tk.Canvas(listwrap, bg=C_CARD, highlightthickness=0,
                                height=200, bd=0)
        self.canvas.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        sb = self._scrollbar(listwrap, self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        self._sb_list = sb

        self.inner = tk.Frame(self.canvas, bg=C_CARD)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self._fit_list())
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfig(
            self._win, width=e.width))
        # 滚轮只在鼠标进入列表时接管，避免影响日志区
        self.canvas.bind("<Enter>", lambda e: self.canvas.bind_all(
            "<MouseWheel>", self._on_wheel))
        self.canvas.bind("<Leave>", lambda e: self.canvas.unbind_all("<MouseWheel>"))

        # ---- 参数区 ----
        param = tk.Frame(outer, bg=C_BG)
        param.pack(fill="x", pady=(16, 0))
        param.columnconfigure(1, weight=1)

        self.lbl_interval = tk.Label(param, text=tr("capture_interval"), bg=C_BG,
                                     fg=C_MUTED, font=(FONT, 9))
        self.lbl_interval.grid(row=0, column=0, sticky="w", pady=6)
        row1 = tk.Frame(param, bg=C_BG)
        row1.grid(row=0, column=1, sticky="w")
        self.var_interval = tk.StringVar(
            value=str(self.cfg.get("interval") or "60"))
        tk.Entry(row1, textvariable=self.var_interval, width=8, bg=C_CARD,
                 fg=C_TEXT, insertbackground=C_ACCENT, relief="flat",
                 font=(FONT, 10), highlightthickness=1,
                 highlightbackground=C_BORDER,
                 highlightcolor=C_ACCENT).pack(side="left", ipady=3, padx=(0, 6))
        self.lbl_seconds = tk.Label(row1, text=tr("seconds"), bg=C_BG,
                                    fg=C_MUTED, font=(FONT, 9))
        self.lbl_seconds.pack(side="left")

        self.lbl_outdir = tk.Label(param, text=tr("save_directory"), bg=C_BG,
                                   fg=C_MUTED, font=(FONT, 9))
        self.lbl_outdir.grid(row=1, column=0, sticky="w", pady=6)
        row2 = tk.Frame(param, bg=C_BG)
        row2.grid(row=1, column=1, sticky="ew")
        row2.columnconfigure(0, weight=1)
        self.var_outdir = tk.StringVar(
            value=self.cfg.get("outdir") or os.path.join(APP_DIR, "screenshots"))
        tk.Entry(row2, textvariable=self.var_outdir, bg=C_CARD, fg=C_TEXT,
                 insertbackground=C_ACCENT, relief="flat", font=(FONT, 9),
                 highlightthickness=1, highlightbackground=C_BORDER,
                 highlightcolor=C_ACCENT).grid(row=0, column=0, sticky="ew",
                                               ipady=4)
        self.btn_browse = self._btn(row2, tr("browse"), self.pick_dir,
                                    bg=C_CARD, fg=C_TEXT, small=True)
        self.btn_browse.grid(row=0, column=1, padx=(6, 0))

        self.lbl_format = tk.Label(param, text=tr("image_format"), bg=C_BG,
                                   fg=C_MUTED, font=(FONT, 9))
        self.lbl_format.grid(row=2, column=0, sticky="w", pady=6)
        row3 = tk.Frame(param, bg=C_BG)
        row3.grid(row=2, column=1, sticky="w")
        self.var_fmt = tk.StringVar(
            value=self.cfg.get("fmt") if self.cfg.get("fmt") in ("PNG", "JPEG")
            else "PNG")
        cb = ttk.Combobox(row3, textvariable=self.var_fmt, values=["PNG", "JPEG"],
                          state="readonly", width=8, font=(FONT, 9))
        cb.pack(side="left")
        self.var_client_only = tk.BooleanVar(
            value=bool(self.cfg.get("client_only", True)))
        self.chk_client_only = tk.Checkbutton(
            row3, text=tr("client_only"), variable=self.var_client_only,
            bg=C_BG, fg=C_TEXT, activebackground=C_BG,
            activeforeground=C_ACCENT, selectcolor=C_CARD, font=(FONT, 9),
            bd=0, highlightthickness=0)
        self.chk_client_only.pack(side="left", padx=(16, 0))

        self.lbl_clean = tk.Label(param, text=tr("auto_cleanup"), bg=C_BG,
                                  fg=C_MUTED, font=(FONT, 9))
        self.lbl_clean.grid(row=3, column=0, sticky="w", pady=6)
        row4 = tk.Frame(param, bg=C_BG)
        row4.grid(row=3, column=1, sticky="w")
        saved_clean_mode = self.cfg.get("clean_mode", "none")
        self._clean_mode = LEGACY_CLEAN_MODES.get(saved_clean_mode, saved_clean_mode)
        if self._clean_mode not in CLEAN_MODE_KEYS:
            self._clean_mode = "none"
        self.var_clean_mode = tk.StringVar(value=tr("clean_" + self._clean_mode))
        self.cb_clean = ttk.Combobox(
            row4, textvariable=self.var_clean_mode,
            values=[tr("clean_" + key) for key in CLEAN_MODE_KEYS],
            state="readonly", width=20, font=(FONT, 9))
        self.cb_clean.pack(side="left")
        self.cb_clean.bind("<<ComboboxSelected>>", self._on_clean_mode)
        self.var_clean_value = tk.StringVar(value="24")
        self.ent_clean = tk.Entry(row4, textvariable=self.var_clean_value,
                                  width=6, bg=C_CARD, fg=C_TEXT,
                                  insertbackground=C_ACCENT, relief="flat",
                                  font=(FONT, 10), highlightthickness=1,
                                  highlightbackground=C_BORDER,
                                  justify="center",
                                  highlightcolor=C_ACCENT)
        self.lbl_clean_unit = tk.Label(row4, text="", bg=C_BG, fg=C_MUTED,
                                       font=(FONT, 9))
        # 记住各方式上次填的值（随配置持久化）
        self._clean_defaults = {
            "hours": str(self.cfg.get("clean_hours") or "24"),
            "gb": str(self.cfg.get("clean_gb") or "5"),
        }
        self._on_clean_mode()

        # ---- 按钮 ----
        btns = tk.Frame(outer, bg=C_BG)
        btns.pack(fill="x", pady=(16, 0))
        self.btn_start = self._btn(btns, tr("start"), self.on_start,
                                   bg=C_START, fg="#ecfeff", bold=True, wide=True)
        self.btn_start.pack(side="left", fill="x", expand=True, ipady=8)
        self.btn_stop = self._btn(btns, tr("stop"), self.on_stop,
                                  bg=C_STOP, fg="#ffe4e6", wide=True)
        self.btn_stop.pack(side="left", padx=(8, 0), ipady=8, fill="x",
                           expand=True)
        self.btn_shot = self._btn(btns, tr("capture_once"), self.on_shot_once,
                                  bg=C_CARD, fg=C_TEXT)
        self.btn_shot.configure(padx=18)
        self.btn_shot.pack(side="left", padx=(8, 0), ipady=8)

        self.lbl_status = tk.Label(outer, text=tr("ready"), bg=C_BG, fg=C_MUTED,
                                   font=(FONT, 9), anchor="w")
        self.lbl_status.pack(fill="x", pady=(10, 0))

        # ---- 日志 ----
        logwrap = tk.Frame(outer, bg=C_BORDER)
        logwrap.pack(fill="both", expand=True, pady=(6, 0))
        self.log = tk.Text(logwrap, bg="#0a0e13", fg=C_MUTED, relief="flat",
                           font=("Consolas", 9), height=8, wrap="word",
                           insertbackground=C_ACCENT, bd=0,
                           state="disabled")
        self.log.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        lsb = self._scrollbar(logwrap, self.log.yview)
        lsb.pack(side="right", fill="y", padx=(0, 1), pady=1)
        self.log.configure(yscrollcommand=lsb.set)
        self.log.tag_config("ok", foreground=C_OK)
        self.log.tag_config("err", foreground=C_ERR)
        self.log.tag_config("warn", foreground=C_WARN)
        self.log.tag_config("info", foreground=C_MUTED)

    def _on_language(self, event=None):
        language = "zh" if self.var_language.get() == "中文" else "en"
        if language == CURRENT_LANGUAGE:
            return
        set_language(language)
        self.cfg["language"] = language
        self._save_cfg()
        self._retranslate_ui()

    def _retranslate_ui(self):
        """原地切换界面语言，保留输入、日志、勾选状态和后台任务。"""
        self.root.title(tr("app_name"))
        self.lbl_title.configure(text=tr("window_title"))
        self.lbl_subtitle.configure(text=tr("background_capture"))
        self.lbl_language.configure(text=tr("language"))
        self.cb_language.configure(values=["English", "中文"])
        self.var_language.set("中文" if CURRENT_LANGUAGE == "zh" else "English")
        self.btn_refresh.configure(text=tr("refresh_list"))
        self.btn_none.configure(text=tr("select_none"))
        self.btn_all.configure(text=tr("select_all"))
        self.lbl_interval.configure(text=tr("capture_interval"))
        self.lbl_seconds.configure(text=tr("seconds"))
        self.lbl_outdir.configure(text=tr("save_directory"))
        self.btn_browse.configure(text=tr("browse"))
        self.lbl_format.configure(text=tr("image_format"))
        self.chk_client_only.configure(text=tr("client_only"))
        self.lbl_clean.configure(text=tr("auto_cleanup"))
        self.cb_clean.configure(
            values=[tr("clean_" + key) for key in CLEAN_MODE_KEYS])
        self.var_clean_mode.set(tr("clean_" + self._clean_mode))
        self._on_clean_mode()
        self.btn_start.configure(text=tr("start"))
        self.btn_stop.configure(text=tr("stop"))
        self.btn_shot.configure(text=tr("capture_once"))
        self.refresh_clients()
        self._sync_checked()

    def _scrollbar(self, parent, cmd):
        return ttk.Scrollbar(parent, orient="vertical", command=cmd,
                             style="EVE.Vertical.TScrollbar")

    def _fit_list(self):
        """列表高度自适应内容，超出上限才显示滚动条。"""
        self.inner.update_idletasks()
        h = self.inner.winfo_reqheight()
        box = self.canvas.bbox("all")
        if box:
            self.canvas.configure(scrollregion=box)
        limit = 250
        self.canvas.configure(height=min(max(h, 48), limit))
        if h > limit:
            if not self._sb_list.winfo_ismapped():
                self._sb_list.pack(side="right", fill="y", padx=(0, 1), pady=1)
        else:
            if self._sb_list.winfo_ismapped():
                self._sb_list.pack_forget()

    def _btn(self, parent, text, cmd, bg, fg, small=False, bold=False, wide=False):
        f = (FONT, 9, "bold") if (bold and not small) else (FONT, 9)
        b = tk.Button(parent, text=text, command=cmd, bg=bg, fg=fg,
                      activebackground=C_ACCENT, activeforeground=C_BG,
                      relief="flat", bd=0, font=f, cursor="hand2",
                      highlightthickness=0)
        if small:
            b.configure(padx=10, pady=3)
        elif wide:
            b.configure(pady=8)
        return b

    def _on_wheel(self, event):
        try:
            if self.canvas.winfo_containing(event.x_root, event.y_root) is None:
                return
            self.canvas.yview_scroll(int(-event.delta / 120), "units")
        except Exception:
            pass

    # ---------- 列表 ----------
    def refresh_clients(self):
        prev = set(self.checked)
        wins = enum_eve_windows()

        for w in self.inner.winfo_children():
            w.destroy()
        self.clients = []

        if not wins:
            tk.Label(self.inner, text=tr("no_clients"),
                     bg=C_CARD, fg=C_MUTED, font=(FONT, 9),
                     justify="left").pack(anchor="w", padx=14, pady=14)
            self.lbl_count.configure(text=tr("clients_count", count=0))
            self.checked = set()
            self._fit_list()
            return

        for hwnd, name in wins:
            var = tk.BooleanVar(value=(hwnd in prev) if prev else True)
            if prev and hwnd not in prev:
                var.set(False)
            r = window_rect(hwnd)
            size = f"{r.right - r.left} × {r.bottom - r.top}" if r else "—"
            mini = "  " + tr("minimized") if user32.IsIconic(hwnd) else ""

            row = tk.Frame(self.inner, bg=C_CARD)
            row.pack(fill="x", padx=6, pady=1)
            cbx = tk.Checkbutton(row, variable=var, bg=C_CARD, fg=C_TEXT,
                                 activebackground=C_CARD, activeforeground=C_ACCENT,
                                 selectcolor="#0d1117", bd=0, highlightthickness=0,
                                 command=self._sync_checked)
            cbx.pack(side="left", padx=(6, 2), pady=6)
            tk.Label(row, text=name, bg=C_CARD, fg=C_TEXT, font=(FONT, 10),
                     anchor="w").pack(side="left", padx=(2, 8))
            tk.Label(row, text=mini, bg=C_CARD, fg=C_WARN,
                     font=(FONT, 8)).pack(side="right", padx=8)
            tk.Label(row, text=size, bg=C_CARD, fg=C_MUTED,
                     font=("Consolas", 8)).pack(side="right")

            self.clients.append({"hwnd": hwnd, "name": name, "var": var})

        self._sync_checked()
        self.lbl_count.configure(text=tr("clients_count", count=len(wins)))
        self._fit_list()

    def _sync_checked(self):
        self.checked = {c["hwnd"] for c in self.clients if c["var"].get()}
        n = len(self.checked)
        if self.engine.running:
            self.lbl_status.configure(
                text=tr("status_running", selected=n, count=self.engine.count,
                        interval=self.engine.interval),
                fg=C_ACCENT)
        else:
            self.lbl_status.configure(text=tr("status_selected", count=n), fg=C_MUTED)

    def set_all(self, val):
        for c in self.clients:
            c["var"].set(val)
        self._sync_checked()

    # ---------- 操作 ----------
    def pick_dir(self):
        d = filedialog.askdirectory(initialdir=self.var_outdir.get() or APP_DIR,
                                    title=tr("select_save_directory"))
        if d:
            self.var_outdir.set(d)
            self._save_cfg()

    def _save_cfg(self):
        # 当前正在编辑的清理数值先记回对应方式
        prev = getattr(self, "_clean_prev", None)
        if prev:
            self._clean_defaults[prev] = self.var_clean_value.get()
        self.cfg.update({
            "language": CURRENT_LANGUAGE,
            "outdir": self.var_outdir.get().strip(),
            "interval": self.var_interval.get().strip(),
            "fmt": self.var_fmt.get(),
            "client_only": bool(self.var_client_only.get()),
            "clean_mode": self._clean_mode_key(),
            "clean_hours": self._clean_defaults.get("hours", "24"),
            "clean_gb": self._clean_defaults.get("gb", "5"),
        })
        save_config(self.cfg)

    def _targets(self):
        """产出勾选项；hwnd 已失效（游戏重开）时按角色名自动重连。"""
        remapped = False
        for c in self.clients:
            if not c["var"].get():
                continue
            if not user32.IsWindow(c["hwnd"]):
                new = find_hwnd_by_name(c["name"])
                if new:
                    c["hwnd"] = new
                    remapped = True
                else:
                    self.push_log("✗ " + tr("client_not_running", name=c["name"]),
                                  "err")
                    continue
            yield c["hwnd"], c["name"]
        if remapped:
            self._sync_checked()

    def on_start(self):
        if self.engine.running:
            messagebox.showinfo(tr("app_name"), tr("stopping"))
            return
        targets = list(self._targets())
        if not targets:
            messagebox.showwarning(tr("app_name"), tr("select_one"))
            return
        try:
            iv = float(self.var_interval.get().strip())
        except ValueError:
            messagebox.showwarning(tr("app_name"), tr("interval_number"))
            return
        if iv < 1:
            messagebox.showwarning(tr("app_name"), tr("interval_min"))
            return
        keep_hours, max_gb = self._cleanup_params()
        if keep_hours is None:
            return
        outdir = self.var_outdir.get().strip() or os.path.join(APP_DIR, "screenshots")
        try:
            os.makedirs(outdir, exist_ok=True)
        except Exception as e:
            messagebox.showerror(tr("app_name"), tr("mkdir_failed", error=e))
            return

        self.var_outdir.set(outdir)
        self._save_cfg()
        self.btn_start.configure(state="disabled", bg="#134e5c")
        self.engine.start(targets, iv, outdir, self.var_fmt.get(),
                          self.var_client_only.get(),
                          keep_hours=keep_hours, max_gb=max_gb)
        self.push_log("▶ " + tr("start_log", count=len(targets), interval=iv), "ok")
        self.push_log("  " + tr("saved_to", path=outdir), "info")
        rules = []
        if keep_hours > 0:
            rules.append(tr("keep_recent", hours=keep_hours))
        if max_gb > 0:
            rules.append(tr("per_character_limit", size=max_gb))
        if rules:
            separator = "，" if CURRENT_LANGUAGE == "zh" else ", "
            self.push_log("  " + tr("auto_cleanup_log", rules=separator.join(rules)),
                          "info")
        self._sync_checked()

    def _clean_mode_key(self):
        return self._clean_mode

    def _on_clean_mode(self, event=None):
        """切换清理方式：记住旧方式填的值，载入新方式上次的值。"""
        selected = self.var_clean_mode.get()
        for mode in CLEAN_MODE_KEYS:
            if selected == tr("clean_" + mode):
                self._clean_mode = mode
                break
        prev = getattr(self, "_clean_prev", None)
        if prev:
            self._clean_defaults[prev] = self.var_clean_value.get()
        key = self._clean_mode_key()
        self._clean_prev = None if key == "none" else key
        if key == "none":
            self.ent_clean.pack_forget()
            self.lbl_clean_unit.pack_forget()
            self._save_cfg()
            return
        self.var_clean_value.set(
            self._clean_defaults.get(key, "24" if key == "hours" else "5"))
        self.ent_clean.pack(side="left", ipady=3, padx=(8, 4))
        self.lbl_clean_unit.configure(
            text=tr("unit_hours" if key == "hours" else "unit_gb"))
        self.lbl_clean_unit.pack(side="left")
        self._save_cfg()

    def _cleanup_params(self):
        """解析清理参数（二选一），非法输入弹窗并返回 (None, None)。"""
        key = self._clean_mode_key()
        if key == "none":
            return 0.0, 0.0
        try:
            v = float(self.var_clean_value.get().strip())
        except ValueError:
            messagebox.showwarning(tr("app_name"), tr("clean_number"))
            return None, None
        if v <= 0:
            messagebox.showwarning(tr("app_name"), tr("clean_positive"))
            return None, None
        return (v, 0.0) if key == "hours" else (0.0, v)

    def on_stop(self):
        if not self.engine.running:
            return
        self.engine.stop()
        self.push_log("■ " + tr("stopped"), "warn")
        self.btn_start.configure(state="normal", bg=C_START)
        self.lbl_status.configure(text=tr("stopped"), fg=C_MUTED)

    def on_shot_once(self):
        if not self.engine.running:
            targets = list(self._targets())
            if not targets:
                messagebox.showwarning(tr("app_name"), tr("select_one"))
                return
            self.engine.targets = targets
            self.engine.outdir = self.var_outdir.get().strip() or \
                os.path.join(APP_DIR, "screenshots")
            self.engine.fmt = self.var_fmt.get()
            self.engine.client_only = self.var_client_only.get()
            keep_hours, max_gb = self._cleanup_params()
            if keep_hours is None:
                return
            self.engine.keep_hours = keep_hours
            self.engine.max_gb = max_gb
            try:
                os.makedirs(self.engine.outdir, exist_ok=True)
            except Exception as e:
                messagebox.showerror(tr("app_name"), tr("mkdir_failed", error=e))
                return
        self.push_log("· " + tr("manual_capture"), "info")
        self.engine.shoot_once_now()

    def on_engine_done(self):
        # 后台线程里调用：只投递事件，UI 更新交给主线程
        self.logq.put(("", "__done__"))

    def _engine_done_ui(self):
        self.btn_start.configure(state="normal", bg=C_START)
        self._sync_checked()
        if not self.engine.running:
            self.lbl_status.configure(text=tr("stopped"), fg=C_MUTED)

    # ---------- 日志 ----------
    def push_log(self, msg, tag="info"):
        self.logq.put((msg, tag))

    def _drain_log(self):
        try:
            while True:
                msg, tag = self.logq.get_nowait()
                if tag == "__done__":
                    try:
                        self._engine_done_ui()
                    except Exception:
                        pass
                    continue
                ts = datetime.datetime.now().strftime("%H:%M:%S")
                self.log.configure(state="normal")
                self.log.insert("end", f"[{ts}] {msg}\n", tag)
                self.log.see("end")
                # 限制行数，避免长时间运行内存膨胀
                if int(self.log.index("end-1c").split(".")[0]) > 800:
                    self.log.delete("1.0", "300.0")
                self.log.configure(state="disabled")
                if tag == "ok" and self.engine.running:
                    self._sync_checked()
        except queue.Empty:
            pass
        self.root.after(120, self._drain_log)

    def on_close(self):
        self.engine.stop()
        self._save_cfg()
        try:
            self.root.destroy()
        except Exception:
            pass


def main():
    enable_dpi_awareness()
    root = tk.Tk()
    app = App(root)
    # 后台线程通过 queue 回传日志，这里只是保持引用
    _ = app
    root.mainloop()


if __name__ == "__main__":
    main()

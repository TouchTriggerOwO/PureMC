# -*- coding: utf-8 -*-
"""PureMC - компактный лаунчер Minecraft."""

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import traceback
import uuid
import webbrowser
import zipfile
from pathlib import Path

import requests
from PIL import Image, ImageFilter

from PyQt6.QtCore import (
    Qt,
    QObject,
    QThread,
    pyqtSignal,
    pyqtSlot,
    QSize,
    QRect,
    QRectF,
    QPointF,
    QPoint,
    QTimer,
    QUrl,
)
from PyQt6.QtGui import (
    QFont,
    QColor,
    QPalette,
    QIcon,
    QPixmap,
    QImage,
    QPainter,
    QDesktopServices,
    QCursor,
    QLinearGradient,
    QPen,
    QFontMetricsF,
    QPainterPath,
)
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QProgressBar,
    QDialog,
    QLineEdit,
    QFileDialog,
    QMessageBox,
    QScrollArea,
    QTextEdit,
    QCheckBox,
    QSlider,
    QRadioButton,
    QButtonGroup,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QFrame,
    QSpacerItem,
    QGraphicsDropShadowEffect,
    QSplashScreen,
    QColorDialog,
)

import minecraft_launcher_lib as mll
from minecraft_launcher_lib.mod_loader import get_mod_loader
from minecraft_launcher_lib.utils import (
    get_minecraft_directory,
    get_version_list,
    is_version_valid,
)
from minecraft_launcher_lib.install import install_minecraft_version
from minecraft_launcher_lib.command import get_minecraft_command
from minecraft_launcher_lib.runtime import (
    get_version_runtime_information,
    get_installed_jvm_runtimes,
    install_jvm_runtime,
    get_executable_path,
)

# ---------------------------------------------------------------------------
# Константы
# ---------------------------------------------------------------------------
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))


def resource_path(relative_path):
    """Путь к ресурсу: в собранном exe — из папки распаковки PyInstaller, иначе рядом со скриптом."""
    if getattr(sys, "frozen", False):
        base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, relative_path)


APP_NAME = "PureMC"


def get_app_data_dir():
    """Папка для данных приложения в профиле пользователя (чтобы не писать в Program Files)."""
    base = os.getenv("APPDATA") or os.path.expanduser("~")
    path = os.path.join(base, APP_NAME)
    try:
        os.makedirs(path, exist_ok=True)
    except Exception:
        pass
    return path


APP_DATA_DIR = get_app_data_dir()
CONFIG_PATH = os.path.join(APP_DATA_DIR, "config.json")
VERSIONS_CACHE_PATH = os.path.join(APP_DATA_DIR, "versions_cache.json")
BANNERS_DIR = os.path.join(APP_DATA_DIR, "puremc_banners")
VERSIONS_TIMEOUT_MS = 5000
DISCORD_SVG = resource_path("discord.svg")
APP_ICON = resource_path("icon.ico")

APP_VERSION = "1.0.0"
# Адрес последнего релиза на GitHub API.
# Замените YOUR_USERNAME и YOUR_REPO на имя своего GitHub-аккаунта и название репозитория с релизами лаунчера.
GITHUB_UPDATE_USER = "TouchTriggerOwO"
GITHUB_UPDATE_REPO = "PureMC"
UPDATE_API_URL = (
    "https://"
    + "api.github.com"
    + "/repos/"
    + GITHUB_UPDATE_USER
    + "/"
    + GITHUB_UPDATE_REPO
    + "/releases/latest"
)

DISCORD_URL = "https://discord.gg/egCEEJaSv2"
YOUTUBE_URL = "https://youtube.com/@PureMC-launcher"
GITHUB_URL = "https://github.com/TouchTriggerOwO/PureMC"
TIKTOK_URL = "https://puremc.neocities.org/"
ELY_LOGIN_URL = "https://authserver.ely.by/auth/authenticate"
ELY_REFRESH_URL = "https://authserver.ely.by/auth/refresh"
ELY_VALIDATE_URL = "https://authserver.ely.by/auth/validate"
AUTHLIB_API = "https://api.github.com/repos/yushijinhun/authlib-injector/releases/latest"

LOADER_KEYS = {
    "Vanilla": None,
    "Fabric": "fabric",
    "Forge": "forge",
    "NeoForge": "neoforge",
    "Quilt": "quilt",
}

DEFAULT_CONFIG = {
    "theme": "dark",
    "game_dir": "",
    "isolate_profiles": True,
    "ram_gb": 4,
    "fullscreen": False,
    "width": 854,
    "height": 480,
    "java_mode": "auto",
    "java_path": "",
    "banner_mode": "common",
    "banner_common": "",
    "banner_per_version": {},
    "splash_use_banner": True,
    "blur": 10,
    "darken": 40,
    "accounts": [],
    "active_account": 0,
    "selected_version": "",
    "selected_loader": "Vanilla",
    "custom_style": {},
    "check_updates": True,
    "ignored_update_version": "",
}

DEFAULT_CUSTOM_STYLE = {
    "logo_pure": None,
    "logo_mc": None,
    "text": None,
    "progress": None,
    "control_bg": None,
    "control_text": None,
    "launch_bg": None,
    "launch_icon": None,
    "shadows_enabled": True,
    "shadow_blur": 20,
    "shadow_offset_y": 4,
    "shadow_opacity": 40,
    "shadow_color": "#000000",
}

COLOR_KEYS = (
    "logo_pure",
    "logo_mc",
    "text",
    "progress",
    "control_bg",
    "control_text",
    "launch_bg",
    "launch_icon",
)

BASE_STYLE_COLORS = {
    "dark": {
        "logo_pure": "#ffffff",
        "logo_mc": "#4CAF50",
        "text": "#f0f0f0",
        "progress": "#4CAF50",
        "control_bg": "#3c3c3c",
        "control_text": "#f0f0f0",
        "launch_bg": "#3c3c3c",
        "launch_icon": "#f0f0f0",
    },
    "light": {
        "logo_pure": "#000000",
        "logo_mc": "#4CAF50",
        "text": "#141414",
        "progress": "#4CAF50",
        "control_bg": "#e6e6e6",
        "control_text": "#141414",
        "launch_bg": "#e6e6e6",
        "launch_icon": "#141414",
    },
}


def get_custom_style(cfg):
    style = dict(DEFAULT_CUSTOM_STYLE)
    raw = cfg.get("custom_style", {}) if isinstance(cfg, dict) else {}
    if isinstance(raw, dict):
        for key in DEFAULT_CUSTOM_STYLE:
            if key in raw:
                style[key] = raw[key]
    return style


def get_style_colors(cfg):
    dark = (cfg.get("theme", "dark") if isinstance(cfg, dict) else "dark") == "dark"
    base = BASE_STYLE_COLORS["dark" if dark else "light"]
    style = get_custom_style(cfg)
    colors = dict(base)
    for key in COLOR_KEYS:
        val = style.get(key)
        if isinstance(val, str) and val:
            c = QColor(val)
            if c.isValid():
                colors[key] = c.name()
    return colors


def load_config():
    cfg = dict(DEFAULT_CONFIG)
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                cfg.update(data)
    except Exception:
        pass
    if not cfg.get("game_dir"):
        try:
            cfg["game_dir"] = get_minecraft_directory()
        except Exception:
            cfg["game_dir"] = os.path.join(os.path.expanduser("~"), ".minecraft")
    return cfg


def save_config(cfg):
    try:
        os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_profile_dir(cfg, version, loader_name):
    root = os.path.abspath(cfg.get("game_dir", "") or "")
    if not cfg.get("isolate_profiles", True):
        return root
    ver = (version or "").strip() or "unknown"
    loader = (loader_name or "Vanilla").strip() or "Vanilla"
    return os.path.join(root, "profiles", f"{ver}-{loader}")


def add_shadow(widget):
    effect = QGraphicsDropShadowEffect()
    effect.setBlurRadius(12)
    effect.setOffset(0, 2)
    effect.setColor(QColor(0, 0, 0, 100))
    widget.setGraphicsEffect(effect)



def make_palette(dark=True):
    pal = QPalette()
    if dark:
        pal.setColor(QPalette.ColorRole.Window, QColor(30, 30, 30))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(240, 240, 240))
        pal.setColor(QPalette.ColorRole.Base, QColor(45, 45, 45))
        pal.setColor(QPalette.ColorRole.AlternateBase, QColor(55, 55, 55))
        pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(60, 60, 60))
        pal.setColor(QPalette.ColorRole.ToolTipText, QColor(240, 240, 240))
        pal.setColor(QPalette.ColorRole.Text, QColor(240, 240, 240))
        pal.setColor(QPalette.ColorRole.Button, QColor(60, 60, 60))
        pal.setColor(QPalette.ColorRole.ButtonText, QColor(240, 240, 240))
        pal.setColor(QPalette.ColorRole.BrightText, QColor(255, 80, 80))
        pal.setColor(QPalette.ColorRole.Highlight, QColor(76, 175, 80))
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        pal.setColor(QPalette.ColorRole.Link, QColor(100, 180, 255))
    else:
        pal.setColor(QPalette.ColorRole.Window, QColor(245, 245, 245))
        pal.setColor(QPalette.ColorRole.WindowText, QColor(20, 20, 20))
        pal.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
        pal.setColor(QPalette.ColorRole.AlternateBase, QColor(235, 235, 235))
        pal.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 255))
        pal.setColor(QPalette.ColorRole.ToolTipText, QColor(20, 20, 20))
        pal.setColor(QPalette.ColorRole.Text, QColor(20, 20, 20))
        pal.setColor(QPalette.ColorRole.Button, QColor(230, 230, 230))
        pal.setColor(QPalette.ColorRole.ButtonText, QColor(20, 20, 20))
        pal.setColor(QPalette.ColorRole.BrightText, QColor(220, 0, 0))
        pal.setColor(QPalette.ColorRole.Highlight, QColor(76, 175, 80))
        pal.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
        pal.setColor(QPalette.ColorRole.Link, QColor(0, 100, 200))
    return pal


def make_control_palette(dark, colors, bg=None, text=None):
    pal = make_palette(dark)
    bg_color = QColor(bg) if bg else QColor(colors["control_bg"])
    text_color = QColor(text) if text else QColor(colors["control_text"])
    pal.setColor(QPalette.ColorRole.WindowText, QColor(colors["text"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(colors["text"]))
    pal.setColor(QPalette.ColorRole.Button, bg_color)
    pal.setColor(QPalette.ColorRole.ButtonText, text_color)
    pal.setColor(QPalette.ColorRole.Base, bg_color)
    pal.setColor(QPalette.ColorRole.AlternateBase, bg_color)
    pal.setColor(QPalette.ColorRole.Highlight, QColor(colors["logo_mc"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    return pal


def make_progress_palette(dark, colors):
    pal = make_palette(dark)
    pal.setColor(QPalette.ColorRole.WindowText, QColor(colors["text"]))
    pal.setColor(QPalette.ColorRole.Text, QColor(colors["text"]))
    pal.setColor(QPalette.ColorRole.Highlight, QColor(colors["progress"]))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor(colors["text"]))
    return pal


def process_banner(path, size, blur, darken):
    if not path or not os.path.exists(path):
        return None
    w, h = size
    if w < 10 or h < 10:
        return None
    try:
        img = Image.open(path).convert("RGBA")
        img_ratio = img.width / img.height if img.height else 1
        target_ratio = w / h
        if img_ratio > target_ratio:
            new_h = h
            new_w = int(h * img_ratio)
        else:
            new_w = w
            new_h = int(w / img_ratio) if img_ratio else h
        img = img.resize((max(1, new_w), max(1, new_h)), Image.LANCZOS)
        left = (img.width - w) // 2
        top = (img.height - h) // 2
        img = img.crop((left, top, left + w, top + h))
        if blur and blur > 0:
            img = img.filter(ImageFilter.GaussianBlur(radius=blur))
        if darken and darken > 0:
            overlay = Image.new("RGBA", img.size, (0, 0, 0, int(255 * darken / 100)))
            img = Image.alpha_composite(img, overlay)
        rgb = img.convert("RGB")
        data = rgb.tobytes("raw", "RGB")
        qimg = QImage(data, w, h, w * 3, QImage.Format.Format_RGB888)
        return QPixmap.fromImage(qimg)
    except Exception:
        return None


def load_versions_cache():
    try:
        with open(VERSIONS_CACHE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            data = data.get("versions", [])
        if isinstance(data, list):
            return [
                {"id": str(v["id"]), "type": str(v.get("type", "release"))}
                for v in data
                if isinstance(v, dict) and v.get("id")
            ]
    except Exception:
        pass
    return []


def save_versions_cache(vlist):
    try:
        data = [
            {"id": str(v.get("id", "")), "type": str(v.get("type", "release"))}
            for v in vlist
            if isinstance(v, dict) and v.get("id")
        ]
        if not data:
            return
        os.makedirs(os.path.dirname(VERSIONS_CACHE_PATH), exist_ok=True)
        with open(VERSIONS_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_local_versions(cfg):
    root = os.path.abspath(cfg.get("game_dir", "") or "")
    vdir = os.path.join(root, "versions")
    result = []
    try:
        for name in sorted(os.listdir(vdir), reverse=True):
            if os.path.isdir(os.path.join(vdir, name)):
                result.append({"id": name, "type": "release"})
    except Exception:
        pass
    return result


class VersionLoader(QThread):
    loaded_signal = pyqtSignal(list)
    failed_signal = pyqtSignal(str)

    def run(self):
        try:
            vlist = get_version_list()
            data = [
                {"id": str(v.get("id", "")), "type": str(v.get("type", "release"))}
                for v in vlist
                if isinstance(v, dict) and v.get("id")
            ]
            self.loaded_signal.emit(data)
        except Exception as e:
            self.failed_signal.emit(str(e))


def parse_version(value):
    parts = []
    for piece in str(value or "").strip().lstrip("vV").split("."):
        digits = ""
        for ch in piece:
            if ch.isdigit():
                digits += ch
            else:
                break
        parts.append(int(digits) if digits else 0)
    return tuple(parts) if parts else (0,)


def compare_versions(a, b):
    pa = list(parse_version(a))
    pb = list(parse_version(b))
    length = max(len(pa), len(pb))
    pa += [0] * (length - len(pa))
    pb += [0] * (length - len(pb))
    if tuple(pa) > tuple(pb):
        return 1
    if tuple(pa) < tuple(pb):
        return -1
    return 0


def is_newer_version(new_version, current_version=APP_VERSION):
    return compare_versions(new_version, current_version) > 0


class UpdateChecker(QThread):
    result_signal = pyqtSignal(dict)

    def __init__(self, api_url=None, timeout=5, parent=None):
        super().__init__(parent)
        self.api_url = api_url or UPDATE_API_URL
        self.timeout = timeout

    def run(self):
        try:
            headers = {
                "Accept": "application/vnd.github+json",
                "User-Agent": f"PureMC/{APP_VERSION}",
            }
            response = requests.get(self.api_url, timeout=self.timeout, headers=headers)
            if response.status_code == 404:
                self.result_signal.emit({"status": "error", "message": "Репозиторий обновлений не найден."})
                return
            response.raise_for_status()
            data = response.json()
        except Exception as e:
            self.result_signal.emit({"status": "error", "message": str(e) or "Нет связи с сервером"})
            return
        if not isinstance(data, dict):
            self.result_signal.emit({"status": "error", "message": "Некорректный ответ сервера"})
            return
        tag = str(data.get("tag_name") or "").strip()
        if tag.lower().startswith("v"):
            tag = tag[1:].strip()
        if not tag:
            self.result_signal.emit({"status": "error", "message": "Не удалось определить версию релиза"})
            return
        body = str(data.get("body") or "")
        html_url = str(data.get("html_url") or "")
        url = html_url
        assets = data.get("assets") or []
        if isinstance(assets, list):
            for asset in assets:
                if isinstance(asset, dict):
                    name = str(asset.get("name") or "")
                    download_url = asset.get("browser_download_url") or ""
                    if name.lower().endswith(".exe") and download_url:
                        url = str(download_url)
                        break
        if is_newer_version(tag, APP_VERSION):
            self.result_signal.emit({
                "status": "update",
                "version": tag,
                "body": body,
                "url": url,
                "html_url": html_url,
            })
        else:
            self.result_signal.emit({"status": "latest", "version": tag})


def store_banner_file(src):
    """Копирует выбранный баннер в папку данных приложения и возвращает путь к копии."""
    try:
        os.makedirs(BANNERS_DIR, exist_ok=True)
        ext = os.path.splitext(src)[1].lower() or ".png"
        dst = os.path.join(BANNERS_DIR, uuid.uuid4().hex + ext)
        shutil.copy2(src, dst)
        return dst
    except Exception:
        return src


def resolve_banner_path(cfg, version=""):
    mode = cfg.get("banner_mode", "common")
    if mode == "per_version":
        bp = cfg.get("banner_per_version", {})
        if isinstance(bp, dict) and version and bp.get(version):
            return bp[version]
        # fallback to last chosen
        if cfg.get("_last_banner"):
            return cfg["_last_banner"]
        return cfg.get("banner_common", "")
    return cfg.get("banner_common", "")


class SplashScreen(QSplashScreen):
    WIDTH = 360
    HEIGHT = 180
    RADIUS = 7

    def __init__(self, banner_pixmap=None, cfg=None):
        pix = QPixmap(self.WIDTH, self.HEIGHT)
        pix.fill(Qt.GlobalColor.transparent)
        super().__init__(pix)
        self.setWindowFlags(
            Qt.WindowType.SplashScreen
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.banner_pixmap = banner_pixmap
        self.cfg = cfg or {"theme": "dark"}
        self.light = False
        self.logo_pure_color = QColor("#ffffff")
        self.logo_mc_color = QColor("#4CAF50")
        self.text_color = QColor("#e1e1e1")
        self.progress_color = QColor("#4CAF50")
        self.status_text = "Инициализация..."
        self.progress_value = -1
        self.phase = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(16)
        self.apply_style(self.cfg)

    def apply_style(self, cfg):
        self.cfg = cfg or {"theme": "dark"}
        theme = self.cfg.get("theme", "dark")
        has_banner = self.banner_pixmap is not None and not self.banner_pixmap.isNull()
        self.light = (theme == "light") and not has_banner
        colors = get_style_colors(self.cfg)
        self.logo_pure_color = QColor(colors["logo_pure"])
        self.logo_mc_color = QColor(colors["logo_mc"])
        self.text_color = QColor(colors["text"])
        self.progress_color = QColor(colors["progress"])
        self.update()

    def set_status(self, text):
        self.status_text = text
        self.update()

    def set_progress(self, value):
        self.progress_value = int(value)
        self.update()

    def _animate(self):
        if self.progress_value < 0:
            self.phase += 0.014
            if self.phase > 1.0:
                self.phase -= 1.0
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)
        w, h = self.width(), self.height()

        # Карточка
        card = QRectF(1, 1, w - 2, h - 2)
        r = self.RADIUS
        card_path = QPainterPath()
        card_path.addRoundedRect(card, r, r)
        grad = QLinearGradient(0, 0, 0, h)
        if self.light:
            grad.setColorAt(0.0, QColor(250, 250, 250))
            grad.setColorAt(1.0, QColor(233, 233, 233))
            border_color = QColor(200, 200, 200)
            sub_color = QColor(100, 100, 100)
            bar_bg = QColor(208, 208, 208)
        else:
            grad.setColorAt(0.0, QColor(40, 40, 40))
            grad.setColorAt(1.0, QColor(22, 22, 22))
            border_color = QColor(72, 72, 72)
            sub_color = QColor(170, 170, 170)
            bar_bg = QColor(58, 58, 58)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(grad)
        painter.drawPath(card_path)

        # Фон-баннер (с тем же размытием и затемнением, что в главном окне)
        if self.banner_pixmap is not None and not self.banner_pixmap.isNull():
            painter.save()
            painter.setClipPath(card_path)
            painter.drawPixmap(0, 0, self.banner_pixmap)
            painter.restore()

        # Рамка карточки
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(border_color, 1))
        painter.drawPath(card_path)

        # Логотип PureMC
        logo_font = QFont("Arial Black", 28)
        logo_font.setBold(True)
        fm = QFontMetricsF(logo_font)
        part1, part2 = "Pure", "MC"
        w1 = fm.horizontalAdvance(part1)
        total = w1 + fm.horizontalAdvance(part2)
        x = (w - total) / 2.0
        baseline = 76.0
        painter.setFont(logo_font)
        painter.setPen(self.logo_pure_color)
        painter.drawText(QPointF(x, baseline), part1)
        painter.setPen(self.logo_mc_color)
        painter.drawText(QPointF(x + w1, baseline), part2)

        # Подзаголовок
        sub_font = QFont("Segoe UI", 8)
        painter.setFont(sub_font)
        painter.setPen(sub_color)
        painter.drawText(
            QRectF(0, 82, w, 16),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop,
            "Самый легкий лаунчер для Minecraft",
        )

        # Статус
        status_font = QFont("Segoe UI", 9)
        painter.setFont(status_font)
        painter.setPen(self.text_color)
        painter.drawText(
            QRectF(24, 108, w - 48, 20),
            Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter,
            self.status_text,
        )

        # Полоска загрузки
        bar = QRectF(28, h - 26, w - 56, 5)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(bar_bg)
        painter.drawRoundedRect(bar, 2.5, 2.5)
        if self.progress_value >= 0:
            pct = max(0.0, min(1.0, self.progress_value / 100.0))
            if pct > 0:
                fill = QRectF(bar.x(), bar.y(), max(5.0, bar.width() * pct), bar.height())
                painter.setBrush(self.progress_color)
                painter.drawRoundedRect(fill, 2.5, 2.5)
        else:
            seg_w = bar.width() * 0.32
            travel = bar.width() - seg_w
            t = 0.5 - 0.5 * math.cos(self.phase * 2.0 * math.pi)
            seg = QRectF(bar.x() + travel * t, bar.y(), seg_w, bar.height())
            painter.setBrush(self.progress_color)
            painter.drawRoundedRect(seg, 2.5, 2.5)
        painter.end()


class ErrorDialog(QDialog):
    def __init__(self, parent, message, tb):
        super().__init__(parent)
        self.setWindowTitle("Ошибка")
        self.resize(520, 360)
        lay = QVBoxLayout(self)
        lbl = QLabel(message)
        lbl.setWordWrap(True)
        lbl_font = lbl.font()
        lbl_font.setBold(True)
        lbl.setFont(lbl_font)
        lbl_pal = lbl.palette()
        lbl_pal.setColor(QPalette.ColorRole.WindowText, QColor("#ff6b6b"))
        lbl.setPalette(lbl_pal)
        lay.addWidget(lbl)
        self.text = QTextEdit()
        self.text.setPlainText(tb)
        self.text.setReadOnly(True)
        lay.addWidget(self.text, 1)
        btns = QHBoxLayout()
        copy = QPushButton("Скопировать ошибку")
        copy.clicked.connect(self.copy)
        close = QPushButton("Закрыть")
        close.clicked.connect(self.accept)
        btns.addWidget(copy)
        btns.addStretch()
        btns.addWidget(close)
        lay.addLayout(btns)

    def copy(self):
        QApplication.clipboard().setText(self.text.toPlainText())


def strip_arg(cmd, name, takes_value=False):
    """Удаляет из списка аргумент name (и его значение, если takes_value)."""
    result = []
    i = 0
    while i < len(cmd):
        item = cmd[i]
        if item == name:
            i += 2 if takes_value else 1
            continue
        if takes_value and str(item).startswith(name + "="):
            i += 1
            continue
        result.append(item)
        i += 1
    return result


def add_window_size_args(cmd, cfg):
    """Применяет настройки размера окна и полного экрана к команде запуска.

    minecraft-launcher-lib добавляет --width/--height только для старых версий
    (поле minecraftArguments), поэтому для новых версий (1.21+, 26.x и т.д.)
    аргументы выставляются здесь.
    """
    cmd = strip_arg(cmd, "--width", takes_value=True)
    cmd = strip_arg(cmd, "--height", takes_value=True)
    if cfg.get("fullscreen"):
        cmd = strip_arg(cmd, "--fullscreen")
        cmd = cmd + ["--fullscreen"]
        return cmd
    cmd = strip_arg(cmd, "--fullscreen")
    try:
        width = str(int(cfg.get("width", 854)))
    except (TypeError, ValueError):
        width = "854"
    try:
        height = str(int(cfg.get("height", 480)))
    except (TypeError, ValueError):
        height = "480"
    cmd = cmd + ["--width", width, "--height", height]
    return cmd


def update_options_txt(profile_dir, cfg):
    """Обновляет options.txt в папке профиля, чтобы игра не сбросила размер окна."""
    fullscreen = bool(cfg.get("fullscreen"))
    if fullscreen:
        override_w, override_h = 0, 0
    else:
        try:
            override_w = int(cfg.get("width", 854))
        except (TypeError, ValueError):
            override_w = 854
        try:
            override_h = int(cfg.get("height", 480))
        except (TypeError, ValueError):
            override_h = 480
    wanted = {
        "fullscreen": "true" if fullscreen else "false",
        "overrideWidth": str(override_w),
        "overrideHeight": str(override_h),
    }
    path = os.path.join(profile_dir, "options.txt")
    lines = []
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except Exception:
            lines = []
    new_lines = []
    found = set()
    for line in lines:
        key = line.split(":", 1)[0].strip() if ":" in line else ""
        if key in wanted:
            if key not in found:
                new_lines.append(f"{key}:{wanted[key]}")
                found.add(key)
            continue
        new_lines.append(line)
    for key, value in wanted.items():
        if key not in found:
            new_lines.append(f"{key}:{value}")
    try:
        os.makedirs(profile_dir, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(new_lines) + "\n")
    except Exception:
        pass


class LaunchWorker(QThread):
    status_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)
    max_signal = pyqtSignal(int)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str, str)

    def __init__(self, cfg, version, loader_name, account):
        super().__init__()
        self.cfg = cfg
        self.version = version
        self.loader_name = loader_name
        self.account = account

    def run(self):
        try:
            root_game_dir = os.path.abspath(self.cfg["game_dir"])
            os.makedirs(root_game_dir, exist_ok=True)
            profile_dir = get_profile_dir(self.cfg, self.version, self.loader_name)
            os.makedirs(profile_dir, exist_ok=True)
            game_dir = root_game_dir
            callback = {
                "setStatus": lambda s: self.status_signal.emit(str(s)),
                "setProgress": lambda p: self.progress_signal.emit(int(p)),
                "setMax": lambda m: self.max_signal.emit(int(m)),
            }
            self.status_signal.emit("Подготовка...")
            ram = int(self.cfg.get("ram_gb", 4))
            jvm_args = []
            # authlib-injector для Ely.by
            if self.account.get("type") == "ely":
                jar = os.path.join(root_game_dir, "authlib-injector.jar")
                if not os.path.exists(jar):
                    self.status_signal.emit("Скачивание authlib-injector...")
                    try:
                        r = requests.get(AUTHLIB_API, timeout=30)
                        r.raise_for_status()
                        data = r.json()
                        asset = None
                        for a in data.get("assets", []):
                            if a.get("name", "").endswith(".jar"):
                                asset = a
                                break
                        if asset:
                            rr = requests.get(asset["browser_download_url"], timeout=120, stream=True)
                            rr.raise_for_status()
                            with open(jar, "wb") as f:
                                for chunk in rr.iter_content(chunk_size=8192):
                                    if chunk:
                                        f.write(chunk)
                    except Exception as e:
                        raise RuntimeError(f"Не удалось скачать authlib-injector: {e}")
                jvm_args.append(f"-javaagent:{jar}=ely.by")

            loader_key = LOADER_KEYS.get(self.loader_name)
            if loader_key is None:
                # Vanilla: всегда устанавливаем/проверяем файлы
                self.status_signal.emit("Установка Minecraft...")
                install_minecraft_version(self.version, game_dir, callback=callback)
                version_id = self.version
            else:
                ml = get_mod_loader(loader_key)
                if not ml.is_minecraft_version_supported(self.version):
                    raise RuntimeError(f"Версия {self.version} не поддерживается загрузчиком {self.loader_name}")
                self.status_signal.emit(f"Установка {self.loader_name}...")
                version_id = ml.install(self.version, game_dir, callback=callback, loader_version=None)

            # Java
            options = {}
            options["username"] = self.account.get("username", "Player")
            options["uuid"] = self.account.get("uuid", str(uuid.uuid4()))
            options["token"] = self.account.get("accessToken", "0")
            options["gameDirectory"] = profile_dir
            if jvm_args:
                options["jvmArguments"] = jvm_args
            # RAM
            options["jvmArguments"] = options.get("jvmArguments", []) + [f"-Xmx{ram}G", f"-Xms{ram}G"]
            # resolution
            if self.cfg.get("fullscreen"):
                options["customResolution"] = False
            else:
                options["customResolution"] = True
                options["resolutionWidth"] = str(self.cfg.get("width", 854))
                options["resolutionHeight"] = str(self.cfg.get("height", 480))
            # java
            if self.cfg.get("java_mode") == "manual" and self.cfg.get("java_path"):
                options["executablePath"] = self.cfg["java_path"]
            else:
                info = get_version_runtime_information(version_id, game_dir)
                jvm_version = info["name"] if info else None
                if jvm_version:
                    if jvm_version not in get_installed_jvm_runtimes(game_dir):
                        self.status_signal.emit("Установка Java...")
                        install_jvm_runtime(jvm_version, game_dir, callback=callback)
                    exe = get_executable_path(jvm_version, game_dir)
                    if exe:
                        options["executablePath"] = exe
            options["launcherName"] = "PureMC"
            options["launcherVersion"] = "1.0"

            # refresh token for ely
            if self.account.get("type") == "ely":
                try:
                    r = requests.post(
                        ELY_REFRESH_URL,
                        json={
                            "accessToken": self.account.get("accessToken"),
                            "clientToken": self.account.get("clientToken"),
                            "requestUser": True,
                        },
                        timeout=30,
                    )
                    if r.status_code == 200:
                        j = r.json()
                        if "accessToken" in j:
                            self.account["accessToken"] = j["accessToken"]
                        if "selectedProfile" in j:
                            sp = j["selectedProfile"]
                            self.account["username"] = sp.get("name", self.account["username"])
                            self.account["uuid"] = sp.get("id", self.account["uuid"])
                        options["token"] = self.account["accessToken"]
                        options["username"] = self.account["username"]
                        options["uuid"] = self.account["uuid"]
                except Exception:
                    pass

            self.status_signal.emit("Запуск игры...")
            cmd = get_minecraft_command(version_id, root_game_dir, options)
            cmd = add_window_size_args(cmd, self.cfg)
            update_options_txt(profile_dir, self.cfg)
            subprocess.Popen(cmd, cwd=profile_dir)
            self.finished_signal.emit(version_id)
        except Exception as e:
            msg = str(e)
            if "WinError 193" in msg or "not a valid Win32 application" in msg:
                msg += "\n\nВозможно, выбранный файл Java повреждён или не является исполняемой программой Windows"
            self.error_signal.emit(msg, traceback.format_exc())


class AccountDialog(QDialog):
    def __init__(self, parent, cfg):
        super().__init__(parent)
        self.cfg = cfg
        self.setWindowTitle("Аккаунты")
        self.resize(420, 400)
        lay = QVBoxLayout(self)
        self.list = QListWidget()
        lay.addWidget(self.list, 1)
        form = QGridLayout()
        form.addWidget(QLabel("Тип:"), 0, 0)
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Офлайн", "Ely.by"])
        form.addWidget(self.type_combo, 0, 1)
        self.ely_account_btn = QPushButton("Личный кабинет Ely.by")
        self.ely_account_btn.clicked.connect(self.open_ely_account)
        form.addWidget(self.ely_account_btn, 0, 2)
        form.addWidget(QLabel("Логин/Ник:"), 1, 0)
        self.user_edit = QLineEdit()
        form.addWidget(self.user_edit, 1, 1)
        self.pass_label = QLabel("Пароль:")
        form.addWidget(self.pass_label, 2, 0)
        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addWidget(self.pass_edit, 2, 1)
        self.twofa_label = QLabel("Код 2FA (если есть):")
        form.addWidget(self.twofa_label, 3, 0)
        self.twofa_edit = QLineEdit()
        form.addWidget(self.twofa_edit, 3, 1)
        lay.addLayout(form)
        self.type_combo.currentIndexChanged.connect(self.update_type_fields)
        btns = QHBoxLayout()
        add = QPushButton("Добавить")
        add.clicked.connect(self.add_account)
        delb = QPushButton("Удалить")
        delb.clicked.connect(self.delete_account)
        close = QPushButton("Закрыть")
        close.clicked.connect(self.accept)
        btns.addWidget(add)
        btns.addWidget(delb)
        btns.addStretch()
        btns.addWidget(close)
        lay.addLayout(btns)
        self.update_type_fields()
        self.refresh_list()

    def update_type_fields(self, *_args):
        ely = self.type_combo.currentIndex() == 1
        for w in (
            self.pass_label,
            self.pass_edit,
            self.twofa_label,
            self.twofa_edit,
            self.ely_account_btn,
        ):
            w.setVisible(ely)
        self.adjustSize()

    def open_ely_account(self):
        url = "https://" + "account." + "ely." + "by"
        webbrowser.open(url)

    def refresh_list(self):
        self.list.clear()
        for acc in self.cfg.get("accounts", []):
            t = "Офлайн" if acc.get("type") == "offline" else "Ely.by"
            self.list.addItem(f"{acc.get('username')} ({t})")

    def add_account(self):
        typ = "offline" if self.type_combo.currentIndex() == 0 else "ely"
        username = self.user_edit.text().strip()
        if not username:
            QMessageBox.warning(self, "Ошибка", "Введите ник/логин")
            return
        if typ == "offline":
            acc = {
                "type": "offline",
                "username": username,
                "uuid": str(uuid.uuid4()),
                "accessToken": "0",
                "clientToken": str(uuid.uuid4()),
            }
            self.cfg.setdefault("accounts", []).append(acc)
            save_config(self.cfg)
            self.refresh_list()
            return
        # Ely
        password = self.pass_edit.text()
        twofa = self.twofa_edit.text().strip()
        client_token = str(uuid.uuid4())
        pwd = password if not twofa else f"{password}:{twofa}"
        try:
            r = requests.post(
                ELY_LOGIN_URL,
                data={
                    "username": username,
                    "password": pwd,
                    "clientToken": client_token,
                    "requestUser": True,
                },
                timeout=30,
            )
            r.raise_for_status()
            j = r.json()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось войти в Ely.by: {e}")
            return
        access = j.get("accessToken")
        ct = j.get("clientToken", client_token)
        profile = j.get("selectedProfile") or {}
        uname = profile.get("name", username)
        uid = profile.get("id", str(uuid.uuid4()))
        acc = {
            "type": "ely",
            "username": uname,
            "uuid": uid,
            "accessToken": access,
            "clientToken": ct,
        }
        self.cfg.setdefault("accounts", []).append(acc)
        save_config(self.cfg)
        self.refresh_list()


    def delete_account(self):
        idx = self.list.currentRow()
        if idx < 0:
            return
        accs = self.cfg.get("accounts", [])
        if 0 <= idx < len(accs):
            del accs[idx]
            if self.cfg.get("active_account", 0) >= len(accs):
                self.cfg["active_account"] = max(0, len(accs) - 1)
            save_config(self.cfg)
            self.refresh_list()


class CustomStyleDialog(QDialog):
    COLOR_ITEMS = [
        ("logo_pure", "Цвет первой части логотипа (Pure)"),
        ("logo_mc", "Цвет второй части логотипа и акцентов (MC)"),
        ("text", "Цвет основного текста и подписей"),
        ("progress", "Цвет полоски загрузки"),
        ("control_bg", "Цвет фона обычных кнопок и выпадающих списков"),
        ("control_text", "Цвет текста на кнопках"),
        ("launch_bg", "Цвет большой кнопки запуска игры"),
        ("launch_icon", "Цвет иконки треугольника Play"),
    ]

    def __init__(self, parent, cfg, on_apply=None):
        super().__init__(parent)
        self.cfg = cfg
        self.on_apply = on_apply
        self.setWindowTitle("Расширенная кастомизация")
        self.resize(600, 680)
        self.setModal(True)
        self.style = get_custom_style(cfg)
        self.swatches = {}
        self.reset_buttons = {}

        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        lay = QVBoxLayout(container)

        colors_title = QLabel("Цвета интерфейса:")
        colors_font = colors_title.font()
        colors_font.setBold(True)
        colors_title.setFont(colors_font)
        lay.addWidget(colors_title)

        grid = QGridLayout()
        grid.setHorizontalSpacing(6)
        grid.setVerticalSpacing(6)
        for row, (key, title) in enumerate(self.COLOR_ITEMS):
            lbl = QLabel(title)
            lbl.setWordWrap(True)
            grid.addWidget(lbl, row, 0)
            sw = QFrame()
            sw.setFixedSize(22, 22)
            sw.setFrameShape(QFrame.Shape.Box)
            sw.setLineWidth(1)
            sw.setAutoFillBackground(True)
            grid.addWidget(sw, row, 1, Qt.AlignmentFlag.AlignCenter)
            btn = QPushButton("Выбрать")
            btn.clicked.connect(lambda checked=False, k=key: self.choose_color(k))
            grid.addWidget(btn, row, 2)
            rst = QPushButton("Сброс")
            rst.clicked.connect(lambda checked=False, k=key: self.reset_color(k))
            grid.addWidget(rst, row, 3)
            self.swatches[key] = sw
            self.reset_buttons[key] = rst
        grid.setColumnStretch(0, 1)
        lay.addLayout(grid)

        shadows_title = QLabel("Настройка теней элементов при баннере")
        shadows_font = shadows_title.font()
        shadows_font.setBold(True)
        shadows_title.setFont(shadows_font)
        lay.addWidget(shadows_title)
        self.shadows_cb = QCheckBox("Включить тени за элементами")
        lay.addWidget(self.shadows_cb)

        def add_slider(label_text, minv, maxv, value, suffix):
            row = QHBoxLayout()
            row.addWidget(QLabel(label_text))
            slider = QSlider(Qt.Orientation.Horizontal)
            slider.setRange(minv, maxv)
            slider.setValue(value)
            val_lbl = QLabel(f"{value}{suffix}")
            val_lbl.setMinimumWidth(42)
            slider.valueChanged.connect(lambda v, l=val_lbl, suf=suffix: l.setText(f"{v}{suf}"))
            row.addWidget(slider, 1)
            row.addWidget(val_lbl)
            lay.addLayout(row)
            return slider

        self.blur_slider = add_slider("Радиус размытия тени:", 0, 40, int(self.style.get("shadow_blur", 20) or 0), " px")
        self.offset_slider = add_slider("Смещение тени по вертикали:", 0, 15, int(self.style.get("shadow_offset_y", 4) or 0), " px")
        self.opacity_slider = add_slider("Прозрачность / интенсивность тени:", 0, 100, int(self.style.get("shadow_opacity", 40) or 0), "%")

        shadow_color_row = QHBoxLayout()
        shadow_color_row.addWidget(QLabel("Цвет тени:"))
        shadow_color_row.addStretch()
        self.shadow_swatch = QFrame()
        self.shadow_swatch.setFixedSize(22, 22)
        self.shadow_swatch.setFrameShape(QFrame.Shape.Box)
        self.shadow_swatch.setLineWidth(1)
        self.shadow_swatch.setAutoFillBackground(True)
        shadow_color_row.addWidget(self.shadow_swatch)
        shadow_pick = QPushButton("Выбрать")
        shadow_pick.clicked.connect(self.choose_shadow_color)
        shadow_color_row.addWidget(shadow_pick)
        shadow_reset = QPushButton("Сброс")
        shadow_reset.clicked.connect(self.reset_shadow_color)
        shadow_color_row.addWidget(shadow_reset)
        lay.addLayout(shadow_color_row)
        lay.addStretch()

        scroll.setWidget(container)
        outer.addWidget(scroll, 1)

        btns = QHBoxLayout()
        reset_all = QPushButton("Сбросить по умолчанию")
        reset_all.clicked.connect(self.reset_all)
        ok_btn = QPushButton("ОК")
        ok_btn.clicked.connect(self.save)
        cancel_btn = QPushButton("Отмена")
        cancel_btn.clicked.connect(self.reject)
        apply_btn = QPushButton("Применить")
        apply_btn.clicked.connect(self.apply_changes)
        btns.addWidget(reset_all)
        btns.addStretch()
        btns.addWidget(ok_btn)
        btns.addWidget(cancel_btn)
        btns.addWidget(apply_btn)
        outer.addLayout(btns)

        self.refresh_widgets()

    def refresh_widgets(self):
        defaults = get_style_colors(self.cfg)
        for key, _title in self.COLOR_ITEMS:
            value = self.style.get(key)
            color = value if isinstance(value, str) and value else defaults.get(key, "#ffffff")
            sw = self.swatches.get(key)
            if sw is not None:
                sw_pal = sw.palette()
                sw_pal.setColor(QPalette.ColorRole.Window, QColor(color))
                sw_pal.setColor(QPalette.ColorRole.WindowText, QColor("#808080"))
                sw.setPalette(sw_pal)
            rst = self.reset_buttons.get(key)
            if rst is not None:
                rst.setEnabled(value is not None)
        self.shadows_cb.setChecked(bool(self.style.get("shadows_enabled", True)))
        self.blur_slider.setValue(max(0, min(40, int(self.style.get("shadow_blur", 20) or 0))))
        self.offset_slider.setValue(max(0, min(15, int(self.style.get("shadow_offset_y", 4) or 0))))
        self.opacity_slider.setValue(max(0, min(100, int(self.style.get("shadow_opacity", 40) or 0))))
        sc = self.style.get("shadow_color") or "#000000"
        if not QColor(sc).isValid():
            sc = "#000000"
        shadow_pal = self.shadow_swatch.palette()
        shadow_pal.setColor(QPalette.ColorRole.Window, QColor(sc))
        shadow_pal.setColor(QPalette.ColorRole.WindowText, QColor("#808080"))
        self.shadow_swatch.setPalette(shadow_pal)

    def choose_color(self, key):
        defaults = get_style_colors(self.cfg)
        current = self.style.get(key) or defaults.get(key, "#ffffff")
        color = QColorDialog.getColor(QColor(current), self, "Выберите цвет")
        if color.isValid():
            self.style[key] = color.name()
            self.refresh_widgets()

    def reset_color(self, key):
        self.style[key] = None
        self.refresh_widgets()

    def choose_shadow_color(self):
        current = self.style.get("shadow_color") or "#000000"
        color = QColorDialog.getColor(QColor(current), self, "Выберите цвет тени")
        if color.isValid():
            self.style["shadow_color"] = color.name()
            self.refresh_widgets()

    def reset_shadow_color(self):
        self.style["shadow_color"] = "#000000"
        self.refresh_widgets()

    def _apply(self):
        self.cfg["custom_style"] = dict(self.style)
        save_config(self.cfg)
        if callable(self.on_apply):
            self.on_apply()

    def apply_changes(self):
        self.style["shadows_enabled"] = bool(self.shadows_cb.isChecked())
        self.style["shadow_blur"] = int(self.blur_slider.value())
        self.style["shadow_offset_y"] = int(self.offset_slider.value())
        self.style["shadow_opacity"] = int(self.opacity_slider.value())
        self._apply()

    def reset_all(self):
        self.style = dict(DEFAULT_CUSTOM_STYLE)
        self.refresh_widgets()
        self._apply()

    def save(self):
        self.apply_changes()
        self.accept()


class UpdateDialog(QDialog):
    def __init__(self, parent, cfg, version, body, url):
        super().__init__(parent)
        self.cfg = cfg
        self.version = version
        self.url = url or ""
        self.setWindowTitle("Обновление PureMC")
        self.resize(520, 400)
        self.setModal(True)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 18, 18, 18)
        lay.setSpacing(10)
        header = QLabel(f"Доступно обновление PureMC {version}")
        header_font = header.font()
        header_font.setBold(True)
        header_font.setPointSize(14)
        header.setFont(header_font)
        header.setWordWrap(True)
        lay.addWidget(header)
        current = QLabel(f"Текущая версия: {APP_VERSION}")
        lay.addWidget(current)
        lay.addWidget(QLabel("Описание изменений:"))
        self.body_edit = QTextEdit()
        self.body_edit.setReadOnly(True)
        self.body_edit.setPlainText(body.strip() if body and body.strip() else "Описание изменений не указано.")
        lay.addWidget(self.body_edit, 1)
        btns = QHBoxLayout()
        btns.setSpacing(10)
        self.skip_btn = QPushButton("Пропустить эту версию")
        self.skip_btn.clicked.connect(self.skip_version)
        self.later_btn = QPushButton("Напомнить позже")
        self.later_btn.clicked.connect(self.reject)
        self.download_btn = QPushButton("Скачать обновление")
        self.download_btn.setDefault(True)
        dl_pal = self.download_btn.palette()
        dl_pal.setColor(QPalette.ColorRole.Button, QColor("#4CAF50"))
        dl_pal.setColor(QPalette.ColorRole.ButtonText, QColor("#ffffff"))
        self.download_btn.setPalette(dl_pal)
        self.download_btn.clicked.connect(self.download_update)
        btns.addWidget(self.skip_btn)
        btns.addStretch()
        btns.addWidget(self.later_btn)
        btns.addWidget(self.download_btn)
        lay.addLayout(btns)

    def download_update(self):
        if self.url:
            webbrowser.open(self.url)
        self.accept()

    def skip_version(self):
        self.cfg["ignored_update_version"] = self.version
        save_config(self.cfg)
        self.accept()


def show_update_result(parent, cfg, result, manual=False):
    status = result.get("status")
    if status == "update":
        version = str(result.get("version") or "")
        ignored = str(cfg.get("ignored_update_version") or "")
        if not manual and ignored and compare_versions(version, ignored) == 0:
            return
        dlg = UpdateDialog(parent, cfg, version, str(result.get("body") or ""), str(result.get("url") or ""))
        dlg.exec()
    elif status == "latest":
        if manual:
            QMessageBox.information(parent, "Проверка обновлений", "У вас установлена последняя версия PureMC")
    elif status == "error":
        if manual:
            QMessageBox.warning(
                parent,
                "Проверка обновлений",
                "Не удалось проверить обновления: нет связи с сервером. Проверьте подключение к интернету и попробуйте снова.",
            )


class SettingsDialog(QDialog):
    def __init__(self, parent, cfg):
        super().__init__(parent)
        self.cfg = cfg
        self._update_checker = None
        self.setWindowTitle("Настройки")
        self.resize(585, 628)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        lay = QVBoxLayout(container)
        # Game dir
        lay.addWidget(QLabel("Папка игры:"))
        row = QHBoxLayout()
        self.dir_edit = QLineEdit(cfg.get("game_dir", ""))
        row.addWidget(self.dir_edit, 1)
        browse = QPushButton("Обзор...")
        browse.clicked.connect(self.browse_dir)
        row.addWidget(browse)
        openb = QPushButton("Открыть папку")
        openb.clicked.connect(self.open_dir)
        row.addWidget(openb)
        open_profile = QPushButton("Открыть папку текущей версии")
        open_profile.clicked.connect(self.open_profile_dir)
        row.addWidget(open_profile)
        lay.addLayout(row)
        self.isolate_cb = QCheckBox("Отдельная папка для каждой версии")
        self.isolate_cb.setChecked(bool(cfg.get("isolate_profiles", True)))
        lay.addWidget(self.isolate_cb)
        # RAM
        lay.addWidget(QLabel("Оперативная память (ГБ):"))
        ram_row = QHBoxLayout()
        self.ram_slider = QSlider(Qt.Orientation.Horizontal)
        self.ram_slider.setMinimum(1)
        self.ram_slider.setMaximum(16)
        self.ram_slider.setValue(int(cfg.get("ram_gb", 4)))
        self.ram_label = QLabel(str(self.ram_slider.value()))
        self.ram_slider.valueChanged.connect(lambda v: self.ram_label.setText(str(v)))
        ram_row.addWidget(self.ram_slider, 1)
        ram_row.addWidget(self.ram_label)
        lay.addLayout(ram_row)
        # Resolution
        self.fullscreen_cb = QCheckBox("Полноэкранный режим")
        self.fullscreen_cb.setChecked(bool(cfg.get("fullscreen", False)))
        lay.addWidget(self.fullscreen_cb)
        res_row = QHBoxLayout()
        res_row.addWidget(QLabel("Ширина:"))
        self.w_edit = QLineEdit(str(cfg.get("width", 854)))
        res_row.addWidget(self.w_edit)
        res_row.addWidget(QLabel("Высота:"))
        self.h_edit = QLineEdit(str(cfg.get("height", 480)))
        res_row.addWidget(self.h_edit)
        lay.addLayout(res_row)
        # Java
        lay.addWidget(QLabel("Настройка Java:"))
        self.auto_radio = QRadioButton("Автоматически")
        self.manual_radio = QRadioButton("Вручную (путь к java.exe)")
        if cfg.get("java_mode", "auto") == "manual":
            self.manual_radio.setChecked(True)
        else:
            self.auto_radio.setChecked(True)
        lay.addWidget(self.auto_radio)
        lay.addWidget(self.manual_radio)
        java_row = QHBoxLayout()
        self.java_edit = QLineEdit(cfg.get("java_path", ""))
        java_row.addWidget(self.java_edit, 1)
        jbrowse = QPushButton("Обзор...")
        jbrowse.clicked.connect(self.browse_java)
        java_row.addWidget(jbrowse)
        lay.addLayout(java_row)
        # Appearance
        lay.addWidget(QLabel("Тема:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Темная", "Светлая"])
        self.theme_combo.setCurrentIndex(0 if cfg.get("theme", "dark") == "dark" else 1)
        lay.addWidget(self.theme_combo)
        self.custom_style_btn = QPushButton("Расширенная кастомизация...")
        self.custom_style_btn.clicked.connect(self.open_custom_style)
        lay.addWidget(self.custom_style_btn)
        lay.addWidget(QLabel("Режим баннера:"))
        self.banner_mode_combo = QComboBox()
        self.banner_mode_combo.addItems(["Общий", "Для каждой версии"])
        self.banner_mode_combo.setCurrentIndex(0 if cfg.get("banner_mode", "common") == "common" else 1)
        lay.addWidget(self.banner_mode_combo)
        self.banner_version_label = QLabel("Версия):")
        lay.addWidget(self.banner_version_label)
        self.banner_version_combo = QComboBox()
        try:
            for i in range(parent.version_combo.count()):
                self.banner_version_combo.addItem(parent.version_combo.itemText(i))
        except Exception:
            pass
        lay.addWidget(self.banner_version_combo)
        self._update_banner_version_visibility()
        self.banner_mode_combo.currentIndexChanged.connect(self._update_banner_version_visibility)
        self.splash_banner_cb = QCheckBox("Использовать для загрузки")
        self.splash_banner_cb.setChecked(bool(cfg.get("splash_use_banner", True)))
        lay.addWidget(self.splash_banner_cb)
        b_row = QHBoxLayout()
        bchoose = QPushButton("Выбрать баннер")
        bchoose.clicked.connect(self.choose_banner)
        breset = QPushButton("Сбросить баннер")
        breset.clicked.connect(self.reset_banner)
        b_row.addWidget(bchoose)
        b_row.addWidget(breset)
        lay.addLayout(b_row)
        lay.addWidget(QLabel("Размытие фона (0-30):"))
        blur_row = QHBoxLayout()
        self.blur_slider = QSlider(Qt.Orientation.Horizontal)
        self.blur_slider.setMinimum(0)
        self.blur_slider.setMaximum(30)
        self.blur_slider.setValue(int(cfg.get("blur", 10)))
        self.blur_label = QLabel(str(self.blur_slider.value()))
        self.blur_slider.valueChanged.connect(lambda v: self.blur_label.setText(str(v)))
        blur_row.addWidget(self.blur_slider, 1)
        blur_row.addWidget(self.blur_label)
        lay.addLayout(blur_row)
        lay.addWidget(QLabel("Затемнение фона (0-90%):"))
        dark_row = QHBoxLayout()
        self.darken_slider = QSlider(Qt.Orientation.Horizontal)
        self.darken_slider.setMinimum(0)
        self.darken_slider.setMaximum(90)
        self.darken_slider.setValue(int(cfg.get("darken", 40)))
        self.darken_label = QLabel(str(self.darken_slider.value()))
        self.darken_slider.valueChanged.connect(lambda v: self.darken_label.setText(str(v)))
        dark_row.addWidget(self.darken_slider, 1)
        dark_row.addWidget(self.darken_label)
        lay.addLayout(dark_row)
        # links
        lay.addWidget(QLabel("Соцсети:"))
        lrow = QHBoxLayout()
        for name, url in [("Discord", DISCORD_URL), ("YouTube", YOUTUBE_URL), ("GitHub", GITHUB_URL), ("Сайт", TIKTOK_URL)]:
            btn = QPushButton(name)
            btn.clicked.connect(lambda checked, u=url: QDesktopServices.openUrl(QUrl(u)))
            lrow.addWidget(btn)
        lay.addLayout(lrow)
        # updates
        lay.addWidget(QLabel("Обновления:"))
        self.check_updates_cb = QCheckBox("Проверять обновления при запуске")
        self.check_updates_cb.setChecked(bool(cfg.get("check_updates", True)))
        lay.addWidget(self.check_updates_cb)
        upd_row = QHBoxLayout()
        self.version_label = QLabel(f"Версия лаунчера: {APP_VERSION}")
        upd_row.addWidget(self.version_label)
        upd_row.addStretch()
        self.check_updates_btn = QPushButton("Проверить обновления")
        self.check_updates_btn.clicked.connect(self.check_updates_manual)
        upd_row.addWidget(self.check_updates_btn)
        lay.addLayout(upd_row)
        lay.addStretch()
        scroll.setWidget(container)
        main_lay = QVBoxLayout(self)
        main_lay.addWidget(scroll)
        btns = QHBoxLayout()
        reset = QPushButton("Сбросить")
        reset.clicked.connect(self.reset_defaults)
        ok = QPushButton("ОК")
        ok.clicked.connect(self.save)
        cancel = QPushButton("Отмена")
        cancel.clicked.connect(self.reject)
        apply = QPushButton("Применить")
        apply.clicked.connect(self.apply_changes)
        btns.addWidget(reset)
        btns.addStretch()
        btns.addWidget(ok)
        btns.addWidget(cancel)
        btns.addWidget(apply)
        main_lay.addLayout(btns)

    def browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Выберите папку игры", self.dir_edit.text())
        if d:
            self.dir_edit.setText(d)

    def open_dir(self):
        d = self.dir_edit.text()
        if os.path.exists(d):
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def open_profile_dir(self):
        ver = ""
        loader = "Vanilla"
        try:
            ver = self.parent().version_combo.currentText()
            loader = self.parent().loader_combo.currentText()
        except Exception:
            pass
        d = get_profile_dir(self.cfg, ver, loader)
        os.makedirs(d, exist_ok=True)
        if os.path.exists(d):
            QDesktopServices.openUrl(QUrl.fromLocalFile(d))

    def browse_java(self):
        f, _ = QFileDialog.getOpenFileName(self, "Выберите java.exe", "", "Executable (*.exe)")
        if f:
            self.java_edit.setText(f)

    def choose_banner(self):
        f, _ = QFileDialog.getOpenFileName(self, "Выберите изображение", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if not f:
            return
        f = store_banner_file(f)
        mode = "common" if self.banner_mode_combo.currentIndex() == 0 else "per_version"
        if mode == "common":
            self.cfg["banner_common"] = f
        else:
            self.cfg.setdefault("banner_per_version", {})
            ver = self.banner_version_combo.currentText()
            if ver:
                self.cfg["banner_per_version"][ver] = f
        save_config(self.cfg)

    def reset_banner(self):
        mode = "common" if self.banner_mode_combo.currentIndex() == 0 else "per_version"
        if mode == "common":
            self.cfg["banner_common"] = ""
        else:
            ver = self.banner_version_combo.currentText()
            if ver and isinstance(self.cfg.get("banner_per_version"), dict):
                self.cfg["banner_per_version"].pop(ver, None)
        save_config(self.cfg)

    def _update_banner_version_visibility(self):
        per = (self.banner_mode_combo.currentIndex() == 1)
        self.banner_version_combo.setVisible(per)
        self.banner_version_label.setVisible(per)

    def open_custom_style(self):
        win = self.parent()
        on_apply = win.apply_theme if (win is not None and hasattr(win, "apply_theme")) else None
        dlg = CustomStyleDialog(self, self.cfg, on_apply=on_apply)
        dlg.exec()

    def check_updates_manual(self):
        if self._update_checker is not None and self._update_checker.isRunning():
            return
        self.check_updates_btn.setEnabled(False)
        self._update_checker = UpdateChecker()
        self._update_checker.result_signal.connect(self.on_update_check_result)
        self._update_checker.finished.connect(lambda: self.check_updates_btn.setEnabled(True))
        self._update_checker.start()

    def on_update_check_result(self, result):
        show_update_result(self, self.cfg, result, manual=True)

    def apply_changes(self):
        self.cfg["game_dir"] = self.dir_edit.text().strip() or self.cfg["game_dir"]
        self.cfg["isolate_profiles"] = bool(self.isolate_cb.isChecked())
        self.cfg["ram_gb"] = int(self.ram_slider.value())
        self.cfg["fullscreen"] = bool(self.fullscreen_cb.isChecked())
        try:
            self.cfg["width"] = int(self.w_edit.text())
        except Exception:
            pass
        try:
            self.cfg["height"] = int(self.h_edit.text())
        except Exception:
            pass
        self.cfg["java_mode"] = "manual" if self.manual_radio.isChecked() else "auto"
        self.cfg["java_path"] = self.java_edit.text().strip()
        self.cfg["theme"] = "dark" if self.theme_combo.currentIndex() == 0 else "light"
        self.cfg["banner_mode"] = "common" if self.banner_mode_combo.currentIndex() == 0 else "per_version"
        self.cfg["splash_use_banner"] = bool(self.splash_banner_cb.isChecked())
        self.cfg["blur"] = int(self.blur_slider.value())
        self.cfg["darken"] = int(self.darken_slider.value())
        self.cfg["check_updates"] = bool(self.check_updates_cb.isChecked())
        save_config(self.cfg)
        win = self.parent()
        if win is not None and hasattr(win, "apply_theme"):
            win.apply_theme()
        if win is not None and hasattr(win, "update_banner"):
            win.update_banner()

    def reset_defaults(self):
        try:
            default_dir = get_minecraft_directory()
        except Exception:
            default_dir = os.path.join(os.path.expanduser("~"), ".minecraft")
        self.dir_edit.setText(default_dir)
        self.isolate_cb.setChecked(bool(DEFAULT_CONFIG["isolate_profiles"]))
        self.ram_slider.setValue(int(DEFAULT_CONFIG["ram_gb"]))
        self.fullscreen_cb.setChecked(bool(DEFAULT_CONFIG["fullscreen"]))
        self.w_edit.setText(str(DEFAULT_CONFIG["width"]))
        self.h_edit.setText(str(DEFAULT_CONFIG["height"]))
        if DEFAULT_CONFIG["java_mode"] == "manual":
            self.manual_radio.setChecked(True)
        else:
            self.auto_radio.setChecked(True)
        self.java_edit.setText(DEFAULT_CONFIG["java_path"])
        self.theme_combo.setCurrentIndex(0 if DEFAULT_CONFIG["theme"] == "dark" else 1)
        self.banner_mode_combo.setCurrentIndex(0 if DEFAULT_CONFIG["banner_mode"] == "common" else 1)
        self.splash_banner_cb.setChecked(bool(DEFAULT_CONFIG["splash_use_banner"]))
        self.blur_slider.setValue(int(DEFAULT_CONFIG["blur"]))
        self.darken_slider.setValue(int(DEFAULT_CONFIG["darken"]))
        self.check_updates_cb.setChecked(bool(DEFAULT_CONFIG["check_updates"]))
        self.apply_changes()

    def save(self):
        self.apply_changes()
        self.accept()


class BackgroundWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.banner_pixmap = None

    def set_banner_pixmap(self, pm):
        self.banner_pixmap = pm
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        if self.banner_pixmap is not None and not self.banner_pixmap.isNull():
            painter.drawPixmap(0, 0, self.banner_pixmap)
        else:
            painter.fillRect(self.rect(), self.palette().color(QPalette.ColorRole.Window))


class MainWindow(QMainWindow):
    def __init__(self, cfg, launch_args=None, versions=None, splash=None):
        super().__init__()
        self.cfg = cfg
        self.launch_args = launch_args or {}
        self.splash = splash
        self.worker = None
        self.update_checker = None
        self._manual_update_check = False
        self._banner_key = None
        self.shadow_widgets = []
        self.setWindowTitle("PureMC")
        self.bg = BackgroundWidget()
        self.setCentralWidget(self.bg)
        self.build_ui()
        self.load_versions(versions or [])
        self.apply_theme()
        self.refresh_accounts_ui()
        self.update_banner()
        self.adjustSize()
        if self.cfg.get("check_updates", True):
            QTimer.singleShot(100, self.check_updates_auto)
        # auto launch
        if self.launch_args.get("launch"):
            ver = self.launch_args.get("version") or self.version_combo.currentText()
            loader = self.launch_args.get("loader") or self.loader_combo.currentText()
            QTimer.singleShot(300, lambda: self.start_launch(ver, loader))

    def build_ui(self):
        root = QVBoxLayout(self.bg)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        # Top bar
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        top.setSpacing(10)
        self.logo_label = QLabel()
        logo = self.logo_label
        logo.setText("<span style='color:#ffffff'>Pure</span><span style='color:#4CAF50'>MC</span>")
        font = QFont()
        font.setFamily("Arial Black")
        font.setPointSize(26)
        font.setBold(True)
        logo.setFont(font)
        self._shadow(logo)
        top.addWidget(logo)
        top.addStretch()
        right_top = QVBoxLayout()
        right_top.setContentsMargins(0, 0, 0, 0)
        right_top.setSpacing(10)
        self.account_combo = QComboBox()
        self.account_combo.setMinimumWidth(180)
        self.account_combo.currentIndexChanged.connect(self.on_account_switch)
        self._shadow(self.account_combo)
        right_top.addWidget(self.account_combo)
        self.account_btn = QPushButton("Аккаунт")
        self.account_btn.clicked.connect(self.open_accounts)
        self._shadow(self.account_btn)
        right_top.addWidget(self.account_btn)
        top.addLayout(right_top)
        root.addLayout(top)

        # Middle
        self.status_label = QLabel(__import__("random").choice(["Привет!", "Время копать алмазы!", "Добро пожаловать!"]))
        self._shadow(self.status_label)
        root.addWidget(self.status_label)
        self.progress = QProgressBar()
        self.progress.setValue(0)
        self._shadow(self.progress)
        root.addWidget(self.progress)

        # Bottom
        bottom = QHBoxLayout()
        bottom.setContentsMargins(0, 0, 0, 0)
        bottom.setSpacing(10)
        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(10)
        # row0
        v_box = QHBoxLayout()
        v_box.setContentsMargins(0, 0, 0, 0)
        v_box.setSpacing(10)
        v_box.addWidget(QLabel("Версия"))
        self.version_combo = QComboBox()
        self.version_combo.currentIndexChanged.connect(lambda: self.update_banner())
        v_box.addWidget(self.version_combo, 1)
        grid.addLayout(v_box, 0, 0)
        l_box = QHBoxLayout()
        l_box.setContentsMargins(0, 0, 0, 0)
        l_box.setSpacing(10)
        l_box.addWidget(QLabel("Загрузчик модов"))
        self.loader_combo = QComboBox()
        self.loader_combo.addItems(list(LOADER_KEYS.keys()))
        l_box.addWidget(self.loader_combo, 1)
        grid.addLayout(l_box, 0, 1)
        # shortcut + discord
        sc_box = QHBoxLayout()
        sc_box.setContentsMargins(0, 0, 0, 0)
        sc_box.setSpacing(10)
        self.shortcut_btn = QPushButton("Ярлык")
        self.shortcut_btn.clicked.connect(self.create_shortcut)
        self._shadow(self.shortcut_btn)
        sc_box.addWidget(self.shortcut_btn)
        self.discord_btn = QPushButton()
        if os.path.exists(DISCORD_SVG):
            icon = QIcon(DISCORD_SVG)
            self.discord_btn.setIcon(icon)
            self.discord_base_pixmap = icon.pixmap(24, 24)
        else:
            self.discord_btn.setText("D")
            self.discord_base_pixmap = None
        self.discord_btn.setFixedSize(32, 32)
        self.discord_btn.clicked.connect(lambda: QDesktopServices.openUrl(QUrl(DISCORD_URL)))
        self._shadow(self.discord_btn)
        sc_box.addWidget(self.discord_btn)
        grid.addLayout(sc_box, 0, 2)
        # row1
        install_lay = QHBoxLayout()
        install_lay.setContentsMargins(0, 0, 0, 0)
        install_lay.setSpacing(10)
        install_lay.addWidget(QLabel("Установить:"))
        self.install_mod_btn = QPushButton("Мод")
        self.install_mod_btn.clicked.connect(self.install_mod)
        self._shadow(self.install_mod_btn)
        install_lay.addWidget(self.install_mod_btn)
        self.install_tex_btn = QPushButton("Текстуры")
        self.install_tex_btn.clicked.connect(self.install_textures)
        self._shadow(self.install_tex_btn)
        install_lay.addWidget(self.install_tex_btn)
        self.install_shader_btn = QPushButton("Шейдер")
        self.install_shader_btn.clicked.connect(self.install_shaders)
        self._shadow(self.install_shader_btn)
        install_lay.addWidget(self.install_shader_btn)
        grid.addLayout(install_lay, 1, 0, 1, 2)
        self.settings_btn = QPushButton("Настройки")
        self.settings_btn.clicked.connect(self.open_settings)
        self._shadow(self.settings_btn)
        grid.addWidget(self.settings_btn, 1, 2, 1, 1)
        bottom.addLayout(grid, 3)
        # launch button
        self.launch_btn = QPushButton("\u25B6")
        self.launch_btn.setObjectName("launchButton")
        self.launch_btn.setFont(QFont("Arial", 32, QFont.Weight.Bold))
        self.launch_btn.setMinimumHeight(80)
        self.launch_btn.clicked.connect(self.on_launch_clicked)
        self._shadow(self.launch_btn)
        bottom.addWidget(self.launch_btn, 1)
        root.addLayout(bottom)

    def apply_theme(self):
        app = QApplication.instance()
        app.setStyle("Fusion")
        self.apply_custom_theme()

    def apply_custom_theme(self):
        colors = get_style_colors(self.cfg)
        dark = self.cfg.get("theme", "dark") == "dark"
        app = QApplication.instance()
        if app is None:
            return
        app.setStyle("Fusion")
        pal = make_control_palette(dark, colors)
        app.setPalette(pal)

        if hasattr(self, "logo_label"):
            self.logo_label.setText(
                f"<span style='color:{colors['logo_pure']}'>Pure</span>"
                f"<span style='color:{colors['logo_mc']}'>MC</span>"
            )

        control_palette = make_control_palette(dark, colors)
        for w in (
            self.account_btn,
            self.shortcut_btn,
            self.discord_btn,
            self.install_mod_btn,
            self.install_tex_btn,
            self.install_shader_btn,
            self.settings_btn,
        ):
            w.setPalette(control_palette)
        for combo in (self.account_combo, self.version_combo, self.loader_combo):
            combo.setPalette(control_palette)
            view = combo.view()
            if view is not None:
                view.setPalette(control_palette)
        self.progress.setPalette(make_progress_palette(dark, colors))
        self.launch_btn.setPalette(
            make_control_palette(
                dark,
                colors,
                bg=colors["launch_bg"],
                text=colors["launch_icon"],
            )
        )
        self.apply_shadows()
        self.update_discord_icon(dark)
        if self.splash is not None:
            try:
                self.splash.apply_style(self.cfg)
            except Exception:
                pass

    def has_active_banner(self):
        pm = getattr(self.bg, "banner_pixmap", None)
        return pm is not None and not pm.isNull()

    def apply_shadows(self):
        style = get_custom_style(self.cfg)
        user_enabled = bool(style.get("shadows_enabled", True))
        enabled = user_enabled and self.has_active_banner()
        try:
            blur = int(style.get("shadow_blur", 20))
        except Exception:
            blur = 20
        try:
            offset_y = int(style.get("shadow_offset_y", 4))
        except Exception:
            offset_y = 4
        try:
            opacity = int(style.get("shadow_opacity", 40))
        except Exception:
            opacity = 40
        blur = max(0, min(40, blur))
        offset_y = max(0, min(15, offset_y))
        opacity = max(0, min(100, opacity))
        color = QColor(style.get("shadow_color") or "#000000")
        if not color.isValid():
            color = QColor("#000000")
        color.setAlpha(int(round(opacity * 255 / 100)))
        for w in self.shadow_widgets:
            if not enabled:
                if w.graphicsEffect() is not None:
                    w.setGraphicsEffect(None)
                continue
            eff = w.graphicsEffect()
            if not isinstance(eff, QGraphicsDropShadowEffect):
                eff = QGraphicsDropShadowEffect()
                w.setGraphicsEffect(eff)
            eff.setBlurRadius(blur)
            eff.setOffset(0, offset_y)
            eff.setColor(color)

    def load_versions(self, vlist=None):
        self.version_combo.blockSignals(True)
        self.version_combo.clear()
        releases = []
        seen = set()
        for v in vlist or []:
            if isinstance(v, str):
                vid, vtype = v, "release"
            elif isinstance(v, dict):
                vid = str(v.get("id", ""))
                vtype = str(v.get("type", "release"))
            else:
                continue
            if vid and vtype == "release" and vid not in seen:
                seen.add(vid)
                releases.append(vid)
        self.version_combo.addItems(releases)
        launch_ver = self.launch_args.get("version") or ""
        if launch_ver and launch_ver not in releases:
            self.version_combo.insertItem(0, launch_ver)
            releases.insert(0, launch_ver)
        sel = self.cfg.get("selected_version", "")
        if launch_ver and self.launch_args.get("launch"):
            self.version_combo.setCurrentText(launch_ver)
        elif sel and sel in releases:
            self.version_combo.setCurrentText(sel)
        elif releases:
            self.version_combo.setCurrentIndex(0)
        # loader
        if self.cfg.get("selected_loader") in LOADER_KEYS:
            self.loader_combo.setCurrentText(self.cfg["selected_loader"])
        elif self.launch_args.get("loader") in LOADER_KEYS:
            self.loader_combo.setCurrentText(self.launch_args["loader"])
        self.version_combo.blockSignals(False)

    def apply_versions(self, vlist):
        self.load_versions(vlist)
        self.update_banner()

    def refresh_accounts_ui(self):
        self.account_combo.blockSignals(True)
        self.account_combo.clear()
        accs = self.cfg.get("accounts", [])
        for acc in accs:
            self.account_combo.addItem(acc.get("username", "Игрок"))
        idx = int(self.cfg.get("active_account", 0))
        if accs:
            idx = max(0, min(idx, len(accs) - 1))
            self.account_combo.setCurrentIndex(idx)
        self.account_combo.blockSignals(False)

    def on_account_switch(self, idx):
        if idx >= 0:
            self.cfg["active_account"] = idx
            save_config(self.cfg)

    def get_active_account(self):
        accs = self.cfg.get("accounts", [])
        idx = int(self.cfg.get("active_account", 0))
        if not accs:
            # create default offline
            acc = {"type": "offline", "username": "Player", "uuid": str(uuid.uuid4()), "accessToken": "0", "clientToken": str(uuid.uuid4())}
            accs.append(acc)
            self.cfg["accounts"] = accs
            self.cfg["active_account"] = 0
            save_config(self.cfg)
            self.refresh_accounts_ui()
            return acc
        idx = max(0, min(idx, len(accs) - 1))
        return accs[idx]

    def open_accounts(self):
        dlg = AccountDialog(self, self.cfg)
        dlg.exec()
        save_config(self.cfg)
        self.refresh_accounts_ui()
        self.apply_theme()

    def open_settings(self):
        dlg = SettingsDialog(self, self.cfg)
        if dlg.exec():
            save_config(self.cfg)
            self.apply_theme()
            self.update_banner()

    def update_discord_icon(self, dark):
        if getattr(self, "discord_base_pixmap", None) is None:
            return
        pm = self.discord_base_pixmap
        if dark:
            img = pm.toImage()
            for y in range(img.height()):
                for x in range(img.width()):
                    c = img.pixelColor(x, y)
                    if c.alpha() > 0:
                        img.setPixelColor(x, y, QColor(255 - c.red(), 255 - c.green(), 255 - c.blue(), c.alpha()))
            pm = QPixmap.fromImage(img)
        self.discord_btn.setIcon(QIcon(pm))

    def get_banner_path(self):
        return resolve_banner_path(self.cfg, self.version_combo.currentText())

    def _shadow(self, widget):
        self.shadow_widgets.append(widget)

    def update_banner(self):
        path = self.get_banner_path()
        blur = int(self.cfg.get("blur", 10))
        darken = int(self.cfg.get("darken", 40))
        size = self.size()
        key = (path, size.width(), size.height(), blur, darken)
        if key == self._banner_key:
            return
        self._banner_key = key
        pm = process_banner(path, (size.width(), size.height()), blur, darken)
        self.bg.set_banner_pixmap(pm)
        self.apply_shadows()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._banner_key = None
        self.update_banner()

    def check_updates_auto(self):
        if not self.cfg.get("check_updates", True):
            return
        self.check_updates(manual=False)

    def check_updates(self, manual=False):
        if not manual and not self.cfg.get("check_updates", True):
            return
        if self.update_checker is not None and self.update_checker.isRunning():
            if manual:
                QMessageBox.information(self, "Проверка обновлений", "Проверка обновлений уже выполняется.")
            return
        self._manual_update_check = bool(manual)
        self.update_checker = UpdateChecker(self)
        self.update_checker.result_signal.connect(self.on_update_result)
        self.update_checker.start()

    def on_update_result(self, result):
        show_update_result(self, self.cfg, result, manual=self._manual_update_check)

    def on_launch_clicked(self):
        ver = self.version_combo.currentText()
        loader = self.loader_combo.currentText()
        self.cfg["selected_version"] = ver
        self.cfg["selected_loader"] = loader
        save_config(self.cfg)
        self.start_launch(ver, loader)

    def start_launch(self, version, loader):
        account = self.get_active_account()
        self.launch_btn.setEnabled(False)
        self.progress.setValue(0)
        self.status_label.setText("Подготовка...")
        self.worker = LaunchWorker(self.cfg, version, loader, account)
        self.worker.status_signal.connect(self.status_label.setText)
        self.worker.progress_signal.connect(self.progress.setValue)
        self.worker.max_signal.connect(self.progress.setMaximum)
        self.worker.finished_signal.connect(self.on_launch_finished)
        self.worker.error_signal.connect(self.on_launch_error)
        self.worker.start()

    def on_launch_finished(self, version_id):
        self.launch_btn.setEnabled(True)
        self.status_label.setText("Игра запущена")
        # update account tokens from worker? worker.account mutated; save
        # find and update
        accs = self.cfg.get("accounts", [])
        wacc = self.worker.account if self.worker else None
        if wacc:
            idx = int(self.cfg.get("active_account", 0))
            if 0 <= idx < len(accs):
                accs[idx].update({k: wacc[k] for k in ("accessToken", "username", "uuid") if k in wacc})
                save_config(self.cfg)
        self.worker = None

    def on_launch_error(self, msg, tb):
        self.launch_btn.setEnabled(True)
        self.status_label.setText("Ошибка")
        dlg = ErrorDialog(self, msg, tb)
        dlg.exec()

    def install_mod(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Выберите моды", "", "Jar files (*.jar)")
        if not files:
            return
        game_dir = os.path.abspath(self.cfg["game_dir"])
        profile_dir = get_profile_dir(self.cfg, self.version_combo.currentText(), self.loader_combo.currentText())
        os.makedirs(profile_dir, exist_ok=True)
        mods_dir = os.path.join(profile_dir, "mods")
        os.makedirs(mods_dir, exist_ok=True)
        versions_dir = os.path.join(game_dir, "versions")
        os.makedirs(versions_dir, exist_ok=True)
        for f in files:
            is_mod = False
            try:
                with zipfile.ZipFile(f) as z:
                    names = z.namelist()
                    if any(n == "fabric.mod.json" or n.endswith("fabric.mod.json") for n in names):
                        is_mod = True
                    if any("META-INF/mods.toml" in n for n in names):
                        is_mod = True
                    if any(n.endswith("mcmod.info") for n in names):
                        is_mod = True
            except Exception:
                is_mod = False
            if is_mod:
                shutil.copy2(f, os.path.join(mods_dir, os.path.basename(f)))
            else:
                stem = Path(f).stem
                target = os.path.join(versions_dir, stem)
                os.makedirs(target, exist_ok=True)
                shutil.copy2(f, os.path.join(target, os.path.basename(f)))
        QMessageBox.information(self, "Готово", "Установка завершена")

    def install_textures(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Выберите текстуры", "", "Zip files (*.zip)")
        if not files:
            return
        game_dir = os.path.abspath(self.cfg["game_dir"])
        profile_dir = get_profile_dir(self.cfg, self.version_combo.currentText(), self.loader_combo.currentText())
        os.makedirs(profile_dir, exist_ok=True)
        rp = os.path.join(profile_dir, "resourcepacks")
        os.makedirs(rp, exist_ok=True)
        for f in files:
            shutil.copy2(f, os.path.join(rp, os.path.basename(f)))
        QMessageBox.information(self, "Готово", "Текстуры установлены")

    def install_shaders(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Выберите шейдеры", "", "Zip files (*.zip)")
        if not files:
            return
        profile_dir = get_profile_dir(self.cfg, self.version_combo.currentText(), self.loader_combo.currentText())
        os.makedirs(profile_dir, exist_ok=True)
        sp = os.path.join(profile_dir, "shaderpacks")
        os.makedirs(sp, exist_ok=True)
        for f in files:
            shutil.copy2(f, os.path.join(sp, os.path.basename(f)))
        self.status_label.setText("Шейдер установлен")

    def create_shortcut(self):
        ver = self.version_combo.currentText()
        loader = self.loader_combo.currentText()
        name = f"PureMC - {ver} ({loader})"
        desktop = os.path.join(os.path.expanduser("~"), "Desktop")
        os.makedirs(desktop, exist_ok=True)
        lnk = os.path.join(desktop, name + ".lnk")
        frozen = bool(getattr(sys, "frozen", False))
        if frozen:
            # Собранный exe запускается напрямую, без python.exe и без пути к скрипту.
            py = os.path.abspath(sys.executable)
            args = f'--launch --version "{ver}" --loader "{loader}"'
            work_dir = os.path.dirname(py)
        else:
            py = sys.executable
            args = f'"{os.path.abspath(__file__)}" --launch --version "{ver}" --loader "{loader}"'
            work_dir = SCRIPT_DIR
        ps = (
            f'$ws = New-Object -ComObject WScript.Shell; '
            f'$sc = $ws.CreateShortcut("{lnk}"); '
            f'$sc.TargetPath = "{py}"; '
            f'$sc.Arguments = \'{args}\'; '
            f'$sc.WorkingDirectory = "{work_dir}"; '
            f'$sc.Save()'
        )
        try:
            subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)
            QMessageBox.information(self, "Готово", f"Ярлык создан: {name}")
        except Exception as e:
            # fallback bat
            bat = os.path.join(desktop, name + ".bat")
            with open(bat, "w", encoding="utf-8") as f:
                f.write(f'@echo off\ncd /d "{work_dir}"\n"{py}" {args}\n')
            QMessageBox.information(self, "Готово", f"Создан bat-файл: {name}")


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--launch", action="store_true")
    p.add_argument("--version", type=str, default="")
    p.add_argument("--loader", type=str, default="Vanilla")
    return p.parse_args()


class StartupController(QObject):
    def __init__(self, app, cfg, launch_args, splash):
        super().__init__()
        self.app = app
        self.cfg = cfg
        self.launch_args = launch_args
        self.splash = splash
        self.win = None
        self.loader = None
        self.done = False
        self.timeout_timer = QTimer(self)
        self.timeout_timer.setSingleShot(True)
        self.timeout_timer.timeout.connect(self.on_versions_timeout)

    def start(self):
        self.splash.set_status("Загрузка списка версий...")
        self.loader = VersionLoader()
        self.loader.loaded_signal.connect(self.on_versions_loaded)
        self.loader.failed_signal.connect(self.on_versions_failed)
        self.timeout_timer.start(VERSIONS_TIMEOUT_MS)
        self.loader.start()

    def fallback_versions(self):
        cache = load_versions_cache()
        if cache:
            return cache
        return get_local_versions(self.cfg)

    def show_main(self, vlist):
        if self.done:
            return
        self.done = True
        self.timeout_timer.stop()
        self.splash.set_status("Подготовка интерфейса...")
        self.splash.set_progress(100)
        self.app.processEvents()
        self.win = MainWindow(self.cfg, self.launch_args, vlist, self.splash)
        self.win.show()
        self.splash.finish(self.win)

    @pyqtSlot(list)
    def on_versions_loaded(self, vlist):
        if vlist:
            save_versions_cache(vlist)
        if self.done:
            if self.win is not None and vlist:
                self.win.apply_versions(vlist)
            return
        if vlist:
            self.show_main(vlist)
        else:
            self.show_main(self.fallback_versions())

    @pyqtSlot(str)
    def on_versions_failed(self, _err):
        if not self.done:
            self.splash.set_status("Сервер недоступен, загрузка из кэша...")
            self.show_main(self.fallback_versions())

    @pyqtSlot()
    def on_versions_timeout(self):
        if not self.done:
            self.splash.set_status("Сервер не отвечает, загрузка из кэша...")
            self.show_main(self.fallback_versions())

    @pyqtSlot()
    def on_quit(self):
        if self.loader is not None and self.loader.isRunning():
            self.loader.terminate()
            self.loader.wait(1000)


def main():
    args = parse_args()
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    icon_path = APP_ICON
    if not os.path.exists(icon_path):
        icon_path = resource_path("icon.png")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    cfg = load_config()
    # ensure game dir
    if not cfg.get("game_dir"):
        cfg["game_dir"] = get_minecraft_directory()

    splash_pixmap = None
    if bool(cfg.get("splash_use_banner", True)):
        banner_path = resolve_banner_path(cfg, cfg.get("selected_version", ""))
        if banner_path and os.path.exists(banner_path):
            splash_pixmap = process_banner(
                banner_path,
                (SplashScreen.WIDTH, SplashScreen.HEIGHT),
                int(cfg.get("blur", 10)),
                int(cfg.get("darken", 40)),
            )
    splash = SplashScreen(splash_pixmap, cfg)
    splash.show()
    app.processEvents()

    launch_args = {"launch": args.launch, "version": args.version, "loader": args.loader}
    controller = StartupController(app, cfg, launch_args, splash)
    app.aboutToQuit.connect(controller.on_quit)
    controller.start()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()

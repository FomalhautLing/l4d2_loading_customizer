"""
- Windows: %TEMP%\\LoadingCustomizer\\
- macOS:   ~/Library/Caches/LoadingCustomizer/
- Linux:   $XDG_CACHE_HOME/LoadingCustomizer/ 或 ~/.cache/LoadingCustomizer/
"""

import tempfile
from pathlib import Path

APP_DIR_NAME = "LoadingCustomizer"

APP_DIR = Path(tempfile.gettempdir()) / APP_DIR_NAME
LOG_PATH = APP_DIR / "loading_customizer.log"
CONFIG_PATH = APP_DIR / "loading_customizer.ini"


def ensure_app_dir() -> Path:
    """确保目录存在；返回 APP_DIR，方便链式使用。"""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    return APP_DIR

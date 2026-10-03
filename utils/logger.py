"""Loading Customizer —— 日志初始化。"""

import logging

from defs.paths import LOG_PATH, ensure_app_dir

LOGGER = logging.getLogger("LoadingCustomizer")


def init_logger() -> None:
    if LOGGER.handlers:
        return
    LOGGER.setLevel(logging.DEBUG)
    try:
        ensure_app_dir()
        fh = logging.FileHandler(LOG_PATH, encoding="utf-8", mode="a")
        fh.setFormatter(logging.Formatter(
            "%(asctime)s [%(levelname)s] %(message)s"
        ))
        LOGGER.addHandler(fh)
    except Exception:
        # 目录不可写等情况静默降级，不影响主流程
        pass


init_logger()
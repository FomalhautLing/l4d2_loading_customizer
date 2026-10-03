"""Loading Customizer —— 通用工具函数。

包含：
- 工具链查找（vtex.exe / vpk.exe）与游戏目录解析
- 游戏运行状态检测
- 图片读取 / 裁切 / 保存
- addoninfo.txt 版本号维护
- VPK 打包
"""

import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from defs.constants import VERSION_FMT
from defs.templates import ADDONINFO_TEMPLATE
from utils.logger import LOGGER


# ==================== 工具链定位 ====================

def find_tool_path(game_dir: Path, tool_name: str) -> Path | None:
    candidates = [
        game_dir / "bin" / f"{tool_name}.exe",
        game_dir.parent / "bin" / f"{tool_name}.exe",
    ]
    for p in candidates:
        if p.exists() and p.is_file():
            return p
    for bin_dir in game_dir.rglob("bin"):
        p = bin_dir / f"{tool_name}.exe"
        if p.exists():
            return p
    return None


def resolve_game_dir(raw_path: str) -> Path | None:
    if not raw_path:
        return None
    p = Path(raw_path)
    if not p.exists():
        return None
    if (p / "gameinfo.txt").exists():
        return p
    if (p / "left4dead2" / "gameinfo.txt").exists():
        return p / "left4dead2"
    return None


def is_game_running() -> bool:
    """检测 Left 4 Dead 2 是否正在运行（仅 Windows 实现）"""
    if not sys.platform.startswith("win"):
        return False
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "IMAGENAME eq left4dead2.exe", "/NH"],
            capture_output=True, text=True, timeout=5,
            encoding="utf-8", errors="replace",
        )
        return "left4dead2.exe" in (result.stdout or "").lower()
    except Exception as e:
        LOGGER.debug(f"is_game_running failed: {e}")
        return False


# ==================== 图片处理 ====================

def load_image_pil(path: str):
    """打开图片并转为 RGBA。使用 with 确保文件句柄及时释放。"""
    from PIL import Image
    with Image.open(path) as im:
        return im.convert("RGBA")


def resize_and_crop(img, target_w: int, target_h: int):
    from PIL import Image
    w, h = img.size
    scale = max(target_w / w, target_h / h)
    new_w, new_h = int(w * scale), int(h * scale)
    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return img.crop((left, top, left + target_w, top + target_h))


def save_tga(img, path: str) -> None:
    img.save(path, format="TGA")


# ==================== 杂项 ====================

def short_error(exc: BaseException) -> str:
    """取异常信息的第一行，避免把完整 traceback 甩给用户。"""
    text = str(exc).strip()
    if not text:
        return exc.__class__.__name__
    return text.split("\n", 1)[0]


# ==================== addoninfo.txt 版本号维护 ====================

_ADDONVERSION_RE = re.compile(r'(addonversion\s+)"[^"]*"')


def apply_addonversion(ai_path: Path, version: str, fallback_title: str = "") -> None:
    """
    就地更新 addoninfo.txt 的 addonversion。
    - 文件存在且有 addonversion 行 -> 只替换该行的引号内内容
    - 文件存在但缺 addonversion 行 -> 在第一个 { 后插入一行
    - 文件不存在或结构异常       -> 用模板整体重写
    """
    if ai_path.exists():
        try:
            text = ai_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""

        if text and _ADDONVERSION_RE.search(text):
            new_text = _ADDONVERSION_RE.sub(
                lambda m: f'{m.group(1)}"{version}"', text, count=1
            )
            ai_path.write_text(new_text, encoding="utf-8")
            return

        if text:
            idx = text.find("{")
            if idx != -1:
                new_text = (
                        text[:idx + 1]
                        + f'\n\taddonversion\t\t"{version}"'
                        + text[idx + 1:]
                )
                ai_path.write_text(new_text, encoding="utf-8")
                return

    # 落到这里：文件不存在 / 空 / 结构异常，整体重写
    ai_path.write_text(
        ADDONINFO_TEMPLATE.format(
            version=version,
            title=fallback_title or ai_path.parent.name,
            description="自定义加载界面。",
        ),
        encoding="utf-8",
    )


# ==================== VPK 打包 ====================

def pack_vpk(vpk_exe: Path, source_dir: Path, vpk_name: str, addons_dir: Path) -> Path:
    """把 source_dir 的内容作为 VPK 根打包，安装到 addons_dir，返回目标路径"""
    work_root = Path(tempfile.mkdtemp(prefix="loading_customizer_vpk_"))
    try:
        pack_root = work_root / vpk_name
        pack_root.mkdir(parents=True, exist_ok=True)

        for item in source_dir.iterdir():
            dst = pack_root / item.name
            if item.is_dir():
                shutil.copytree(item, dst)
            else:
                shutil.copy2(item, dst)

        # 打包时间作为版本号：更新将被打包的那一份 addoninfo.txt
        version = datetime.now().strftime(VERSION_FMT)
        apply_addonversion(
            pack_root / "addoninfo.txt", version, fallback_title=vpk_name
        )
        # 同步刷新源目录里的 addoninfo.txt（若存在），使其与 VPK 内保持一致
        src_ai = source_dir / "addoninfo.txt"
        if src_ai.exists():
            apply_addonversion(src_ai, version, fallback_title=vpk_name)

        cmd = [str(vpk_exe), str(pack_root)]
        LOGGER.info(f"pack_vpk: {' '.join(cmd)}")
        result = subprocess.run(
            cmd, capture_output=True, text=True,
            timeout=300, encoding="utf-8", errors="replace",
        )

        vpk_output = pack_root.parent / f"{vpk_name}.vpk"
        if not vpk_output.exists():
            LOGGER.error(
                f"pack_vpk failed. stdout={result.stdout!r} stderr={result.stderr!r}"
            )
            raise RuntimeError(
                f"VPK 打包失败，未生成 {vpk_output.name}\n"
                f"命令：{' '.join(cmd)}\n"
                f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
            )

        addons_dir.mkdir(parents=True, exist_ok=True)
        target = addons_dir / f"{vpk_name}.vpk"
        if target.exists():
            try:
                target.unlink()
            except OSError:
                pass
        shutil.copy2(vpk_output, target)
        LOGGER.info(f"pack_vpk installed: {target}")
        return target
    finally:
        shutil.rmtree(work_root, ignore_errors=True)

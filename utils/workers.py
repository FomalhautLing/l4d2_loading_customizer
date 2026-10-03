"""Loading Customizer —— 后台工作线程。"""

import os
import shutil
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, Signal

from defs.constants import (
    ADDON_IMG_SIZE, CAMPAIGN_I18N_KEYS, VERSION_FMT,
    STANDARD_W, STANDARD_H,
    WIDESCREEN_W, WIDESCREEN_H
)
from defs.i18n import tr
from defs.templates import *
from utils.common import (
    find_tool_path, load_image_pil,
    pack_vpk, resize_and_crop, short_error, save_tga,
)
from utils.logger import LOGGER, LOG_PATH


class GenerateWorker(QThread):
    progress = Signal(int, str)
    # 注意：不要命名为 finished，避免覆盖 QThread.finished 内置信号
    result_ready = Signal(bool, str)

    def __init__(self, game_dir, campaigns, safehouse_image, default_image,
                 vpk_name, output_dir, make_widescreen=True,
                 auto_pack=False, addons_dir="", addon_image=""):
        super().__init__()
        self.game_dir = Path(game_dir)
        self.campaigns = campaigns
        self.safehouse_image = safehouse_image
        self.default_image = default_image
        self.addon_image = addon_image
        self.vpk_name = vpk_name
        self.output_dir = output_dir
        self.make_widescreen = make_widescreen
        self.auto_pack = auto_pack
        self.addons_dir = addons_dir

        self.vtex_exe = find_tool_path(self.game_dir, "vtex")
        self.vpk_exe = find_tool_path(self.game_dir, "vpk")

    def run(self):
        try:
            self._run()
        except Exception as e:
            LOGGER.exception("GenerateWorker crashed")
            self.result_ready.emit(
                False,
                tr("result.error_title", err=short_error(e))
                + "\n\n" + tr("result.error_log") + f"\n{LOG_PATH}"
            )

    def _run(self):
        if not self.vtex_exe:
            raise RuntimeError(tr("msg.vtex_not_found"))
        if self.auto_pack and not self.vpk_exe:
            raise RuntimeError(tr("msg.vpk_not_found"))

        work_root = Path(tempfile.mkdtemp(prefix="loading_customizer_"))
        try:
            self._do_work(work_root)
        finally:
            shutil.rmtree(work_root, ignore_errors=True)

    # ---------- 实际业务逻辑 ----------

    def _do_work(self, work_root: Path):
        materialsrc = work_root / "materialsrc"
        materials_out = work_root / "materials"

        LOGGER.info("=== 开始生成 ===")
        LOGGER.info(f"game_dir={self.game_dir}")
        LOGGER.info(f"campaigns={list(self.campaigns.keys())}")
        LOGGER.info(f"safehouse={self.safehouse_image!r}")
        LOGGER.info(f"default={self.default_image!r}")
        LOGGER.info(f"addon_image={self.addon_image!r}")

        # ---- 构建任务列表 ----
        tasks = []
        for internal, img_path in self.campaigns.items():
            tasks.append(("campaign", internal, img_path))
        if self.safehouse_image:
            tasks.append(("safehouse", None, self.safehouse_image))
        if self.default_image:
            tasks.append(("default", None, self.default_image))

        total = len(tasks)
        max_workers = max(1, min(os.cpu_count() or 4, 8, total or 1))

        def process_task(task):
            kind, internal, img_path = task
            if kind == "campaign":
                base_name = f"loadingscreen_{internal}"
                rel_dir = "vgui"
                mode = "standard"
            elif kind == "safehouse":
                base_name = "loading_background"
                rel_dir = "vgui/common"
                mode = "wide"
            else:  # default
                base_name = "loadingscreen_default"
                rel_dir = "vgui"
                mode = "square"

            try:
                img = load_image_pil(img_path)
            except Exception as e:
                raise RuntimeError(
                    tr("error.image_read",
                       name=Path(img_path).name,
                       err=short_error(e))
                )
            count = self._process_image(
                img, rel_dir, base_name, materialsrc, materials_out, mode=mode,
            )
            return count

        # ---- 并行执行 ----
        done_count = 0
        generated_count = 0
        errors = []
        done_lock = threading.Lock()

        if total > 0:
            self.progress.emit(
                5, tr("progress.begin", n=total, workers=max_workers)
            )

            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {executor.submit(process_task, t): t for t in tasks}
                for fut in as_completed(futures):
                    task = futures[fut]
                    kind, internal, _ = task
                    if kind == "campaign":
                        display = tr(CAMPAIGN_I18N_KEYS.get(internal, internal))
                    elif kind == "safehouse":
                        display = tr("task.safehouse")
                    else:
                        display = tr("task.default")
                    try:
                        count = fut.result()
                        generated_count += count
                        with done_lock:
                            done_count += 1
                            pct = 5 + int(done_count / total * 70)
                        self.progress.emit(
                            pct,
                            tr("progress.task_done",
                               done=done_count, total=total, name=display),
                        )
                    except Exception as e:
                        errors.append(f"· {display}：{short_error(e)}")
                        LOGGER.warning(f"task failed: {display}: {e}")
                        with done_lock:
                            done_count += 1
                            pct = 5 + int(done_count / total * 70)
                        self.progress.emit(
                            pct,
                            tr("progress.task_fail",
                               done=done_count, total=total, name=display),
                        )

        if errors:
            raise RuntimeError(
                tr("error.tasks_failed_header") + "\n\n"
                + "\n".join(errors)
                + "\n\n" + tr("result.error_log") + f"\n{LOG_PATH}"
            )

        # ---- 生成 Mod 头图 ----
        addon_img_generated = False
        addon_img_error = ""
        if self.addon_image:
            try:
                self.progress.emit(76, tr("progress.addon_image"))
                img = load_image_pil(self.addon_image).convert("RGB")
                thumb = resize_and_crop(img, ADDON_IMG_SIZE, ADDON_IMG_SIZE)
                thumb.save(work_root / "addonimage.jpg", format="JPEG", quality=92)
                addon_img_generated = True
            except Exception as e:
                addon_img_error = short_error(e)
                LOGGER.warning(f"addon image failed: {e}")
                self.progress.emit(
                    77, tr("progress.addon_image_fail", err=addon_img_error)
                )

        # ---- 生成 .res ----
        res_generated = False
        if self.safehouse_image:
            self.progress.emit(72, tr("progress.res"))
            res_dir = work_root / "resource" / "ui"
            res_dir.mkdir(parents=True, exist_ok=True)
            (res_dir / "transitionstatssurvivor.res").write_text(
                RES_CONTENT, encoding="utf-8"
            )
            res_generated = True

        # ---- 生成 addoninfo.txt ----
        self.progress.emit(74, tr("progress.addoninfo"))
        title = self.vpk_name
        description = "Generated with Loading Customizer."
        version = datetime.now().strftime(VERSION_FMT)
        (work_root / "addoninfo.txt").write_text(
            ADDONINFO_TEMPLATE.format(
                version=version, title=title, description=description
            ),
            encoding="utf-8"
        )

        # ---- 备份到输出目录 ----
        if self.output_dir:
            self.progress.emit(78, tr("progress.copy_sources"))
            out = Path(self.output_dir)
            out.mkdir(parents=True, exist_ok=True)
            for top_name in ("materials", "resource"):
                top = work_root / top_name
                if not top.exists():
                    continue
                for f in top.rglob("*"):
                    if f.is_file():
                        rel = f.relative_to(work_root)
                        target = out / rel
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(f, target)
            ai = work_root / "addoninfo.txt"
            if ai.exists():
                shutil.copy2(ai, out / "addoninfo.txt")

            addon_img = work_root / "addonimage.jpg"
            if addon_img.exists():
                shutil.copy2(addon_img, out / "addonimage.jpg")

        # ---- 打包 VPK ----
        vpk_installed = ""
        if self.auto_pack:
            self.progress.emit(88, tr("progress.pack_vpk"))
            pack_root = work_root / "vpk_pack" / self.vpk_name
            pack_root.mkdir(parents=True, exist_ok=True)
            shutil.copytree(materials_out, pack_root / "materials")
            res_src = work_root / "resource"
            if res_src.exists():
                shutil.copytree(res_src, pack_root / "resource")
            ai_src = work_root / "addoninfo.txt"
            if ai_src.exists():
                shutil.copy2(ai_src, pack_root / "addoninfo.txt")

            addon_img_src = work_root / "addonimage.jpg"
            if addon_img_src.exists():
                shutil.copy2(addon_img_src, pack_root / "addonimage.jpg")

            cmd = [str(self.vpk_exe), str(pack_root)]
            LOGGER.info(f"vpk: {' '.join(cmd)}")
            result = subprocess.run(
                cmd, capture_output=True, text=True,
                timeout=300, encoding="utf-8", errors="replace",
            )
            vpk_output = pack_root.parent / f"{self.vpk_name}.vpk"
            if not vpk_output.exists():
                LOGGER.error(
                    f"vpk failed. stdout={result.stdout!r} stderr={result.stderr!r}"
                )
                raise RuntimeError(
                    tr("error.vpk_pack_failed", name=vpk_output.name) + "\n"
                    + tr("error.command") + ' '.join(cmd) + "\n"
                    + tr("error.stdout") + f"\n{result.stdout}\n"
                    + tr("error.stderr") + f"\n{result.stderr}\n\n"
                    + tr("result.error_log") + f"\n{LOG_PATH}"
                )
            addons = Path(self.addons_dir)
            addons.mkdir(parents=True, exist_ok=True)
            target = addons / f"{self.vpk_name}.vpk"
            if target.exists():
                try:
                    target.unlink()
                except OSError:
                    pass
            shutil.copy2(vpk_output, target)
            vpk_installed = str(target)

        self.progress.emit(100, tr("status.done"))

        # ---- 汇总结果 ----
        parts = []
        if self.campaigns:
            parts.append(tr("result.summary_campaigns", n=len(self.campaigns)))
        if self.safehouse_image:
            parts.append(tr("result.summary_safehouse"))
        if self.default_image:
            parts.append(tr("result.summary_default"))
        summary = "、".join(parts) if parts else tr("result.summary_none")

        msg = tr("result.success") + "\n\n"
        msg += tr("result.summary_content", summary=summary) + "\n"
        msg += tr("result.summary_files", n=generated_count) + "\n\n"
        msg += tr("result.addoninfo_line", version=version) + "\n"
        if res_generated:
            msg += tr("result.res_line") + "\n"
        if addon_img_generated:
            msg += tr("result.addon_image_line") + "\n"
        elif addon_img_error:
            msg += tr("result.addon_image_fail_line", err=addon_img_error) + "\n"
        if self.output_dir:
            msg += "\n" + tr("result.output_dir_line") + f"\n{self.output_dir}\n"
        if vpk_installed:
            msg += "\n" + tr("result.vpk_installed_line") + f"\n{vpk_installed}"

        LOGGER.info(f"=== 生成完成：{summary} ===")
        self.result_ready.emit(True, msg)

    def _process_image(self, img, rel_dir: str, base_name: str,
                       materialsrc: Path, materials_out: Path,
                       mode: str = "standard") -> int:
        """
        mode:
          - "standard": 1024×1024 标准版 + （可选）2048×1024 的 _widescreen
                        （用于战役加载图，宽屏由任务文件声明绑定）
          - "square"  : 仅 1024×1024
                        （用于 loadingscreen_default，游戏只读取此尺寸）
          - "wide"    : 仅 2048×1024，命名为 base_name（无 _widescreen 后缀）
                        （用于安全屋背景 loading_background）
        """
        src_dir = materialsrc / rel_dir
        out_dir = materials_out / rel_dir
        src_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        rel_win = rel_dir.replace("/", "\\")
        count = 0

        # ---- wide：只生成一份宽屏，命名为 base_name ----
        if mode == "wide":
            img_wide = resize_and_crop(img, WIDESCREEN_W, WIDESCREEN_H)
            tga = src_dir / f"{base_name}.tga"
            save_tga(img_wide, str(tga))
            self._run_vtex(tga, src_dir, out_dir)

            tex_path = f"{rel_win}\\{base_name}"
            (out_dir / f"{base_name}.vmt").write_text(
                VMT_TEMPLATE.format(tex_path=tex_path), encoding="utf-8"
            )
            return 2

        # ---- standard / square：都先生成 1024 标准版 ----
        img_sq = resize_and_crop(img, STANDARD_W, STANDARD_H)
        tga = src_dir / f"{base_name}.tga"
        save_tga(img_sq, str(tga))
        self._run_vtex(tga, src_dir, out_dir)

        tex_path = f"{rel_win}\\{base_name}"
        (out_dir / f"{base_name}.vmt").write_text(
            VMT_TEMPLATE.format(tex_path=tex_path), encoding="utf-8"
        )
        count += 2

        # ---- square：到此为止，不再生成 _widescreen ----
        if mode == "square":
            return count

        # ---- standard：可选宽屏版 ----
        if self.make_widescreen:
            # The Sacrifice 的宽屏版命名特殊：去掉 _standard 和 _widescreen 后缀
            if base_name == "loadingscreen_the_sacrifice_standard":
                wide_base = "loadingscreen_the_sacrifice"
            else:
                wide_base = f"{base_name}_widescreen"

            img_wide = resize_and_crop(img, WIDESCREEN_W, WIDESCREEN_H)
            tga_w = src_dir / f"{wide_base}.tga"
            save_tga(img_wide, str(tga_w))
            self._run_vtex(tga_w, src_dir, out_dir)

            tex_path_w = f"{rel_win}\\{wide_base}"
            (out_dir / f"{wide_base}.vmt").write_text(
                VMT_TEMPLATE.format(tex_path=tex_path_w), encoding="utf-8"
            )
            count += 2

        return count

    def _run_vtex(self, tga_path: Path, materialsrc_dir: Path, output_dir: Path):
        cmd = [
            str(self.vtex_exe),
            "-quiet", "-nopause", "-mkdir",
            "-outdir", str(output_dir),
            tga_path.name,
        ]
        env = os.environ.copy()
        env["VProject"] = str(self.game_dir)

        result = subprocess.run(
            cmd, cwd=str(materialsrc_dir), env=env,
            capture_output=True, text=True, timeout=120,
            encoding="utf-8", errors="replace",
        )
        expected = output_dir / f"{tga_path.stem}.vtf"
        if not expected.exists():
            LOGGER.error(
                f"vtex failed for {tga_path.name}. "
                f"stdout={result.stdout!r} stderr={result.stderr!r}"
            )
            raise RuntimeError(
                tr("error.vtex_failed", name=expected.name) + "\n"
                + tr("error.stdout") + f"\n{result.stdout}\n"
                + tr("error.stderr") + f"\n{result.stderr}"
            )

        # ★ 新增：清理 vtex 附带生成的 .pwl.vtf（主机平台用的，PC 无用）
        pwl = output_dir / f"{tga_path.stem}.pwl.vtf"
        if pwl.exists():
            try:
                pwl.unlink()
                LOGGER.debug(f"removed console-only file: {pwl.name}")
            except OSError as e:
                LOGGER.debug(f"failed to remove {pwl.name}: {e}")


class PackWorker(QThread):
    result_ready = Signal(bool, str)

    def __init__(self, vpk_exe, source_dir, vpk_name, addons_dir):
        super().__init__()
        self.vpk_exe = Path(vpk_exe)
        self.source_dir = Path(source_dir)
        self.vpk_name = vpk_name
        self.addons_dir = Path(addons_dir)

    def run(self):
        try:
            target = pack_vpk(
                self.vpk_exe, self.source_dir, self.vpk_name, self.addons_dir
            )
            file_count = sum(1 for f in self.source_dir.rglob("*") if f.is_file())
            msg = tr("result.repack_success") + "\n\n"
            msg += tr("result.repack_src", path=self.source_dir) + "\n"
            msg += tr("result.repack_files", n=file_count) + "\n"
            msg += tr("result.repack_version",
                      version=datetime.now().strftime(VERSION_FMT)) + "\n"
            msg += tr("result.vpk_installed_line") + f"\n{target}"
            self.result_ready.emit(True, msg)
        except Exception as e:
            LOGGER.exception("PackWorker crashed")
            self.result_ready.emit(
                False,
                tr("result.error_title", err=short_error(e))
                + "\n\n" + tr("result.error_log") + f"\n{LOG_PATH}"
            )

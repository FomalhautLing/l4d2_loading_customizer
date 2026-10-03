"""Loading Customizer —— 主窗口。"""

import os
import subprocess
import sys
from pathlib import Path

from PySide6.QtCore import QSettings, Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFileDialog, QFrame, QGroupBox, QHBoxLayout,
    QLabel, QLineEdit, QMainWindow, QMessageBox, QProgressBar, QPushButton,
    QScrollArea, QVBoxLayout, QWidget,
)

from defs.constants import (
    ADDON_IMG_KEY, APP_VERSION, CAMPAIGNS, DEFAULT_KEY,
    DEFAULT_VPK_NAME, SAFEHOUSE_KEY,
)
from defs.i18n import (
    LANGUAGE_NAMES, LANGUAGE_ORDER,
    add_listener, get_language, set_language, tr,
)
from defs.paths import CONFIG_PATH, LOG_PATH
from utils.common import find_tool_path, is_game_running, resolve_game_dir
from ui.theme import C, STYLESHEET, apply_palette
from ui.widgets import CampaignDialog, ImageCard
from utils.workers import GenerateWorker, PackWorker


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setMinimumSize(880, 620)
        self.resize(880, 620)  # 启动时窗口尺寸最小化
        # 如果希望启动后直接最小化到任务栏，请取消下一行的注释：
        # self.showMinimized()

        self.worker = None
        self.pack_worker = None
        self._i18n_entries: list[tuple] = []

        # 全局样式表（对子对话框同样生效）
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(STYLESHEET)
            apply_palette(app)

        # 先读语言，让首次构建就用正确语言，避免闪一下
        self._load_language()

        self._build_menu()
        self._build_ui()

        self.campaign_dialog = CampaignDialog(self)
        self.campaign_dialog.image_changed.connect(self._on_campaign_image_changed)
        add_listener(self.campaign_dialog.retranslate)

        self._load_settings()
        self._retranslate_ui()

    # ==================== 国际化 ====================

    def _load_language(self):
        s = QSettings(str(CONFIG_PATH), QSettings.Format.IniFormat)
        lang = s.value("language", "", type=str)
        if lang and lang in LANGUAGE_NAMES:
            set_language(lang)

    def _reg(self, widget, key: str, method: str = "setText", **fmt):
        """登记一个需要 i18n 的控件并立即应用当前语言。"""
        self._i18n_entries.append((widget, key, method, fmt))
        getattr(widget, method)(tr(key, **fmt))
        return widget

    def _retranslate_ui(self):
        # 窗口标题
        self.setWindowTitle(f"{tr('app.title')}  v{APP_VERSION}")

        # 遍历所有登记过的静态控件
        for widget, key, method, fmt in self._i18n_entries:
            try:
                getattr(widget, method)(tr(key, **fmt))
            except Exception:
                pass

        # 三张卡片
        for card in (self.safehouse_card, self.default_card, self.addon_img_card):
            card.retranslate()

        # 语言菜单勾选
        for code, act in self._language_actions.items():
            act.setChecked(code == get_language())

        # 动态文本
        self._update_campaign_status()
        self._on_widescreen_changed()

    def _on_switch_language(self, code: str):
        if code == get_language():
            return
        set_language(code)        # 通知 listeners（CampaignDialog 自动刷新）
        self._retranslate_ui()    # MainWindow 自己刷新
        self._save_settings()     # 立即落盘

    # ==================== 菜单 ====================

    def _build_menu(self):
        menubar = self.menuBar()

        # 帮助
        self.menu_help = menubar.addMenu("")
        self._reg(self.menu_help, "menu.help", "setTitle")

        self.act_open_log = QAction(self)
        self._reg(self.act_open_log, "menu.open_log_file", "setText")
        self.act_open_log.triggered.connect(self._open_log_file)
        self.menu_help.addAction(self.act_open_log)

        self.act_open_log_dir = QAction(self)
        self._reg(self.act_open_log_dir, "menu.open_log_dir", "setText")
        self.act_open_log_dir.triggered.connect(self._open_log_dir)
        self.menu_help.addAction(self.act_open_log_dir)

        self.act_about = QAction(self)
        self._reg(self.act_about, "menu.about", "setText")
        self.act_about.triggered.connect(self._show_about)
        self.menu_help.addAction(self.act_about)

        # 语言（在帮助之后）
        self.menu_language = menubar.addMenu("")
        self._reg(self.menu_language, "menu.language", "setTitle")

        self._language_actions: dict[str, QAction] = {}
        for code in LANGUAGE_ORDER:
            # 语言名用各自母语，不翻译
            act = QAction(LANGUAGE_NAMES.get(code, code), self)
            act.setCheckable(True)
            act.setChecked(code == get_language())
            act.triggered.connect(
                lambda checked=False, c=code: self._on_switch_language(c)
            )
            self.menu_language.addAction(act)
            self._language_actions[code] = act

    def _show_about(self):
        box = QMessageBox(self)
        box.setWindowTitle(tr("about.title"))
        box.setIcon(QMessageBox.Icon.Information)
        box.setTextFormat(Qt.TextFormat.RichText)
        box.setText(
            f"<p>{tr('app.subheading')} &nbsp;·&nbsp; v{APP_VERSION}</p>"
            f"<p>{tr('about.body')}</p>"
            f"<p><b>{tr('about.author_label')}</b>FomalhautLing</p>"
        )
        box.exec()

    def _open_log_file(self):
        if not LOG_PATH.exists():
            QMessageBox.information(
                self, tr("msg.info_title"), tr("msg.log_not_generated")
            )
            return
        self._open_path(LOG_PATH)

    def _open_log_dir(self):
        self._open_path(LOG_PATH.parent)

    def _open_path(self, path: Path):
        try:
            if sys.platform.startswith("win"):
                os.startfile(str(path))
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(path)])
            else:
                subprocess.Popen(["xdg-open", str(path)])
        except Exception as e:
            QMessageBox.warning(
                self, tr("msg.warn_title"),
                tr("msg.cannot_open", err=str(e))
            )

    # ==================== 主界面 ====================

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ---------------- 可滚动内容区 ----------------
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        content = QWidget()
        content.setObjectName("scrollContent")
        body = QVBoxLayout(content)
        body.setContentsMargins(22, 18, 22, 18)
        body.setSpacing(14)

        # ---- 标题区 ----
        header = QWidget()
        hl = QHBoxLayout(header)
        hl.setContentsMargins(2, 0, 2, 0)
        hl.setSpacing(12)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        self.lbl_title = QLabel()
        self.lbl_title.setObjectName("appTitle")
        title_col.addWidget(self.lbl_title)

        self.lbl_subtitle = QLabel()
        self.lbl_subtitle.setObjectName("appSubtitle")
        title_col.addWidget(self.lbl_subtitle)

        hl.addLayout(title_col)
        hl.addStretch()

        self.lbl_version = QLabel(f"v{APP_VERSION}")
        self.lbl_version.setObjectName("versionBadge")
        hl.addWidget(self.lbl_version, 0, Qt.AlignmentFlag.AlignTop)

        self._reg(self.lbl_title, "app.heading")
        self._reg(self.lbl_subtitle, "app.subheading")

        body.addWidget(header)

        # ---- 游戏目录 ----
        grp_game = QGroupBox()
        self._reg(grp_game, "group.game_dir", "setTitle")
        game_layout = QHBoxLayout(grp_game)
        game_layout.setContentsMargins(16, 20, 16, 16)
        game_layout.setSpacing(10)

        lbl_root = QLabel()
        self._reg(lbl_root, "label.l4d2_root")
        game_layout.addWidget(lbl_root)

        self.game_edit = QLineEdit()
        self._reg(self.game_edit, "placeholder.game_dir", "setPlaceholderText")
        game_layout.addWidget(self.game_edit, 1)

        btn_game = QPushButton()
        self._reg(btn_game, "button.browse")
        btn_game.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_game.clicked.connect(self._browse_game)
        game_layout.addWidget(btn_game)

        body.addWidget(grp_game)

        # ---- 加载图替换 ----
        grp_loading = QGroupBox()
        self._reg(grp_loading, "group.loading_images", "setTitle")
        loading_layout = QHBoxLayout(grp_loading)
        loading_layout.setContentsMargins(16, 20, 16, 16)
        loading_layout.setSpacing(12)

        self.safehouse_card = ImageCard(SAFEHOUSE_KEY, "card.safehouse", "card.safehouse.tip")
        self.safehouse_card.image_changed.connect(self._on_campaign_image_changed)
        loading_layout.addWidget(
            self.safehouse_card, alignment=Qt.AlignmentFlag.AlignTop
        )

        self.default_card = ImageCard(DEFAULT_KEY, "card.default", "card.default.tip")
        self.default_card.image_changed.connect(self._on_campaign_image_changed)
        loading_layout.addWidget(
            self.default_card, alignment=Qt.AlignmentFlag.AlignTop
        )

        self.addon_img_card = ImageCard(ADDON_IMG_KEY, "card.addon_image", "card.addon_image.tip")
        self.addon_img_card.image_changed.connect(self._on_campaign_image_changed)
        loading_layout.addWidget(
            self.addon_img_card, alignment=Qt.AlignmentFlag.AlignTop
        )

        # 战役入口按钮
        camp_col = QVBoxLayout()
        camp_col.setSpacing(6)
        camp_col.setContentsMargins(0, 0, 0, 0)

        self.btn_open_campaign = QPushButton()
        self.btn_open_campaign.setObjectName("campaignButton")
        self._reg(self.btn_open_campaign, "button.configure_campaign")
        self.btn_open_campaign.setFixedSize(ImageCard.CARD_W, ImageCard.CARD_H)
        self.btn_open_campaign.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_campaign.clicked.connect(self._open_campaign_dialog)
        camp_col.addWidget(self.btn_open_campaign)

        self.campaign_status_label = QLabel()
        self.campaign_status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.campaign_status_label.setFixedWidth(ImageCard.CARD_W)
        camp_col.addWidget(self.campaign_status_label)
        camp_col.addStretch()

        loading_layout.addLayout(camp_col)
        loading_layout.addStretch()

        body.addWidget(grp_loading)

        # ---- 选项 ----
        grp_opts = QGroupBox()
        self._reg(grp_opts, "group.options", "setTitle")
        opt_layout = QVBoxLayout(grp_opts)
        opt_layout.setContentsMargins(16, 20, 16, 16)
        opt_layout.setSpacing(10)

        self.chk_widescreen = QCheckBox()
        self._reg(self.chk_widescreen, "checkbox.widescreen")
        self.chk_widescreen.setChecked(True)
        self.chk_widescreen.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_widescreen.stateChanged.connect(self._on_widescreen_changed)
        opt_layout.addWidget(self.chk_widescreen)

        self.widescreen_note = QLabel()
        self.widescreen_note.setWordWrap(True)
        opt_layout.addWidget(self.widescreen_note)

        self.chk_auto_pack = QCheckBox()
        self._reg(self.chk_auto_pack, "checkbox.auto_pack")
        self.chk_auto_pack.setChecked(True)
        self.chk_auto_pack.setCursor(Qt.CursorShape.PointingHandCursor)
        self.chk_auto_pack.stateChanged.connect(self._on_auto_pack_changed)
        opt_layout.addWidget(self.chk_auto_pack)

        row_vpkname = QHBoxLayout()
        row_vpkname.setSpacing(10)
        lbl_vpkname = QLabel()
        self._reg(lbl_vpkname, "label.vpk_name")
        row_vpkname.addWidget(lbl_vpkname)

        self.vpk_name_edit = QLineEdit(DEFAULT_VPK_NAME)
        self._reg(self.vpk_name_edit, "placeholder.vpk_name", "setPlaceholderText")
        row_vpkname.addWidget(self.vpk_name_edit, 1)

        lbl_vpkext = QLabel()
        self._reg(lbl_vpkext, "label.vpk_ext")
        row_vpkname.addWidget(lbl_vpkext)
        opt_layout.addLayout(row_vpkname)

        body.addWidget(grp_opts)

        # ---- 源文件目录 ----
        grp_out = QGroupBox()
        self._reg(grp_out, "group.output_dir", "setTitle")
        out_layout = QHBoxLayout(grp_out)
        out_layout.setContentsMargins(16, 20, 16, 16)
        out_layout.setSpacing(10)

        self.out_edit = QLineEdit()
        self._reg(self.out_edit, "placeholder.output_dir", "setPlaceholderText")
        out_layout.addWidget(self.out_edit, 1)

        btn_out = QPushButton()
        self._reg(btn_out, "button.browse")
        btn_out.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_out.clicked.connect(self._browse_out)
        out_layout.addWidget(btn_out)

        self.btn_open_out = QPushButton()
        self._reg(self.btn_open_out, "button.open_dir")
        self.btn_open_out.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_open_out.clicked.connect(self._open_out_dir)
        out_layout.addWidget(self.btn_open_out)

        body.addWidget(grp_out)

        # ---- 进度与操作按钮（已移入滚动区，跟随内容滚动）----
        action_area = QWidget()
        al = QVBoxLayout(action_area)
        al.setContentsMargins(0, 6, 0, 0)
        al.setSpacing(10)

        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setValue(0)
        al.addWidget(self.progress_bar)

        self.status_label = QLabel()
        self.status_label.setObjectName("statusLabel")
        self._reg(self.status_label, "label.ready")
        al.addWidget(self.status_label)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(12)

        self.btn_generate = QPushButton()
        self.btn_generate.setObjectName("primaryButton")
        self._reg(self.btn_generate, "button.generate")
        self.btn_generate.setMinimumHeight(46)
        self.btn_generate.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_generate.clicked.connect(self._generate)
        btn_row.addWidget(self.btn_generate, 3)

        self.btn_pack_directly = QPushButton()
        self.btn_pack_directly.setObjectName("secondaryButton")
        self._reg(self.btn_pack_directly, "button.repack")
        self._reg(self.btn_pack_directly, "button.repack.tip", "setToolTip")
        self.btn_pack_directly.setMinimumHeight(46)
        self.btn_pack_directly.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_pack_directly.clicked.connect(self._pack_directly)
        btn_row.addWidget(self.btn_pack_directly, 1)

        al.addLayout(btn_row)
        body.addWidget(action_area)

        # 底部留白，避免窗口拉高时按钮贴着最下面
        body.addStretch(1)

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        self._on_auto_pack_changed()
        self._on_widescreen_changed()

    # ---- 事件：战役 / 宽屏 / 语言 ----

    def _open_campaign_dialog(self):
        self.campaign_dialog.show()
        self.campaign_dialog.raise_()
        self.campaign_dialog.activateWindow()

    def _on_campaign_image_changed(self, key, image_path):
        self._update_campaign_status()

    def _update_campaign_status(self):
        images = self.campaign_dialog.get_images()
        count = len(images)
        total = len(CAMPAIGNS)
        if count == 0:
            self.campaign_status_label.setText(tr("label.campaign_none"))
            self.campaign_status_label.setStyleSheet(
                f"color: {C.TEXT_FAINT}; font-size: 11px; background: transparent;"
            )
        else:
            self.campaign_status_label.setText(
                tr("label.campaign_count", n=count, total=total)
            )
            self.campaign_status_label.setStyleSheet(
                f"color: {C.PRIMARY_DK}; font-weight: 600; font-size: 11px;"
                f" background: transparent;"
            )

    def _on_widescreen_changed(self):
        if self.chk_widescreen.isChecked():
            self.widescreen_note.setText(tr("widescreen.note_on"))
            self.widescreen_note.setStyleSheet(
                f"color: {C.PRIMARY_DK}; font-size: 11px;"
                f" padding-left: 22px; background: transparent;"
            )
        else:
            self.widescreen_note.setText(tr("widescreen.note_off"))
            self.widescreen_note.setStyleSheet(
                f"color: {C.ACCENT_DK}; font-size: 11px;"
                f" padding-left: 22px; background: transparent;"
            )

    # ---- 配置持久化 ----

    def _settings(self) -> QSettings:
        return QSettings(str(CONFIG_PATH), QSettings.Format.IniFormat)

    def _save_settings(self):
        s = self._settings()
        s.setValue("game_dir", self.game_edit.text())
        s.setValue("vpk_name", self.vpk_name_edit.text())
        s.setValue("out_dir", self.out_edit.text())
        s.setValue("widescreen", self.chk_widescreen.isChecked())
        s.setValue("auto_pack", self.chk_auto_pack.isChecked())
        s.setValue("language", get_language())
        s.setValue(ADDON_IMG_KEY, self.addon_img_card.image_path)
        for internal, card in self.campaign_dialog.cards.items():
            s.setValue(f"campaign_{internal}", card.image_path)
        s.setValue(SAFEHOUSE_KEY, self.safehouse_card.image_path)
        s.setValue(DEFAULT_KEY, self.default_card.image_path)
        s.sync()

    def _load_settings(self):
        s = self._settings()
        self.game_edit.setText(s.value("game_dir", "", type=str) or "")
        self.vpk_name_edit.setText(
            s.value("vpk_name", DEFAULT_VPK_NAME, type=str) or DEFAULT_VPK_NAME
        )
        self.out_edit.setText(s.value("out_dir", "", type=str) or "")
        self.chk_widescreen.setChecked(s.value("widescreen", True, type=bool))
        self.chk_auto_pack.setChecked(s.value("auto_pack", True, type=bool))

        ai_path = s.value(ADDON_IMG_KEY, "", type=str) or ""
        if ai_path and Path(ai_path).exists():
            self.addon_img_card.set_image(ai_path)

        for internal, card in self.campaign_dialog.cards.items():
            path = s.value(f"campaign_{internal}", "", type=str) or ""
            if path and Path(path).exists():
                card.set_image(path)

        sh_path = s.value(SAFEHOUSE_KEY, "", type=str) or ""
        if sh_path and Path(sh_path).exists():
            self.safehouse_card.set_image(sh_path)

        df_path = s.value(DEFAULT_KEY, "", type=str) or ""
        if df_path and Path(df_path).exists():
            self.default_card.set_image(df_path)

        self._on_auto_pack_changed()
        self._on_widescreen_changed()
        self.campaign_dialog._update_count()
        self._update_campaign_status()

    def closeEvent(self, event):
        self._save_settings()
        for w in (self.worker, self.pack_worker):
            if w is not None and w.isRunning():
                w.wait(3000)
        super().closeEvent(event)

    # ---- 文件选择 ----

    def _on_auto_pack_changed(self):
        self.vpk_name_edit.setEnabled(self.chk_auto_pack.isChecked())

    def _browse_game(self):
        d = QFileDialog.getExistingDirectory(self, tr("group.game_dir"))
        if d:
            self.game_edit.setText(d)

    def _browse_out(self):
        d = QFileDialog.getExistingDirectory(self, tr("group.output_dir"))
        if d:
            self.out_edit.setText(d)

    def _open_out_dir(self):
        path = self.out_edit.text().strip()
        if not path or not Path(path).exists():
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.output_dir_invalid")
            )
            return
        self._open_path(Path(path))

    def _get_addons_dir(self, game_dir: Path) -> str:
        return str(game_dir / "addons")

    # ==================== 生成 ====================

    def _generate(self):
        addon_image = self.addon_img_card.image_path
        campaigns = self.campaign_dialog.get_images()
        safehouse_image = self.safehouse_card.image_path
        default_image = self.default_card.image_path

        if not campaigns and not safehouse_image and not default_image and not addon_image:
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.no_image_selected")
            )
            return

        game_dir = resolve_game_dir(self.game_edit.text().strip())
        if not game_dir:
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.game_dir_invalid")
            )
            return

        if not find_tool_path(game_dir, "vtex"):
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.vtex_not_found")
            )
            return

        auto_pack = self.chk_auto_pack.isChecked()
        vpk_name = self.vpk_name_edit.text().strip()

        if auto_pack:
            if not find_tool_path(game_dir, "vpk"):
                QMessageBox.warning(
                    self, tr("msg.warn_title"), tr("msg.vpk_not_found")
                )
                return
            if not vpk_name:
                QMessageBox.warning(
                    self, tr("msg.warn_title"), tr("msg.vpk_name_empty")
                )
                return

        if auto_pack and is_game_running():
            ret = QMessageBox.question(
                self, tr("msg.game_running_title"),
                tr("msg.game_running_body"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ret != QMessageBox.StandardButton.Yes:
                return

        addons_dir = self._get_addons_dir(game_dir)
        out_dir = self.out_edit.text().strip()

        self.btn_generate.setEnabled(False)
        self.btn_pack_directly.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("status.starting"))

        self.worker = GenerateWorker(
            game_dir=str(game_dir),
            campaigns=campaigns,
            safehouse_image=safehouse_image,
            default_image=default_image,
            vpk_name=vpk_name,
            output_dir=out_dir,
            make_widescreen=self.chk_widescreen.isChecked(),
            auto_pack=auto_pack,
            addons_dir=addons_dir,
            addon_image=addon_image,
        )
        self.worker.progress.connect(self._on_progress)
        self.worker.result_ready.connect(self._on_finished)
        self.worker.start()

    # ==================== 重新打包 ====================

    def _pack_directly(self):
        source_dir = self.out_edit.text().strip()
        if not source_dir or not Path(source_dir).exists():
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.output_dir_invalid")
            )
            return

        src = Path(source_dir)
        if not any(src.iterdir()):
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.output_dir_empty")
            )
            return

        game_dir = resolve_game_dir(self.game_edit.text().strip())
        if not game_dir:
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.game_dir_invalid")
            )
            return

        vpk_exe = find_tool_path(game_dir, "vpk")
        if not vpk_exe:
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.vpk_not_found")
            )
            return

        vpk_name = self.vpk_name_edit.text().strip()
        if not vpk_name:
            QMessageBox.warning(
                self, tr("msg.warn_title"), tr("msg.vpk_name_empty")
            )
            return

        if is_game_running():
            ret = QMessageBox.question(
                self, tr("msg.game_running_title"),
                tr("msg.game_running_repack_body"),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No,
            )
            if ret != QMessageBox.StandardButton.Yes:
                return

        addons_dir = Path(self._get_addons_dir(game_dir))

        self.btn_generate.setEnabled(False)
        self.btn_pack_directly.setEnabled(False)
        self.progress_bar.setValue(0)
        self.status_label.setText(tr("status.repacking"))

        self.pack_worker = PackWorker(
            vpk_exe=vpk_exe,
            source_dir=src,
            vpk_name=vpk_name,
            addons_dir=addons_dir,
        )
        self.pack_worker.result_ready.connect(self._on_pack_finished)
        self.pack_worker.start()

    # ==================== 完成回调 ====================

    def _on_pack_finished(self, ok, msg):
        if self.pack_worker is not None and self.pack_worker.isRunning():
            self.pack_worker.wait(2000)
        self.pack_worker = None

        self.btn_generate.setEnabled(True)
        self.btn_pack_directly.setEnabled(True)
        self.progress_bar.setValue(100 if ok else 0)
        if ok:
            self.status_label.setText(tr("status.repack_done"))
            QMessageBox.information(self, tr("msg.done_title"), msg)
        else:
            self.status_label.setText(tr("status.repack_failed"))
            QMessageBox.warning(self, tr("msg.warn_title"), msg)

    def _on_progress(self, val, msg):
        self.progress_bar.setValue(val)
        self.status_label.setText(msg)

    def _on_finished(self, ok, msg):
        if self.worker is not None and self.worker.isRunning():
            self.worker.wait(2000)
        self.worker = None

        self.btn_generate.setEnabled(True)
        self.btn_pack_directly.setEnabled(True)
        self.progress_bar.setValue(100 if ok else 0)
        if ok:
            self.status_label.setText(tr("status.done"))
            QMessageBox.information(self, tr("msg.done_title"), msg)
            self._save_settings()
        else:
            self.status_label.setText(tr("status.failed"))
            QMessageBox.warning(self, tr("msg.warn_title"), msg)
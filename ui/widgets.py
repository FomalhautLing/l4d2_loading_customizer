"""Loading Customizer —— 自定义控件。

控件不直接保存已翻译的字符串，只保存 i18n key，通过 retranslate() 刷新，
从而支持运行时切换语言。
"""

from pathlib import Path

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from defs.constants import CAMPAIGNS
from defs.i18n import tr
from ui.theme import C


class ImageCard(QFrame):
    """一张可点击选择图片的卡片。"""

    image_changed = Signal(str, str)

    CARD_W = 136
    CARD_H = 142
    THUMB_W = 120
    THUMB_H = 96

    def __init__(self, key: str, display_key: str, tip_key: str | None = None, parent=None):
        super().__init__(parent)
        self.key = key
        self.display_key = display_key  # i18n key
        self.tip_key = tip_key          # i18n key
        self.image_path = ""

        self.setObjectName("imageCard")
        self.setFixedSize(self.CARD_W, self.CARD_H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        self.thumb = QLabel()
        self.thumb.setFixedSize(self.THUMB_W, self.THUMB_H)
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.thumb, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.name_label = QLabel()
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.name_label.setFixedHeight(16)
        self.name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.name_label)

        self.clear_btn = QPushButton("✕", self)
        self.clear_btn.setObjectName("cardClearButton")
        self.clear_btn.setFixedSize(22, 22)
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.move(self.CARD_W - 28, 6)
        self.clear_btn.clicked.connect(self._clear)
        self.clear_btn.hide()

        self._apply_card_style()
        self._apply_thumb_style()
        self._apply_name_style()
        self.retranslate()

    # ---- 语言切换时刷新 ----

    def retranslate(self):
        self.name_label.setText(tr(self.display_key))
        self.clear_btn.setToolTip(tr("card.clear_tip"))
        if self.tip_key:
            self.setToolTip(tr(self.tip_key))
        if not self.image_path:
            self.thumb.setText(tr("card.click_to_select"))

    # ---- 样式 ----

    def _apply_card_style(self):
        if self.image_path:
            self.setStyleSheet(
                f"QFrame#imageCard {{"
                f" background-color: {C.PRIMARY_BG};"
                f" border: 2px solid {C.PRIMARY};"
                f" border-radius: {C.RADIUS}px; }}"
            )
        else:
            self.setStyleSheet(
                f"QFrame#imageCard {{"
                f" background-color: {C.SURFACE};"
                f" border: 1px solid {C.BORDER};"
                f" border-radius: {C.RADIUS}px; }}"
                f"QFrame#imageCard:hover {{"
                f" background-color: {C.PRIMARY_BG};"
                f" border: 2px solid {C.PRIMARY}; }}"
            )

    def _apply_thumb_style(self):
        if self.image_path:
            self.thumb.setStyleSheet(
                f"QLabel {{ background-color: {C.SURFACE};"
                f" border: 1px solid {C.BORDER};"
                f" border-radius: 10px; }}"
            )
        else:
            self.thumb.setStyleSheet(
                f"QLabel {{ background-color: {C.SURFACE_ALT};"
                f" border: 1px dashed {C.BORDER_HOVER};"
                f" border-radius: 10px;"
                f" color: {C.TEXT_FAINT}; font-size: 11px; }}"
            )

    def _apply_name_style(self):
        self.name_label.setStyleSheet(
            f"QLabel {{ font-size: 11px; font-weight: 600;"
            f" color: {C.TEXT_MUTED}; background: transparent; border: none; }}"
        )

    # ---- 交互 ----

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._pick()
        super().mousePressEvent(event)

    def _pick(self):
        start_dir = str(Path(self.image_path).parent) if self.image_path else ""
        title = tr("card.pick_title", name=tr(self.display_key))
        f, _ = QFileDialog.getOpenFileName(
            self, title, start_dir, tr("card.file_filter")
        )
        if f:
            self.set_image(f)
            self.image_changed.emit(self.key, f)

    def _clear(self):
        self.image_path = ""
        self.thumb.clear()
        self.thumb.setText(tr("card.click_to_select"))
        self.thumb.setToolTip("")
        self.clear_btn.hide()
        self._apply_card_style()
        self._apply_thumb_style()
        self.image_changed.emit(self.key, "")

    def set_image(self, path: str):
        if not path or not Path(path).exists():
            return
        self.image_path = path

        pm = QPixmap(path)
        if not pm.isNull():
            self.thumb.setPixmap(pm.scaled(
                self.thumb.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            ))

        self.thumb.setToolTip(Path(path).name)
        self.clear_btn.show()
        self._apply_card_style()
        self._apply_thumb_style()


class CampaignDialog(QDialog):
    """战役加载图批量配置对话框。"""

    image_changed = Signal(str, str)

    COLS = 5
    SPACING = 10
    MARGIN = 16

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(820, 540)
        self.resize(880, 640)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose, False)

        self.cards = {}
        self._build_ui()
        self.retranslate()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(18, 18, 18, 18)
        root.setSpacing(14)

        # ---- 顶部信息栏 ----
        header = QFrame()
        header.setObjectName("dialogHeader")
        h = QHBoxLayout(header)
        h.setContentsMargins(16, 12, 16, 12)
        h.setSpacing(12)

        self.help_label = QLabel()
        self.help_label.setWordWrap(True)
        h.addWidget(self.help_label, 1)

        self.count_label = QLabel()
        self.count_label.setObjectName("countBadge")
        h.addWidget(self.count_label, 0, Qt.AlignmentFlag.AlignVCenter)

        self.btn_clear_all = QPushButton()
        self.btn_clear_all.setObjectName("ghostDangerButton")
        self.btn_clear_all.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_clear_all.clicked.connect(self.clear_all)
        h.addWidget(self.btn_clear_all)

        root.addWidget(header)

        # ---- 卡片网格 ----
        grid_widget = QWidget()
        grid_widget.setObjectName("gridWidget")

        grid = QGridLayout(grid_widget)
        grid.setSpacing(self.SPACING)
        grid.setContentsMargins(self.MARGIN, self.MARGIN, self.MARGIN, self.MARGIN)

        for i, (key, internal) in enumerate(CAMPAIGNS):
            card = ImageCard(internal, key)
            card.image_changed.connect(self._on_card_changed)
            self.cards[internal] = card
            grid.addWidget(card, i // self.COLS, i % self.COLS)

        rows = (len(CAMPAIGNS) + self.COLS - 1) // self.COLS
        min_w = (self.COLS * ImageCard.CARD_W
                 + (self.COLS - 1) * self.SPACING + self.MARGIN * 2)
        min_h = (rows * ImageCard.CARD_H
                 + (rows - 1) * self.SPACING + self.MARGIN * 2)
        grid_widget.setMinimumSize(min_w, min_h)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        scroll.setWidget(grid_widget)
        root.addWidget(scroll, 1)

        # ---- 底部 ----
        bottom = QHBoxLayout()
        bottom.addStretch()
        self.btn_close = QPushButton()
        self.btn_close.setMinimumWidth(100)
        self.btn_close.clicked.connect(self.close)
        bottom.addWidget(self.btn_close)
        root.addLayout(bottom)

    # ---- 语言切换时刷新 ----

    def retranslate(self):
        self.setWindowTitle(tr("campaign_dialog.title"))
        self.help_label.setText(tr("campaign_dialog.help"))
        self.btn_clear_all.setText(tr("button.clear_all"))
        self.btn_close.setText(tr("button.close"))
        for card in self.cards.values():
            card.retranslate()
        self._update_count()

    # ---- 数据访问 ----

    def get_images(self) -> dict:
        return {k: c.image_path for k, c in self.cards.items() if c.image_path}

    def set_image(self, key: str, path: str):
        card = self.cards.get(key)
        if card:
            card.set_image(path)
            self._update_count()

    def clear_all(self):
        for card in self.cards.values():
            if card.image_path:
                card._clear()

    def _on_card_changed(self, key, path):
        self._update_count()
        self.image_changed.emit(key, path)

    def _update_count(self):
        count = sum(1 for c in self.cards.values() if c.image_path)
        self.count_label.setText(
            tr("campaign_dialog.count", n=count, total=len(self.cards))
        )

    def showEvent(self, event):
        self._update_count()
        super().showEvent(event)
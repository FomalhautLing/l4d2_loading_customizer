"""Loading Customizer —— 主题配色与全局样式表。

所有控件共用同一套配色 / 圆角 / 控件样式，避免在各处写死颜色。
"""

from string import Template

from PySide6.QtGui import QPalette, QColor


class C:
    """调色板。"""

    # ---- 背景 ----
    BG = "#F4F6F8"  # 应用底色
    SURFACE = "#FFFFFF"  # 卡片 / 分组框
    SURFACE_ALT = "#F9FAFB"  # 次级表面
    SURFACE_SUNK = "#F2F4F7"  # 凹陷 / 禁用

    # ---- 边框 ----
    BORDER = "#E4E7EC"
    BORDER_HOVER = "#D0D5DD"

    # ---- 文字 ----
    TEXT = "#101828"
    TEXT_BODY = "#344054"
    TEXT_MUTED = "#667085"
    TEXT_FAINT = "#98A2B3"

    # ---- 主色（翠绿）----
    PRIMARY = "#10B981"
    PRIMARY_DK = "#059669"
    PRIMARY_BG = "#ECFDF5"
    PRIMARY_BDR = "#A7F3D0"

    # ---- 次色（琥珀）----
    ACCENT = "#F59E0B"
    ACCENT_DK = "#D97706"
    ACCENT_BG = "#FFFBEB"

    # ---- 状态 ----
    DANGER = "#EF4444"
    DANGER_BG = "#FEF2F2"
    INFO = "#3B82F6"

    # ---- 圆角（字符串，便于模板拼接 px）----
    RADIUS = "12"
    RADIUS_SM = "8"
    RADIUS_XS = "6"


_TEMPLATE = Template("""
/* ============ 基础 ============ */
QWidget {
    font-family: "Segoe UI", "Microsoft YaHei UI", "PingFang SC",
                 "Helvetica Neue", Arial, sans-serif;
    font-size: 13px;
    color: $TEXT;
}

QMainWindow, QDialog {
    background-color: $BG;
}

QToolTip {
    background-color: $TEXT;
    color: #FFFFFF;
    border: none;
    border-radius: ${RADIUS_XS}px;
    padding: 6px 9px;
}

/* ============ 分组框 ============ */
QGroupBox {
    background-color: $SURFACE;
    border: 1px solid $BORDER;
    border-radius: ${RADIUS}px;
    margin-top: 14px;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 14px;
    padding: 0 6px;
    color: $TEXT_MUTED;
    font-size: 12px;
    font-weight: 600;
}

/* ============ 输入框 ============ */
QLineEdit {
    background-color: $SURFACE;
    border: 1px solid $BORDER;
    border-radius: ${RADIUS_SM}px;
    padding: 8px 11px;
    color: $TEXT;
    selection-background-color: $PRIMARY;
    selection-color: #FFFFFF;
}
QLineEdit:hover {
    border-color: $BORDER_HOVER;
}
QLineEdit:focus {
    border: 1px solid $PRIMARY;
}
QLineEdit:disabled {
    background-color: $SURFACE_SUNK;
    color: $TEXT_FAINT;
    border-color: $BORDER;
}

/* ============ 按钮（默认）============ */
QPushButton {
    background-color: $SURFACE;
    color: $TEXT_BODY;
    border: 1px solid $BORDER;
    border-radius: ${RADIUS_SM}px;
    padding: 8px 16px;
    font-weight: 500;
}
QPushButton:hover {
    background-color: $SURFACE_ALT;
    border-color: $BORDER_HOVER;
}
QPushButton:pressed {
    background-color: $SURFACE_SUNK;
}
QPushButton:disabled {
    color: $TEXT_FAINT;
    background-color: $SURFACE_SUNK;
    border-color: $BORDER;
}

/* ---- 主操作（生成）---- */
QPushButton#primaryButton {
    background-color: $PRIMARY;
    color: #FFFFFF;
    border: none;
    border-radius: ${RADIUS}px;
    font-size: 15px;
    font-weight: 600;
    padding: 12px 24px;
}
QPushButton#primaryButton:hover  { background-color: $PRIMARY_DK; }
QPushButton#primaryButton:pressed { background-color: #047857; }
QPushButton#primaryButton:disabled {
    background-color: #D0D5DD;
    color: #FFFFFF;
}

/* ---- 次要操作（重新打包）---- */
QPushButton#secondaryButton {
    background-color: $SURFACE;
    color: $TEXT_BODY;
    border: 2px solid $BORDER;
    border-radius: ${RADIUS}px;
    font-size: 14px;
    font-weight: 600;
    padding: 11px 18px;
}
QPushButton#secondaryButton:hover {
    background-color: $ACCENT_BG;
    border-color: $ACCENT;
    color: $ACCENT_DK;
}
QPushButton#secondaryButton:pressed {
    background-color: #FEF3C7;
}
QPushButton#secondaryButton:disabled {
    background-color: $SURFACE_SUNK;
    border-color: $BORDER;
    color: $TEXT_FAINT;
}

/* ---- 幽灵按钮（清空全部）---- */
QPushButton#ghostDangerButton {
    background-color: transparent;
    color: $TEXT_MUTED;
    border: 1px solid $BORDER;
    border-radius: ${RADIUS_SM}px;
    padding: 7px 14px;
    font-weight: 500;
}
QPushButton#ghostDangerButton:hover {
    background-color: $DANGER_BG;
    border-color: #FCA5A5;
    color: $DANGER;
}

/* ---- 战役入口方块 ---- */
QPushButton#campaignButton {
    background-color: $SURFACE_ALT;
    color: $TEXT_MUTED;
    border: 2px dashed $BORDER_HOVER;
    border-radius: ${RADIUS}px;
    font-size: 12px;
    font-weight: 600;
    padding: 8px;
}
QPushButton#campaignButton:hover {
    background-color: $PRIMARY_BG;
    border: 2px solid $PRIMARY;
    color: $PRIMARY_DK;
}

/* ---- 卡片右上角删除 ---- */
QPushButton#cardClearButton {
    background-color: rgba(16, 24, 40, 0.5);
    color: #FFFFFF;
    border: none;
    border-radius: 11px;
    font-size: 12px;
    font-weight: 700;
    padding: 0;
}
QPushButton#cardClearButton:hover {
    background-color: $DANGER;
}

/* ============ 复选框 ============ */
QCheckBox {
    spacing: 8px;
    color: #344054;
}
QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 4px;
    border: 1px solid #E4E7EC;
    background-color: #FFFFFF;
}
QCheckBox::indicator:hover {
    border-color: #10B981;
}
QCheckBox::indicator:checked {
    background-color: #10B981;
    border-color: #10B981;
    /* 若有 SVG 资源，可加上：image: url(:/icons/check_white.svg); */
}

/* ============ 进度条 ============ */
QProgressBar {
    background-color: $SURFACE_SUNK;
    border: none;
    border-radius: 4px;
    text-align: center;
}
QProgressBar::chunk {
    border-radius: 4px;
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #34D399, stop:1 $PRIMARY);
}

/* ============ 滚动区 ============ */
QScrollArea {
    background-color: $BG;
    border: none;
}
QScrollArea > QWidget > QWidget {
    background-color: transparent;
}
QWidget#scrollContent {
    background-color: $BG;
}

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: $BORDER_HOVER;
    border-radius: 3px;
    min-height: 32px;
}
QScrollBar::handle:vertical:hover { background: $TEXT_FAINT; }
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical { height: 0; background: none; border: none; }
QScrollBar::add-page:vertical,
QScrollBar::sub-page:vertical { background: none; }

QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: $BORDER_HOVER;
    border-radius: 3px;
    min-width: 32px;
}
QScrollBar::handle:horizontal:hover { background: $TEXT_FAINT; }
QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal { width: 0; background: none; border: none; }
QScrollBar::add-page:horizontal,
QScrollBar::sub-page:horizontal { background: none; }

/* ============ 菜单 ============ */
QMenuBar {
    background-color: $SURFACE;
    border-bottom: 1px solid $BORDER;
    padding: 3px 6px;
}
QMenuBar::item {
    background: transparent;
    padding: 6px 12px;
    border-radius: ${RADIUS_XS}px;
    color: $TEXT_BODY;
}
QMenuBar::item:selected {
    background-color: $PRIMARY_BG;
    color: $PRIMARY_DK;
}

QMenu {
    background-color: $SURFACE;
    border: 1px solid $BORDER;
    border-radius: ${RADIUS_SM}px;
    padding: 6px;
}
QMenu::item {
    padding: 7px 26px 7px 14px;
    border-radius: ${RADIUS_XS}px;
    color: $TEXT_BODY;
}
QMenu::item:selected {
    background-color: $PRIMARY_BG;
    color: $PRIMARY_DK;
}
QMenu::separator {
    height: 1px;
    background: $BORDER;
    margin: 5px 10px;
}

/* ============ 消息框 ============ */
QMessageBox {
    background-color: $SURFACE;
}
QMessageBox QLabel {
    color: $TEXT_BODY;
}
QMessageBox QPushButton {
    min-width: 76px;
}

/* ============ 自定义控件 ============ */
QFrame#footer {
    background-color: $SURFACE;
    border-top: 1px solid $BORDER;
}

QFrame#dialogHeader {
    background-color: $SURFACE;
    border: 1px solid $BORDER;
    border-radius: ${RADIUS}px;
}

QWidget#gridWidget {
    background-color: $SURFACE;
    border: 1px solid $BORDER;
    border-radius: ${RADIUS}px;
}

QLabel#countBadge {
    background-color: $PRIMARY_BG;
    color: $PRIMARY_DK;
    border-radius: 11px;
    padding: 4px 14px;
    font-size: 12px;
    font-weight: 600;
}

QLabel#appTitle {
    font-size: 19px;
    font-weight: 700;
    color: $TEXT;
}
QLabel#appSubtitle {
    font-size: 12px;
    color: $TEXT_MUTED;
}
QLabel#versionBadge {
    background-color: $PRIMARY_BG;
    color: $PRIMARY_DK;
    border-radius: 10px;
    padding: 3px 12px;
    font-size: 11px;
    font-weight: 600;
}
QLabel#statusLabel {
    color: $TEXT_MUTED;
    font-size: 12px;
    padding-left: 2px;
}
""")

STYLESHEET = _TEMPLATE.substitute(
    {k: v for k, v in vars(C).items() if not k.startswith("_")}
)


def apply_palette(app):
    """统一全局的文本选中颜色（QLabel 等控件不受 QSS 控制，需走调色板）。"""
    pal = app.palette()
    pal.setColor(QPalette.ColorRole.Highlight, QColor(C.PRIMARY))
    pal.setColor(QPalette.ColorRole.HighlightedText, QColor("#FFFFFF"))
    app.setPalette(pal)

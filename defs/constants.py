# ==================== 应用元信息 ====================

APP_VERSION = "0.0.1"
APP_TITLE_EN = "Loading Customizer"
APP_TITLE_CN = "客制化加载界面"
APP_TITLE = f"{APP_TITLE_EN} · {APP_TITLE_CN}"

ORG_NAME = "LoadingCustomizer"
APP_NAME = "LoadingCustomizer"

DEFAULT_VPK_NAME = "my_loadings"

# ==================== 尺寸与键名 ====================

STANDARD_W, STANDARD_H = 1024, 1024
WIDESCREEN_W, WIDESCREEN_H = 2048, 1024
ADDON_IMG_SIZE = 128

SAFEHOUSE_KEY = "safehouse_bg"
DEFAULT_KEY = "loadingscreen_default"
ADDON_IMG_KEY = "addonimage"

VERSION_FMT = "%Y%m%d_%H%M%S"

# ==================== 战役列表 ====================

# 每项是 (i18n key, 游戏内部名)，显示时用 tr(key)
CAMPAIGNS = [
    ("campaign.c1", "campaign1"),
    ("campaign.c2", "darkcarnival"),
    ("campaign.c3", "swampfever"),
    ("campaign.c4", "campaign4"),
    ("campaign.c5", "theparish"),
    ("campaign.c6", "thepassing"),
    ("campaign.c7", "the_sacrifice_standard"),
    ("campaign.c8", "crashcourse"),
    ("campaign.c9", "deathtoll"),
    ("campaign.c10", "deadair"),
    ("campaign.c11", "bloodharvest"),
    ("campaign.c12", "nomercy"),
    ("campaign.c13", "coldstream"),
    ("campaign.c14", "laststand"),
]

CAMPAIGN_I18N_KEYS = {internal: key for key, internal in CAMPAIGNS}

"""Loading Customizer —— 国际化支持。

轻量字典式 i18n：
  · tr(key, **fmt)  取当前语言文案
  · set_language()  切换语言，并通知所有监听者
  · get_language()  当前语言
  · add_listener()  注册语言切换回调（UI 层使用）

不使用 Qt 的 .ts/.qm：本项目文案量小、迭代频繁，
Python 字典比维护 .ts + lrelease 更直接。
"""

from __future__ import annotations

from typing import Callable

DEFAULT_LANGUAGE = "zh_CN"

# 语言名用各自母语书写，切换菜单里直接显示，不翻译
LANGUAGE_NAMES = {
    "zh_CN": "简体中文",
    "en": "English",
}

# 顺序决定语言菜单里的排列
LANGUAGE_ORDER = ["zh_CN", "en"]

_TRANSLATIONS: dict[str, dict[str, str]] = {
    "zh_CN": {
        # ---- 应用 ----
        "app.title": "Loading Customizer · 客制化加载界面",
        "app.heading": "Loading Customizer",
        "app.subheading": "客制化加载界面",

        # ---- 菜单 ----
        "menu.help": "帮助(&H)",
        "menu.language": "语言(&L)",
        "menu.about": "关于",
        "menu.open_log_file": "打开日志文件",
        "menu.open_log_dir": "打开日志所在目录",

        # ---- 分组 ----
        "group.game_dir": "游戏目录",
        "group.loading_images": "加载图替换",
        "group.options": "选项",
        "group.output_dir": "源文件目录（保留打包的过程文件，可用于之后「重新打包」）",

        # ---- 标签 ----
        "label.l4d2_root": "Left 4 Dead 2 根目录：",
        "label.vpk_name": "VPK 文件名：",
        "label.vpk_ext": ".vpk",
        "label.ready": "就绪",
        "label.campaign_none": "未选择",
        "label.campaign_count": "已选 {n}/{total}",

        # ---- 按钮 ----
        "button.browse": "浏览...",
        "button.open_dir": "打开目录",
        "button.generate": "生成",
        "button.repack": "重新打包",
        "button.repack.tip": "【一般不会用到此选项】。将「源文件目录」打包成 VPK 并安装。",
        "button.configure_campaign": "战役加载图\n\n点击配置",
        "button.close": "关闭",
        "button.clear_all": "清除所有",

        # ---- 占位符 ----
        "placeholder.game_dir": "选择包含 left4dead2 文件夹的目录...",
        "placeholder.vpk_name": "例如：my_loadings",
        "placeholder.output_dir": "留空则不保留备份...",

        # ---- 复选框 ----
        "checkbox.widescreen": "为战役加载图生成宽屏版本（_widescreen.vtf）",
        "checkbox.auto_pack": "生成后自动打包为 VPK 并安装到 Addons 目录",

        # ---- 宽屏说明 ----
        "widescreen.note_on": (
            "已启用。为每个战役额外生成 2048×1024 的宽屏版加载图，"
            "适用于非 4:3 比例的显示器。"
        ),
        "widescreen.note_off": (
            "已禁用。战役仅生成 1024×1024 加载图。"
            "如果你使用 16:9、16:10 或 21:9 等宽屏显示器，"
            "加载图可能被拉伸变形，建议勾选此项。"
        ),

        # ---- 卡片 ----
        "card.safehouse": "安全屋背景",
        "card.default": "默认加载图",
        "card.addon_image": "Mod 头图",
        "card.safehouse.tip": "安全屋过渡界面的背景图。\n将被裁剪为 2048×1024。",
        "card.default.tip": "连接服务器时的背景图。\n将被裁剪为 1024×1024（游戏只读此尺寸）。",
        "card.addon_image.tip": "显示在游戏附加组件菜单中的图标，将被裁剪为 128×128。",
        "card.click_to_select": "点击选择",
        "card.clear_tip": "清除此图片",
        "card.pick_title": "选择 {name} 的图片",
        "card.file_filter": "图片文件 (*.png *.jpg *.jpeg *.bmp *.webp *.tga *.gif)",

        # ---- 战役对话框 ----
        "campaign_dialog.title": "战役加载图配置",
        "campaign_dialog.help": "点击任意卡片即可选择/替换图片；卡片右上角的 × 用于清除。",
        "campaign_dialog.count": "已选 {n} / {total}",

        # ---- 战役 ----
        "campaign.c1": "死亡中心",
        "campaign.c2": "黑暗狂欢节",
        "campaign.c3": "沼泽激战",
        "campaign.c4": "暴风骤雨",
        "campaign.c5": "教区",
        "campaign.c6": "短暂时刻",
        "campaign.c7": "牺牲",
        "campaign.c8": "坠机险途",
        "campaign.c9": "死亡丧钟",
        "campaign.c10": "寂静时分",
        "campaign.c11": "血腥收获",
        "campaign.c12": "毫不留情",
        "campaign.c13": "刺骨寒溪",
        "campaign.c14": "临死一搏",

        # ---- 关于 ----
        "about.title": "关于",
        "about.body": "自定义 Left 4 Dead 2 关卡加载图，并一键打包为 VPK 安装到 addons 目录。",
        "about.author_label": "作者：",
        "about.log_label": "日志文件：",

        # ---- 消息框标题 ----
        "msg.info_title": "提示",
        "msg.warn_title": "注意",
        "msg.done_title": "完成",
        "msg.game_running_title": "游戏正在运行",

        # ---- 提示 ----
        "msg.no_image_selected": "请至少为一个战役、安全屋背景、默认加载图或 Mod 头图选择图片",
        "msg.game_dir_invalid": (
            "无法找到游戏目录（gameinfo.txt）。\n"
            "请选择 Left 4 Dead 2 根目录或 left4dead2 文件夹。"
        ),
        "msg.vtex_not_found": "在游戏目录中找不到 vtex.exe",
        "msg.vpk_not_found": "找不到 vpk.exe，无法打包",
        "msg.vpk_name_empty": "请填写 VPK 文件名",
        "msg.game_running_body": (
            "检测到 Left 4 Dead 2 正在运行。\n\n"
            "在游戏运行时覆盖 VPK 可能导致：\n"
            "· 文件被占用，写入失败\n"
            "· 游戏读取不到新内容（关闭后才生效）\n\n"
            "建议先完全退出游戏再继续。是否仍要继续？"
        ),
        "msg.game_running_repack_body": (
            "检测到 Left 4 Dead 2 正在运行。\n\n"
            "在游戏运行时覆盖 VPK 可能导致文件占用或游戏读不到新内容。\n"
            "建议先完全退出游戏再继续。是否仍要继续？"
        ),
        "msg.output_dir_invalid": (
            "请先在「源文件目录」中指定一个存在的目录。\n\n"
            "该目录应包含 materials/ 等顶层文件夹。"
        ),
        "msg.output_dir_empty": "源文件目录是空的，没有可打包的内容。",
        "msg.cannot_open": "无法打开：{err}",
        "msg.log_not_generated": "日志文件尚未生成。",

        # ---- 状态 ----
        "status.starting": "开始生成...",
        "status.repacking": "正在重新打包...",
        "status.done": "完成",
        "status.failed": "失败",
        "status.repack_done": "重新打包完成",
        "status.repack_failed": "打包失败",

        # ---- 进度 ----
        "progress.begin": "开始并行处理 {n} 个任务（{workers} 线程）...",
        "progress.task_done": "已完成 {done}/{total}：{name}",
        "progress.task_fail": "失败 {done}/{total}：{name}",
        "progress.addon_image": "生成 Mod 头图 addonimage.jpg...",
        "progress.addon_image_fail": "Mod 头图生成失败：{err}",
        "progress.res": "生成 resource/ui/transitionstatssurvivor.res...",
        "progress.addoninfo": "生成 addoninfo.txt...",
        "progress.copy_sources": "复制源文件到输出目录...",
        "progress.pack_vpk": "打包 VPK 中...",

        "task.safehouse": "安全屋背景",
        "task.default": "默认加载图",

        # ---- 结果 ----
        "result.success": "生成完成！",
        "result.summary_content": "处理内容：{summary}",
        "result.summary_files": "输出文件：{n} 个",
        "result.addoninfo_line": "📄 已生成 addoninfo.txt（版本 = {version}）",
        "result.res_line": "📄 已生成 resource/ui/transitionstatssurvivor.res",
        "result.addon_image_line": "🖼️ 已生成 addonimage.jpg（128×128，游戏附加组件菜单头图）",
        "result.addon_image_fail_line": "⚠️ Mod 头图未生成：{err}",
        "result.output_dir_line": "源文件备份目录：",
        "result.vpk_installed_line": "✅ VPK 已安装到：",
        "result.summary_campaigns": "{n} 个战役",
        "result.summary_safehouse": "安全屋背景",
        "result.summary_default": "默认加载图",
        "result.summary_none": "无",

        "result.error_title": "发生错误：{err}",
        "result.error_log": "详细日志：",

        "result.repack_success": "✅ 重新打包完成！",
        "result.repack_src": "源目录：{path}",
        "result.repack_files": "文件数：{n}",
        "result.repack_version": "addonversion：{version}",

        # ---- 错误 ----
        "error.image_read": (
            "图片「{name}」无法读取。"
            "可能原因：文件损坏、格式不受支持。（{err}）"
        ),
        "error.tasks_failed_header": "以下任务处理失败：",
        "error.vtex_failed": "vtex.exe 编译失败：{name}",
        "error.vpk_pack_failed": "VPK 打包失败，未生成 {name}",
        "error.command": "命令：",
        "error.stdout": "STDOUT:",
        "error.stderr": "STDERR:",
    },
    "en": {
        # ---- App ----
        "app.title": "Loading Customizer",
        "app.heading": "Loading Customizer",
        "app.subheading": "Loading Customizer",

        # ---- Menu ----
        "menu.help": "&Help",
        "menu.language": "&Language",
        "menu.about": "About",
        "menu.open_log_file": "Open Log File",
        "menu.open_log_dir": "Open Log Folder",

        # ---- Groups ----
        "group.game_dir": "Game Directory",
        "group.loading_images": "Loading Screens",
        "group.options": "Options",
        "group.output_dir": "Source Files Folder (keeps intermediate files for later \"Repack\")",

        # ---- Labels ----
        "label.l4d2_root": "Left 4 Dead 2 root folder:",
        "label.vpk_name": "VPK filename:",
        "label.vpk_ext": ".vpk",
        "label.ready": "Ready",
        "label.campaign_none": "None selected",
        "label.campaign_count": "{n}/{total} selected",

        # ---- Buttons ----
        "button.browse": "Browse...",
        "button.open_dir": "Open Folder",
        "button.generate": "Generate",
        "button.repack": "Repack",
        "button.repack.tip": "[Rarely needed]. Packs the \"Source Files Folder\" into a VPK and installs it.",
        "button.configure_campaign": "Campaign Screens\n\nClick to configure",
        "button.close": "Close",
        "button.clear_all": "Clear All",

        # ---- Placeholders ----
        "placeholder.game_dir": "Select the folder containing left4dead2...",
        "placeholder.vpk_name": "e.g. my_loadings",
        "placeholder.output_dir": "Leave empty to skip backup...",

        # ---- Checkboxes ----
        "checkbox.widescreen": "Generate widescreen versions for campaign screens (_widescreen.vtf)",
        "checkbox.auto_pack": "Pack into a VPK and install to Addons after generating",

        # ---- Widescreen note ----
        "widescreen.note_on": (
            "Enabled. Generates an additional 2048×1024 widescreen loading screen "
            "for each campaign, suitable for non-4:3 aspect ratio displays."
        ),
        "widescreen.note_off": (
            "Disabled. Campaign loading screens will only be generated at 1024×1024. "
            "If you use a widescreen monitor such as 16:9, 16:10, or 21:9, "
            "the loading screens may be stretched. Enabling this option is recommended."
        ),

        # ---- Cards ----
        "card.safehouse": "Safehouse",
        "card.default": "Default",
        "card.addon_image": "Addon Thumbnail",
        "card.safehouse.tip": "Background for the safehouse transition screen.\nWill be cropped to 2048×1024.",
        "card.default.tip": "Background shown when connecting to a server.\nWill be cropped to 1024×1024 (game only reads this size).",
        "card.addon_image.tip": "Icon shown in the in-game Addons menu. Cropped to 128×128.",
        "card.click_to_select": "Click to select",
        "card.clear_tip": "Clear this image",
        "card.pick_title": "Select image for {name}",
        "card.file_filter": "Image files (*.png *.jpg *.jpeg *.bmp *.webp *.tga *.gif)",

        # ---- Campaign dialog ----
        "campaign_dialog.title": "Campaign Loading Screens",
        "campaign_dialog.help": "Click any card to select/replace an image; click × to clear.",
        "campaign_dialog.count": "{n} / {total} selected",

        # ---- Campaigns ----
        "campaign.c1": "Dead Center",
        "campaign.c2": "Dark Carnival",
        "campaign.c3": "Swamp Fever",
        "campaign.c4": "Hard Rain",
        "campaign.c5": "The Parish",
        "campaign.c6": "The Passing",
        "campaign.c7": "The Sacrifice",
        "campaign.c8": "Crash Course",
        "campaign.c9": "Death Toll",
        "campaign.c10": "Dead Air",
        "campaign.c11": "Blood Harvest",
        "campaign.c12": "No Mercy",
        "campaign.c13": "Cold Stream",
        "campaign.c14": "The Last Stand",

        # ---- About ----
        "about.title": "About",
        "about.body": "Customize loading screens for Left 4 Dead 2, and pack everything into a VPK installed to the addons folder.",
        "about.author_label": "Author: ",
        "about.log_label": "Log file: ",

        # ---- Message box titles ----
        "msg.info_title": "Notice",
        "msg.warn_title": "Warning",
        "msg.done_title": "Done",
        "msg.game_running_title": "Game is running",

        # ---- Messages ----
        "msg.no_image_selected": "Please select at least one image for a campaign, safehouse background, default loading screen, or addon thumbnail.",
        "msg.game_dir_invalid": (
            "Could not locate the game directory (gameinfo.txt).\n"
            "Please select the Left 4 Dead 2 root folder or the left4dead2 folder."
        ),
        "msg.vtex_not_found": "vtex.exe not found in the game directory.",
        "msg.vpk_not_found": "vpk.exe not found; cannot pack.",
        "msg.vpk_name_empty": "Please enter a VPK filename.",
        "msg.game_running_body": (
            "Left 4 Dead 2 is currently running.\n\n"
            "Overwriting the VPK while the game is running may cause:\n"
            "· File lock, write failures\n"
            "· Game not picking up new content until restart\n\n"
            "It is recommended to quit the game first. Continue anyway?"
        ),
        "msg.game_running_repack_body": (
            "Left 4 Dead 2 is currently running.\n\n"
            "Overwriting the VPK while the game is running may cause file locks "
            "or prevent the game from reading new content.\n"
            "It is recommended to quit the game first. Continue anyway?"
        ),
        "msg.output_dir_invalid": (
            "Please specify an existing \"Source Files Folder\" first.\n\n"
            "It should contain top-level folders such as materials/."
        ),
        "msg.output_dir_empty": "The source folder is empty — nothing to pack.",
        "msg.cannot_open": "Cannot open: {err}",
        "msg.log_not_generated": "Log file has not been created yet.",

        # ---- Status ----
        "status.starting": "Starting...",
        "status.repacking": "Repacking...",
        "status.done": "Done",
        "status.failed": "Failed",
        "status.repack_done": "Repack complete",
        "status.repack_failed": "Repack failed",

        # ---- Progress ----
        "progress.begin": "Processing {n} task(s) in parallel ({workers} threads)...",
        "progress.task_done": "Done {done}/{total}: {name}",
        "progress.task_fail": "Failed {done}/{total}: {name}",
        "progress.addon_image": "Generating addon thumbnail addonimage.jpg...",
        "progress.addon_image_fail": "Addon thumbnail failed: {err}",
        "progress.res": "Generating resource/ui/transitionstatssurvivor.res...",
        "progress.addoninfo": "Generating addoninfo.txt...",
        "progress.copy_sources": "Copying source files to output folder...",
        "progress.pack_vpk": "Packing VPK...",

        "task.safehouse": "Safehouse background",
        "task.default": "Default loading screen",

        # ---- Result ----
        "result.success": "Generation complete!",
        "result.summary_content": "Contents: {summary}",
        "result.summary_files": "Files generated: {n}",
        "result.addoninfo_line": "📄 addoninfo.txt generated (version = {version})",
        "result.res_line": "📄 resource/ui/transitionstatssurvivor.res generated",
        "result.addon_image_line": "🖼️ addonimage.jpg generated (128×128, addon menu thumbnail)",
        "result.addon_image_fail_line": "⚠️ Addon thumbnail not generated: {err}",
        "result.output_dir_line": "Source backup folder: ",
        "result.vpk_installed_line": "✅ VPK installed to: ",
        "result.summary_campaigns": "{n} campaign(s)",
        "result.summary_safehouse": "safehouse background",
        "result.summary_default": "default loading screen",
        "result.summary_none": "none",

        "result.error_title": "Error: {err}",
        "result.error_log": "See log for details: ",

        "result.repack_success": "✅ Repack complete!",
        "result.repack_src": "Source folder: {path}",
        "result.repack_files": "Files: {n}",
        "result.repack_version": "addonversion: {version}",

        # ---- Errors ----
        "error.image_read": (
            "Cannot read image \"{name}\". "
            "Possible reasons: corrupted file or unsupported format. ({err})"
        ),
        "error.tasks_failed_header": "The following tasks failed:",
        "error.vtex_failed": "vtex.exe compile failed: {name}",
        "error.vpk_pack_failed": "VPK packing failed; {name} was not produced",
        "error.command": "Command: ",
        "error.stdout": "STDOUT:",
        "error.stderr": "STDERR:",
    },
}

_current_language = DEFAULT_LANGUAGE
_listeners: list[Callable[[], None]] = []


def get_language() -> str:
    return _current_language


def set_language(lang: str) -> None:
    """切换当前语言。若与当前语言相同则不做任何事。"""
    global _current_language
    if lang not in _TRANSLATIONS:
        lang = DEFAULT_LANGUAGE
    if lang == _current_language:
        return
    _current_language = lang
    for cb in list(_listeners):
        try:
            cb()
        except Exception:
            pass


def add_listener(cb: Callable[[], None]) -> None:
    _listeners.append(cb)


def remove_listener(cb: Callable[[], None]) -> None:
    try:
        _listeners.remove(cb)
    except ValueError:
        pass


def tr(key: str, **fmt) -> str:
    """取当前语言的文案，可选 format 参数。

    找不到 key 时回退到默认语言；再找不到就返回 key 本身，方便排查漏翻。
    """
    table = _TRANSLATIONS.get(_current_language)
    text = table.get(key) if table else None
    if text is None:
        text = _TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key)
    if fmt:
        try:
            text = text.format(**fmt)
        except Exception:
            pass
    return text

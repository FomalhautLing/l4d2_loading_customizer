// ==================== 常量 ====================
export const APP_VERSION = '0.0.1'
export const DEFAULT_VPK_NAME = 'my_loadings'
export const STANDARD_W = 1024, STANDARD_H = 1024
export const WIDESCREEN_W = 2048, WIDESCREEN_H = 1024
export const ADDON_IMG_SIZE = 128

// ==================== 战役 ====================
export interface Campaign { i18nKey: string; internal: string }

export const CAMPAIGNS: Campaign[] = [
    { i18nKey: 'campaign.c1',  internal: 'campaign1' },
    { i18nKey: 'campaign.c2',  internal: 'darkcarnival' },
    { i18nKey: 'campaign.c3',  internal: 'swampfever' },
    { i18nKey: 'campaign.c4',  internal: 'campaign4' },
    { i18nKey: 'campaign.c5',  internal: 'theparish' },
    { i18nKey: 'campaign.c6',  internal: 'thepassing' },
    { i18nKey: 'campaign.c7',  internal: 'the_sacrifice_standard' },
    { i18nKey: 'campaign.c8',  internal: 'crashcourse' },
    { i18nKey: 'campaign.c9',  internal: 'deathtoll' },
    { i18nKey: 'campaign.c10', internal: 'deadair' },
    { i18nKey: 'campaign.c11', internal: 'bloodharvest' },
    { i18nKey: 'campaign.c12', internal: 'nomercy' },
    { i18nKey: 'campaign.c13', internal: 'coldstream' },
    { i18nKey: 'campaign.c14', internal: 'laststand' },
]

// 简易显示名，仅供 UI
export const CAMPAIGN_LABEL: Record<string, string> = {
    campaign1: 'No Mercy', darkcarnival: 'Dark Carnival', swampfever: 'Swamp Fever',
    campaign4: 'Hard Rain', theparish: 'The Parish', thepassing: 'The Passing',
    the_sacrifice_standard: 'The Sacrifice', crashcourse: 'Crash Course',
    deathtoll: 'Death Toll', deadair: 'Dead Air', bloodharvest: 'Blood Harvest',
    nomercy: 'No Mercy (L4D1)', coldstream: 'Cold Stream', laststand: 'The Last Stand',
}

// ==================== 文本模板 ====================
export function makeVmtSource(texPath: string): string {
    return `UnlitGeneric
{
    $translucent 1
    $basetexture "${texPath}"
    $vertexcolor 1
    $vertexalpha 1
    $no_fullbright 1
    $ignorez 1
    $additive 0
}
`
}

export function makeAddonInfoSource(opts: {
    version: string; title: string; author?: string; description: string
}): string {
    return `"AddonInfo"
{
	addonversion		"${opts.version}"
	addontitle			"${opts.title}"
	addonauthor			"${opts.author ?? 'Loading Customizer'}"
	addonDescription	"${opts.description}"
	addonContent_Skin	1
}
`
}

export const RES_CONTENT = `"Resource/UI/TransitionStatsSurvivor.res"
{
	"transition_stats" { "ControlName" "CTransitionStatsPanel" "fieldName" "transition_stats" "xpos" "0" "ypos" "0" "wide" "f0" "tall" "f0" "autoResize" "0" "pinCorner" "0" "visible" "1" "enabled" "1" "tabPosition" "0" "statpanel_y_in_vsmode" "220" }
	"HeaderBackground" { "ControlName" "Panel" "fieldName" "HeaderBackground" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
	"HeaderBorder" { "ControlName" "Panel" "fieldName" "HeaderBorder" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
	"ClockIcon" { "ControlName" "CIconPanel" "fieldName" "ClockIcon" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
	"Splat" { "ControlName" "ImagePanel" "fieldName" "Splat" "xpos" "0" "ypos" "0" "zpos" "-1" "wide" "f0" "tall" "f0" "visible" "1" "enabled" "1" "scaleImage" "1" "autoResize" "1" "pinCorner" "1" "image" "common/loading_background" }
	"LoadingText_Custom" { "ControlName" "Label" "fieldName" "LoadingText_Custom" "xpos" "c-40" "ypos" "20" "zpos" "5" "wide" "120" "tall" "40" "autoResize" "1" "pinCorner" "0" "visible" "1" "enabled" "1" "tabPosition" "0" "Font" "SurvivalNumbers" "labelText" "Loading" "textAlignment" "west" "usetitlesafe" "1" }
	"LoadingText" { "ControlName" "Label" "fieldName" "CheckpointCleared" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
	"CheckpointCleared" { "ControlName" "Label" "fieldName" "CheckpointCleared" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
	"NextMap" { "ControlName" "Label" "fieldName" "NextMap" "xpos" "c-250" "ypos" "75" "wide" "500" "tall" "12" "autoResize" "0" "pinCorner" "0" "visible" "1" "enabled" "1" "textAlignment" "center" "dulltext" "0" "brighttext" "0" "wrap" "0" "fgcolor_override" "MediumGray" "font" "Default" "usetitlesafe" "1" }
	"SurvivorHighlightStatsPanel" { "ControlName" "DontAutoCreate" "fieldName" "SurvivorHighlightStatsPanel" "xpos" "c-220" "ypos" "125" "wide" "440" "tall" "190" "autoResize" "0" "pinCorner" "0" "visible" "1" "enabled" "1" "tabPosition" "0" "autoresize" "0" "paintbackground" "0" }
	"CVersusModeResults" { "ControlName" "CVersusModeResults" "fieldName" "VersusModeResults" "xpos" "c-182" "ypos" "115" "wide" "364" "tall" "120" "visible" "1" "enabled" "1" }
	"FooterBackground" { "ControlName" "Panel" "fieldName" "FooterBackground" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
	"FooterBorder" { "ControlName" "Panel" "fieldName" "FooterBorder" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
	"TipPanel" { "fieldName" "TipPanel" "wide" "0" "tall" "0" "visible" "0" "enabled" "0" }
}
`

// UI 中特殊的槽位 key
export const DEFAULT_KEY = 'loadingscreen_default'
export const SAFEHOUSE_KEY = 'safehouse_bg'
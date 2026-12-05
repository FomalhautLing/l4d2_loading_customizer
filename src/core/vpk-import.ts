import {type VImageData, Vtf} from 'vtf-js'
import 'vtf-js/addons/compress/fflate'
import {parseVpk} from './vpk'
import {CAMPAIGNS, DEFAULT_KEY, SAFEHOUSE_KEY} from './templates'

export interface ImportedSlot {
    key: string
    url: string
    img: HTMLImageElement
    fileName: string
}

export interface ImportedAddonInfo {
    title?: string
    author?: string
    description?: string
    version?: string
}

export interface ImportedAddonImage {
    url: string
    img: HTMLImageElement
}

export interface ImportResult {
    slots: ImportedSlot[]
    addon: ImportedAddonInfo
    addonImage?: ImportedAddonImage
}

/** 从 VPK 文件名反推槽位 key */
function guessSlotKey(vpkPath: string): string | null {
    const base = vpkPath.split('/').pop() ?? ''
    let name = base.replace(/\.(vtf|vmt)$/i, '')
    name = name.replace(/_widescreen$/i, '')

    if (name === 'loading_background') return SAFEHOUSE_KEY
    if (name === 'loadingscreen_default') return DEFAULT_KEY

    const m = name.match(/^loadingscreen_(.+)$/i)
    if (!m) return null
    const internal = m[1] ?? null
    // The Sacrifice 的宽屏文件名不带 _standard，归一到同一槽位
    if (internal === 'the_sacrifice') return 'the_sacrifice_standard'
    return CAMPAIGNS.some((c) => c.internal === internal) ? internal : null
}

/** 极简 KeyValues 解析：提取 addoninfo.txt 中的字段 */
function parseAddonInfo(text: string): ImportedAddonInfo {
    const result: ImportedAddonInfo = {}
    // 匹配 `key "value"` 或 `"key" "value"`
    const re = /^\s*"?([A-Za-z0-9_]+)"?\s+"([^"]*)"/gm
    let m: RegExpExecArray | null
    while ((m = re.exec(text)) !== null) {
        const key = m[1].toLowerCase()
        const val = m[2]
        if (key === 'addontitle') result.title = val
        else if (key === 'addonauthor') result.author = val
        else if (key === 'addondescription') result.description = val
        else if (key === 'addonversion') result.version = val
    }
    return result
}

async function vtfToImage(vtfBytes: Uint8Array): Promise<{ img: HTMLImageElement; url: string }> {
    // slice() 创建独立 buffer，避免读到 VPK 文件头
    const vtf = await Vtf.decode(vtfBytes.slice().buffer)

    const container = vtf.body
    if (!container) throw new Error('VTF 解码结果中缺少图像数据容器')

    const slice = container.getImage(0, 0, 0, 0)
    if (!slice) throw new Error('VTF 中没有可读取的 mipmap 0 图像')

    const width = slice.width
    const height = slice.height
    if (!width || !height) throw new Error(`VTF 尺寸无效：${width} × ${height}`)

    const rgba: VImageData<Uint8Array<ArrayBuffer>> = slice.convert(Uint8Array)
    const clamped = new Uint8ClampedArray(rgba.data)

    const canvas = document.createElement('canvas')
    canvas.width = width
    canvas.height = height
    const ctx = canvas.getContext('2d')!
    ctx.putImageData(new ImageData(clamped, width, height), 0, 0)

    const blob = await new Promise<Blob>((resolve) => canvas.toBlob((b) => resolve(b!), 'image/png'))
    const url = URL.createObjectURL(blob)
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
        const el = new Image()
        el.onload = () => resolve(el)
        el.onerror = reject
        el.src = url
    })
    return {img, url}
}

export async function importFromVpk(file: File): Promise<ImportResult> {
    const buf = new Uint8Array(await file.arrayBuffer())
    const entries = parseVpk(buf)

    // ---------- 解析 addoninfo.txt ----------
    let addon: ImportedAddonInfo = {}
    const addonInfoEntry = entries.find(
        (e) => e.path.toLowerCase() === 'addoninfo.txt',
    )
    if (addonInfoEntry) {
        try {
            const text = new TextDecoder().decode(addonInfoEntry.data)
            addon = parseAddonInfo(text)
            console.log('[importFromVpk] addoninfo:', addon)
        } catch (err) {
            console.warn('[importFromVpk] addoninfo.txt 解析失败', err)
        }
    } else {
        console.warn('[importFromVpk] VPK 中没有 addoninfo.txt')
    }

    // ---------- 解析 addonimage.jpg ----------
    let addonImage: ImportedAddonImage | undefined
    const addonImageEntry = entries.find(
        (e) => e.path.toLowerCase() === 'addonimage.jpg',
    )
    if (addonImageEntry) {
        try {
            const blob = new Blob([addonImageEntry.data.slice()], { type: 'image/jpeg' })
            const url = URL.createObjectURL(blob)
            const img = await new Promise<HTMLImageElement>((resolve, reject) => {
                const el = new Image()
                el.onload = () => resolve(el)
                el.onerror = reject
                el.src = url
            })
            addonImage = {url, img}
        } catch (err) {
            console.warn('[importFromVpk] addonimage.jpg 解码失败', err)
        }
    }

    // ---------- 解析所有 VTF ----------
    const vtfs = entries.filter(
        (e) => e.path.toLowerCase().endsWith('.vtf') && e.path.toLowerCase().includes('materials/vgui/'),
    )

    const slots = new Map<string, ImportedSlot>()
    const wideFirst = new Map<string, ImportedSlot>()

    for (const entry of vtfs) {
        const key = guessSlotKey(entry.path)
        if (!key) continue
        try {
            const {img, url} = await vtfToImage(entry.data)
            const slot: ImportedSlot = {key, url, img, fileName: entry.path.split('/').pop() ?? ''}
            const isWide = entry.path.toLowerCase().includes('_widescreen')
            if (isWide) wideFirst.set(key, slot)
            else if (!wideFirst.has(key)) slots.set(key, slot)
        } catch (err) {
            console.warn(`[importFromVpk] 跳过无法解码的 VTF：${entry.path}`, err)
        }
    }
    for (const [k, s] of wideFirst) slots.set(k, s)

    return {slots: Array.from(slots.values()), addon, addonImage}
}
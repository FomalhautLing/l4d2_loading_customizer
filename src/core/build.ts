import {VCollection, VFilters, VFormats, VImageData, Vtf} from 'vtf-js'
import 'vtf-js/addons/squish'
import 'vtf-js/addons/compress/fflate'
import {zipSync} from 'fflate'
import {buildVpk, type VpkInputFile} from './vpk'
import {
    ADDON_IMG_SIZE,
    CAMPAIGN_LABEL,
    CAMPAIGNS,
    DEFAULT_KEY,
    makeAddonInfoSource,
    makeVmtSource,
    RES_CONTENT,
    SAFEHOUSE_KEY,
    STANDARD_H,
    STANDARD_W,
    WIDESCREEN_H,
    WIDESCREEN_W,
} from './templates'

export {CAMPAIGNS, CAMPAIGN_LABEL, DEFAULT_KEY, SAFEHOUSE_KEY}
export {DEFAULT_VPK_NAME} from './templates'

// ==================== 图像处理 ====================
export function loadImageFromFile(file: File): Promise<HTMLImageElement> {
    return new Promise((resolve, reject) => {
        const url = URL.createObjectURL(file)
        const img = new Image()
        img.onload = () => {
            URL.revokeObjectURL(url);
            resolve(img)
        }
        img.onerror = (e) => {
            URL.revokeObjectURL(url);
            reject(e)
        }
        img.src = url
    })
}

export function cropToCanvas(img: HTMLImageElement, w: number, h: number): HTMLCanvasElement {
    const canvas = document.createElement('canvas')
    canvas.width = w;
    canvas.height = h
    const ctx = canvas.getContext('2d', {willReadFrequently: true})!
    const scale = Math.max(w / img.width, h / img.height)
    const dw = img.width * scale, dh = img.height * scale
    ctx.drawImage(img, (w - dw) / 2, (h - dh) / 2, dw, dh)
    return canvas
}

export async function makeAddonJpeg(
    img: HTMLImageElement, size = ADDON_IMG_SIZE, quality = 0.9,
): Promise<Uint8Array> {
    const canvas = document.createElement('canvas')
    canvas.width = canvas.height = size
    const ctx = canvas.getContext('2d')!
    const s = Math.min(img.width, img.height)
    ctx.drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, size, size)
    const blob = await new Promise<Blob>((resolve) =>
        canvas.toBlob((b) => resolve(b!), 'image/jpeg', quality),
    )
    return new Uint8Array(await blob.arrayBuffer())
}

// ==================== VTF 编码 ====================
export async function encodeVtf(
    imageData: ImageData,
    format: VFormats,
): Promise<Uint8Array> {
    const vImg = new VImageData(
        new Uint8Array(imageData.data.buffer),
        imageData.width,
        imageData.height,
    )
    const frames = VCollection.fromFrames([vImg], {mips: -1})
    frames.generateMips(VFilters.NICE)
    const vtf = new Vtf(frames, {version: 4, format: format})
    const encoded = await vtf.encode()
    return encoded instanceof Uint8Array ? encoded : new Uint8Array(encoded as ArrayBuffer)
}

// ==================== 文本资源 ====================
const enc = new TextEncoder()
export const makeVmt = (texPath: string) => enc.encode(makeVmtSource(texPath))
export const makeAddonInfo = (o: { version: string; title: string; author?: string; description: string }) =>
    enc.encode(makeAddonInfoSource(o))
export const makeRes = () => enc.encode(RES_CONTENT)

// ==================== 收集文件 ====================
export interface BuildOptions {
    addonTitle: string
    addonAuthor?: string
    addonDescription: string
    addonVersion?: string
    /** 用作 addonimage.jpg 的源图 */
    addonImage: HTMLImageElement
    /** 自定义 addon 头图，优先于 addonImage */
    customAddonImage?: HTMLImageElement
    /**
     * 槽位 → 图像
     * key 为战役 internal 名，或 DEFAULT_KEY / SAFEHOUSE_KEY
     * 只有存在的 key 才会被写入 VPK
     */
    posters: Record<string, HTMLImageElement | undefined>
    /** 每完成一个 VTF 编码回调一次 */
    onProgress?: (done: number, total: number) => void
}

function assertU8(path: string, data: unknown): Uint8Array {
    if (data instanceof Uint8Array) return data
    console.warn(`[collectFiles] ${path} 不是 Uint8Array，已强制转换`, data)
    if (data instanceof ArrayBuffer) return new Uint8Array(data)
    if (ArrayBuffer.isView(data)) {
        return new Uint8Array(data.buffer, data.byteOffset, data.byteLength)
    }
    throw new Error(`[collectFiles] ${path} 无法转换为 Uint8Array`)
}

async function collectFiles(opts: BuildOptions): Promise<Map<string, Uint8Array>> {
    const files = new Map<string, Uint8Array>()
    const onProgress = opts.onProgress

    // 统计需要生成的 VTF 数量（addoninfo / addonimage / res 很快，不计入）
    let total = 0
    for (const [key, img] of Object.entries(opts.posters)) {
        if (!img) continue
        if (key === 'the_sacrifice_standard') total += 2
        else if (key === DEFAULT_KEY || key === SAFEHOUSE_KEY) total += 1
        else total += 2
    }
    let done = 0
    const tick = async () => {
        done++
        onProgress?.(done, total)
        // setTimeout(0) 让出宏任务队列，浏览器有机会重绘文字和进度条
        await new Promise<void>((resolve) => setTimeout(resolve, 0))
    }

    files.set('addoninfo.txt', assertU8('addoninfo.txt', makeAddonInfo({
        version: opts.addonVersion ?? '1.0',
        title: opts.addonTitle,
        author: opts.addonAuthor,
        description: opts.addonDescription,
    })))

    const addonSrc = opts.customAddonImage ?? opts.addonImage
    files.set('addonimage.jpg', assertU8('addonimage.jpg', await makeAddonJpeg(addonSrc)))
    files.set('resource/ui/transitionstatssurvivor.res', assertU8('res', makeRes()))

    async function addMaterial(
        texPath: string, img: HTMLImageElement, w: number, h: number,
    ) {
        const canvas = cropToCanvas(img, w, h)
        const imageData = canvas.getContext('2d')!.getImageData(0, 0, w, h)
        const vtf = await encodeVtf(imageData, VFormats.DXT5)
        files.set(`materials/${texPath}.vtf`, assertU8(`${texPath}.vtf`, vtf))
        files.set(`materials/${texPath}.vmt`, assertU8(`${texPath}.vmt`, makeVmt(texPath)))
        await tick()
    }

    for (const [key, img] of Object.entries(opts.posters)) {
        if (!img) continue
        if (key === DEFAULT_KEY) {
            // 默认连接背景只支持 1024×1024
            await addMaterial('vgui/loadingscreen_default', img, STANDARD_W, STANDARD_H)
        } else if (key === SAFEHOUSE_KEY) {
            await addMaterial('vgui/common/loading_background', img, WIDESCREEN_W, WIDESCREEN_H)
        } else if (key === 'the_sacrifice_standard') {
            // The Sacrifice 命名特殊：宽屏 = loadingscreen_the_sacrifice（不带 _standard），
            // 窄屏 = loadingscreen_the_sacrifice_standard
            await addMaterial('vgui/loadingscreen_the_sacrifice', img, WIDESCREEN_W, WIDESCREEN_H)
            await addMaterial('vgui/loadingscreen_the_sacrifice_standard', img, STANDARD_W, STANDARD_H)
        } else {
            // 战役：宽屏 + 窄屏
            await addMaterial(`vgui/loadingscreen_${key}_widescreen`, img, WIDESCREEN_W, WIDESCREEN_H)
            await addMaterial(`vgui/loadingscreen_${key}`, img, STANDARD_W, STANDARD_H)
        }
    }

    return files
}

// ==================== 输出 ====================
export async function buildAddonZip(opts: BuildOptions): Promise<Blob> {
    const files = await collectFiles(opts)
    const input: Record<string, Uint8Array> = {}
    for (const [path, data] of files) input[path] = data
    const zipped = zipSync(input, {level: 6})
    return new Blob([zipped], {type: 'application/zip'})
}

export async function buildAddonVpk(opts: BuildOptions): Promise<Blob> {
    const files = await collectFiles(opts)
    const input: VpkInputFile[] = []
    for (const [path, data] of files) input.push({path, data})
    return buildVpk(input)
}
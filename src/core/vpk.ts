const VPK_MAGIC = 0x55aa1234
const VPK_VERSION = 1

export interface VpkInputFile {
    path: string;
    data: Uint8Array
}

interface ParsedFile {
    ext: string;
    dir: string;
    name: string;
    data: Uint8Array;
    crc: number;
    offset: number
}

// ---------- CRC32 ----------
const crcTable = new Uint32Array(256)

for (let i = 0; i < 256; i++) {
    let c = i
    for (let j = 0; j < 8; j++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1
    crcTable[i] = c >>> 0
}

function crc32(data: Uint8Array): number {
    let crc = 0xffffffff
    for (let i = 0; i < data.length; i++) crc = crcTable[(crc ^ data[i]) & 0xff] ^ (crc >>> 8)
    return (crc ^ 0xffffffff) >>> 0
}

// ---------- 写入工具 ----------
function writeStr(out: number[], s: string) {
    for (let i = 0; i < s.length; i++) out.push(s.charCodeAt(i) & 0xff)
    out.push(0)
}

function writeU32(out: number[], v: number) {
    out.push(v & 0xff, (v >>> 8) & 0xff, (v >>> 16) & 0xff, (v >>> 24) & 0xff)
}

function writeU16(out: number[], v: number) {
    out.push(v & 0xff, (v >>> 8) & 0xff)
}

function parsePath(full: string) {
    const p = full.replace(/\\/g, '/').replace(/^\/+/, '')
    const slash = p.lastIndexOf('/')
    const dir = slash >= 0 ? p.slice(0, slash) : ''
    const fname = slash >= 0 ? p.slice(slash + 1) : p
    const dot = fname.lastIndexOf('.')
    return {
        ext: (dot >= 0 ? fname.slice(dot + 1) : '').toLowerCase(),
        name: dot >= 0 ? fname.slice(0, dot) : fname,
        dir,
    }
}

/**
 * 生成 VPK v1（单文件，数据内嵌，archiveIndex = 0x7FFF）。
 * 树结构：ext → dir → file 三级嵌套，每层用空字符串结束；条目用 0xFFFF 结束。
 */
export function buildVpk(files: VpkInputFile[]): Blob {
    const parsed: ParsedFile[] = files.map((f) => {
        const {ext, dir, name} = parsePath(f.path)
        return {ext, dir, name, data: f.data, crc: crc32(f.data), offset: 0}
    })

    // ext -> dir -> files
    const extMap = new Map<string, Map<string, ParsedFile[]>>()
    for (const pf of parsed) {
        if (!extMap.has(pf.ext)) extMap.set(pf.ext, new Map())
        const d = extMap.get(pf.ext)!
        if (!d.has(pf.dir)) d.set(pf.dir, [])
        d.get(pf.dir)!.push(pf)
    }

    // 分配偏移，拼接数据
    let offset = 0
    const fileData: number[] = []
    for (const dmap of extMap.values())
        for (const list of dmap.values())
            for (const pf of list) {
                pf.offset = offset
                for (let i = 0; i < pf.data.length; i++) fileData.push(pf.data[i])
                offset += pf.data.length
            }

    // 构建树
    const tree: number[] = []
    for (const [ext, dmap] of extMap) {
        writeStr(tree, ext)
        for (const [dir, list] of dmap) {
            writeStr(tree, dir === '' ? ' ' : dir)
            for (const pf of list) {
                writeStr(tree, pf.name)
                writeU32(tree, pf.crc)
                writeU16(tree, 0)            // preloadBytes
                writeU16(tree, 0x7fff)       // archiveIndex：0x7FFF = 内嵌本文件
                writeU32(tree, pf.offset)
                writeU32(tree, pf.data.length)
                writeU16(tree, 0xffff)       // 条目终止
            }
            writeStr(tree, '')             // 该目录文件列表结束
        }
        writeStr(tree, '')               // 该扩展名路径列表结束
    }
    writeStr(tree, '')                 // 树结束（空扩展名）—— 不要再写 0xFFFF

    // 组装
    const header: number[] = []
    writeU32(header, VPK_MAGIC)
    writeU32(header, VPK_VERSION)
    writeU32(header, tree.length)

    const total = new Uint8Array(header.length + tree.length + fileData.length)
    total.set(header, 0)
    total.set(tree, header.length)
    total.set(fileData, header.length + tree.length)
    return new Blob([total], {type: 'application/octet-stream'})
}

// ---------- 读取端：VPK v1 解析 ----------
export interface VpkExtractedFile {
    path: string
    data: Uint8Array
}

function readU16(buf: Uint8Array, pos: number): number {
    return buf[pos] | (buf[pos + 1] << 8)
}

function readU32(buf: Uint8Array, pos: number): number {
    return (buf[pos] | (buf[pos + 1] << 8) | (buf[pos + 2] << 16) | (buf[pos + 3] << 24)) >>> 0
}

function readStr(buf: Uint8Array, pos: number): { str: string; next: number } {
    let end = pos
    while (end < buf.length && buf[end] !== 0) end++
    return {str: new TextDecoder().decode(buf.subarray(pos, end)), next: end + 1}
}

/**
 * 解析 VPK v1（单文件、archiveIndex=0x7FFF），返回所有内嵌文件。
 * 如果 archiveIndex !== 0x7FFF，说明文件在分卷 _000.vpk 中，本函数不支持。
 */
export function parseVpk(buf: Uint8Array): VpkExtractedFile[] {
    const magic = readU32(buf, 0)
    if (magic !== VPK_MAGIC) throw new Error('不是有效的 VPK 文件（magic 不匹配）')
    const version = readU32(buf, 4)
    if (version !== VPK_VERSION) throw new Error(`不支持的 VPK 版本：${version}`)
    const treeSize = readU32(buf, 8)
    const treeStart = 12
    const treeEnd = treeStart + treeSize
    const dataStart = treeEnd

    console.log('[parseVpk] header:', {
        magic: '0x' + magic.toString(16),
        version,
        treeSize,
        dataStart,
        fileSize: buf.length,
    })

    const files: VpkExtractedFile[] = []
    let pos = treeStart
    let entryCount = 0

    const hex = (a: Uint8Array) =>
        Array.from(a.subarray(0, 8)).map((b) => b.toString(16).padStart(2, '0')).join(' ')

    while (pos < treeEnd) {
        const { str: ext, next: p1 } = readStr(buf, pos)
        if (!ext) { pos = p1; break }
        pos = p1

        while (true) {
            const { str: dir, next: p2 } = readStr(buf, pos)
            pos = p2
            if (!dir) break

            while (true) {
                const { str: name, next: p3 } = readStr(buf, pos)
                pos = p3
                if (!name) break

                const crc = readU32(buf, pos); pos += 4
                const preloadBytes = readU16(buf, pos); pos += 2
                const archiveIndex = readU16(buf, pos); pos += 2
                const offset = readU32(buf, pos); pos += 4
                const length = readU32(buf, pos); pos += 4
                const terminator = readU16(buf, pos); pos += 2
                if (terminator !== 0xffff) throw new Error(`VPK 条目终止符异常（${name}）`)
                if (archiveIndex !== 0x7fff) throw new Error(`文件 ${dir}/${name}.${ext} 位于分卷中，暂不支持`)

                // 读取并跳过 preload 字节
                const preloadData = buf.subarray(pos, pos + preloadBytes)
                pos += preloadBytes

                const dataOffset = dataStart + offset
                const fileData = buf.subarray(dataOffset, dataOffset + length)

                let fullData: Uint8Array
                if (preloadBytes > 0) {
                    fullData = new Uint8Array(preloadBytes + length)
                    fullData.set(preloadData, 0)
                    fullData.set(fileData, preloadBytes)
                } else {
                    fullData = fileData
                }

                // VPK v1 用 " "（单个空格）表示根目录；空字符串在树里表示目录列表结束
                const isRoot = !dir || dir === ' '
                const filePath = isRoot ? `${name}.${ext}` : `${dir}/${name}.${ext}`
                files.push({ path: filePath, data: fullData })

                if (entryCount < 3) {
                    console.log('[parseVpk] entry:', {
                        path: filePath,
                        preloadBytes,
                        offset,
                        length,
                        dataStartPlusOffset: dataOffset,
                        bytesAtRelative: hex(buf.subarray(dataOffset, dataOffset + 8)),
                        bytesAtAbsolute: hex(buf.subarray(offset, offset + 8)),
                    })
                }
                entryCount++
            }
        }
    }

    return files
}
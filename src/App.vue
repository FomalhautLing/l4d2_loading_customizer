<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import {
  buildAddonVpk,
  buildAddonZip,
  CAMPAIGN_LABEL,
  CAMPAIGNS,
  DEFAULT_KEY,
  DEFAULT_VPK_NAME,
  loadImageFromFile,
  SAFEHOUSE_KEY,
} from './core/build'
import { importFromVpk } from './core/vpk-import'
import ImageSlot from '@/ImageSlot.vue'
import TopProgress from '@/TopProgress.vue'
import Footer from '@/Footer.vue'

interface SlotState {
  url: string
  img: HTMLImageElement | null
  fileName: string
}

const progressActive = ref(false)
const progressValue = ref(0)

const emptySlot = (): SlotState => ({ url: '', img: null, fileName: '' })

const slots = reactive<Record<string, SlotState>>({})
for (const c of CAMPAIGNS) slots[c.internal] = emptySlot()
slots[DEFAULT_KEY] = emptySlot()
slots[SAFEHOUSE_KEY] = emptySlot()

const columns = ref(4)

// ---------- 响应式断点检测 ----------
const isNarrow = ref(false)
function updateNarrow() {
  isNarrow.value = window.innerWidth < 560
}
onMounted(() => {
  updateNarrow()
  window.addEventListener('resize', updateNarrow)
})
onUnmounted(() => {
  window.removeEventListener('resize', updateNarrow)
})

// ---------- 上传与清除 ----------
async function handleUpload(key: string, file: File) {
  try {
    const img = await loadImageFromFile(file)
    if (slots[key].url) URL.revokeObjectURL(slots[key].url)
    slots[key] = { url: URL.createObjectURL(file), img, fileName: file.name }
  } catch {
    ElMessage.error('图片读取失败')
  }
  return false
}

function clearSlot(key: string) {
  if (slots[key].url) URL.revokeObjectURL(slots[key].url)
  slots[key] = emptySlot()
}

function clearAll() {
  for (const k of Object.keys(slots)) clearSlot(k)
  clearAddonImage()
}

// ---------- VPK 导入 ----------
const importing = ref(false)

async function handleVpkImport(file: File) {
  importing.value = true
  try {
    const result = await importFromVpk(file)
    if (result.slots.length === 0) {
      ElMessage.warning('VPK 中没有找到可识别的加载画面 VTF')
      return false
    }
    for (const s of result.slots) {
      if (slots[s.key]?.url) URL.revokeObjectURL(slots[s.key].url)
      slots[s.key] = { url: s.url, img: s.img, fileName: s.fileName }
    }
    if (result.addon.title) {
      addonTitle.value = result.addon.title
      vpkName.value = result.addon.title.replace(/[^\w-]+/g, '_')
    }
    if (result.addon.author) addonAuthor.value = result.addon.author
    if (result.addon.description) addonDescription.value = result.addon.description
    if (result.addonImage) {
      if (addonImageSlot.value.url) URL.revokeObjectURL(addonImageSlot.value.url)
      addonImageSlot.value = {
        url: result.addonImage.url,
        img: result.addonImage.img,
        fileName: 'addonimage.jpg',
      }
    }
    ElMessage.success(`从 VPK 中恢复了 ${result.slots.length} 个槽位`)
  } catch (err) {
    ElMessage.error(`VPK 导入失败：${(err as Error).message}`)
  } finally {
    importing.value = false
  }
  return false
}

const filledCount = computed(() => Object.values(slots).filter((s) => s.img).length)

// ---------- 预览对话框 ----------
const previewVisible = ref(false)
const previewKey = ref<string | null>(null)

const previewImage = computed(() =>
    previewKey.value ? (slots[previewKey.value]?.url ?? '') : '',
)
const previewTitle = computed(() => {
  const key = previewKey.value
  if (!key) return ''
  if (key === DEFAULT_KEY) return '默认连接背景'
  if (key === SAFEHOUSE_KEY) return '安全屋背景'
  return CAMPAIGN_LABEL[key] ?? key
})

function openPreview(key: string) {
  if (!slots[key]?.url) return
  previewKey.value = key
  previewVisible.value = true
}

function onDialogClosed() {
  previewKey.value = null
}

async function handleDialogReplace(file: File) {
  const key = previewKey.value
  if (!key) return false
  try {
    const img = await loadImageFromFile(file)
    if (slots[key].url) URL.revokeObjectURL(slots[key].url)
    slots[key] = { url: URL.createObjectURL(file), img, fileName: file.name }
    ElMessage.success('已替换')
  } catch {
    ElMessage.error('图片读取失败')
  }
  return false
}

function handleDialogClear() {
  if (!previewKey.value) return
  clearSlot(previewKey.value)
  previewVisible.value = false
}

const addonImageSlot = ref<SlotState>(emptySlot())

async function handleAddonImageUpload(file: File) {
  try {
    const img = await loadImageFromFile(file)
    if (addonImageSlot.value.url) URL.revokeObjectURL(addonImageSlot.value.url)
    addonImageSlot.value = { url: URL.createObjectURL(file), img, fileName: file.name }
  } catch {
    ElMessage.error('图片读取失败')
  }
  return false
}

function clearAddonImage() {
  if (addonImageSlot.value.url) URL.revokeObjectURL(addonImageSlot.value.url)
  addonImageSlot.value = emptySlot()
}

// ---------- 构建 ----------
const addonTitle = ref('My Loading Screens')
const addonAuthor = ref('Loading Customizer')
const addonDescription = ref('Custom loading screens')
const vpkName = ref(DEFAULT_VPK_NAME)

const generating = ref<'zip' | 'vpk' | null>(null)

async function prepareBlob() {
  const first = Object.values(slots).find((s) => s.img)!
  const posters: Record<string, HTMLImageElement> = {}
  for (const [k, s] of Object.entries(slots)) if (s.img) posters[k] = s.img
  return {
    addonTitle: addonTitle.value,
    addonAuthor: addonAuthor.value || undefined,
    addonDescription: addonDescription.value,
    addonImage: first.img!,
    customAddonImage: addonImageSlot.value.img ?? undefined,
    posters,
  } as const
}

async function buildZip() {
  if (filledCount.value === 0) return
  generating.value = 'zip'
  progressActive.value = true
  progressValue.value = 0

  await nextTick()
  await new Promise<void>((r) => requestAnimationFrame(() => r()))

  try {
    const opts = await prepareBlob()
    const blob = await buildAddonZip({
      ...opts,
      onProgress: (done, total) => {
        progressValue.value = Math.round((done / total) * 100)
      },
    })
    progressValue.value = 100
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${vpkName.value || DEFAULT_VPK_NAME}.zip`
    a.click()
    URL.revokeObjectURL(a.href)
    ElMessage.success('ZIP 已生成并开始下载')
  } catch (err) {
    ElMessage.error(`生成 ZIP 失败：${(err as Error).message}`)
  } finally {
    setTimeout(() => {
      progressActive.value = false
      progressValue.value = 0
    }, 400)
    generating.value = null
  }
}

async function buildVpk() {
  if (filledCount.value === 0) return
  generating.value = 'vpk'
  progressActive.value = true
  progressValue.value = 0

  await nextTick()
  await new Promise<void>((r) => requestAnimationFrame(() => r()))

  try {
    const opts = await prepareBlob()
    const blob = await buildAddonVpk({
      ...opts,
      onProgress: (done, total) => {
        progressValue.value = Math.round((done / total) * 100)
      },
    })
    progressValue.value = 100
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = `${vpkName.value || DEFAULT_VPK_NAME}.vpk`
    a.click()
    URL.revokeObjectURL(a.href)
    ElMessage.success('VPK 已生成并开始下载')
  } catch (err) {
    ElMessage.error(`生成 VPK 失败：${(err as Error).message}`)
  } finally {
    setTimeout(() => {
      progressActive.value = false
      progressValue.value = 0
    }, 400)
    generating.value = null
  }
}
</script>

<template>
  <TopProgress :active="progressActive" :progress="progressValue" />
  <div class="app">
    <h1>Loading Customizer · 客制化加载界面</h1>

    <el-card class="mb">
      <template #header>
        <div class="row">
          <span>快速操作</span>
          <div class="row-right">
            <el-upload
                :show-file-list="false"
                :before-upload="handleVpkImport"
                accept=".vpk"
                :disabled="importing"
            >
              <el-button :loading="importing" type="warning">导入 VPK</el-button>
            </el-upload>
            <el-button @click="clearAll">清空全部</el-button>
            <el-tag type="info">已填充 {{ filledCount }} 个槽位</el-tag>
          </div>
        </div>
      </template>
      <p class="hint">点击空槽位上传图片；点击已设置的图片可全屏预览，并在对话框里修改或清除。</p>
    </el-card>

    <el-card class="mb">
      <template #header>
        <div class="row">
          <span>战役加载画面</span>
          <el-radio-group v-model="columns" size="small" class="columns-selector">
            <el-radio-button :value="3">3 列</el-radio-button>
            <el-radio-button :value="4">4 列</el-radio-button>
            <el-radio-button :value="5">5 列</el-radio-button>
            <el-radio-button :value="6">6 列</el-radio-button>
          </el-radio-group>
        </div>
      </template>
      <div class="poster-grid" :style="{ '--cols': columns }">
        <div v-for="c in CAMPAIGNS" :key="c.internal" class="slot">
          <ImageSlot
              :url="slots[c.internal].url"
              empty-text="点击上传"
              @upload="(f: File) => handleUpload(c.internal, f)"
              @clear="clearSlot(c.internal)"
              @preview="openPreview(c.internal)"
          />
          <div class="slot-label">{{ CAMPAIGN_LABEL[c.internal] ?? c.internal }}</div>
        </div>
      </div>
    </el-card>

    <el-card class="mb">
      <template #header>特殊背景</template>
      <el-row :gutter="14">
        <el-col :xs="24" :sm="12">
          <ImageSlot
              :url="slots[DEFAULT_KEY].url"
              empty-text="点击上传（1024×1024）"
              aspect="21 / 9"
              @upload="(f: File) => handleUpload(DEFAULT_KEY, f)"
              @clear="clearSlot(DEFAULT_KEY)"
              @preview="openPreview(DEFAULT_KEY)"
          />
          <div class="slot-label">默认连接背景</div>
        </el-col>
        <el-col :xs="24" :sm="12">
          <ImageSlot
              :url="slots[SAFEHOUSE_KEY].url"
              empty-text="点击上传"
              aspect="21 / 9"
              @upload="(f: File) => handleUpload(SAFEHOUSE_KEY, f)"
              @clear="clearSlot(SAFEHOUSE_KEY)"
              @preview="openPreview(SAFEHOUSE_KEY)"
          />
          <div class="slot-label">安全屋背景</div>
        </el-col>
      </el-row>
    </el-card>

    <el-card class="mb addon-card">
      <template #header>Addon 信息</template>
      <el-form
          :label-width="isNarrow ? 'auto' : '80px'"
          :label-position="isNarrow ? 'top' : 'right'"
      >
        <el-row :gutter="24" align="middle">
          <!-- 左侧：头图 -->
          <el-col :xs="24" :sm="6" :md="4">
            <div class="addon-image-col">
              <div class="addon-image-box">
                <ImageSlot
                    :url="addonImageSlot.url"
                    empty-text=""
                    aspect="1 / 1"
                    :click-to-preview="false"
                    @upload="handleAddonImageUpload"
                    @clear="clearAddonImage"
                />
              </div>
              <p class="addon-image-hint">Mod 头图<br />128×128</p>
            </div>
          </el-col>

          <!-- 右侧：表单 -->
          <el-col :xs="24" :sm="18" :md="20">
            <el-row :gutter="16">
              <el-col :xs="24" :sm="12">
                <el-form-item label="标题">
                  <el-input v-model="addonTitle" />
                </el-form-item>
              </el-col>
              <el-col :xs="24" :sm="12">
                <el-form-item label="作者">
                  <el-input v-model="addonAuthor" />
                </el-form-item>
              </el-col>
              <el-col :xs="24" :sm="12">
                <el-form-item label="描述">
                  <el-input v-model="addonDescription" />
                </el-form-item>
              </el-col>
              <el-col :xs="24" :sm="12">
                <el-form-item label="文件名">
                  <el-input v-model="vpkName" />
                </el-form-item>
              </el-col>
            </el-row>
          </el-col>
        </el-row>
      </el-form>
    </el-card>

    <div class="center" :class="{ narrow: isNarrow }">
      <el-button
          type="default"
          size="large"
          :loading="generating === 'zip'"
          :disabled="filledCount === 0 || generating !== null"
          @click="buildZip"
      >
        {{ generating === 'zip' ? '生成中…' : '生成 ZIP' }}
      </el-button>
      <el-button
          type="primary"
          size="large"
          :loading="generating === 'vpk'"
          :disabled="filledCount === 0 || generating !== null"
          @click="buildVpk"
      >
        {{ generating === 'vpk' ? '生成中…' : '生成 VPK' }}
      </el-button>
    </div>

    <el-dialog
        v-model="previewVisible"
        :title="previewTitle"
        :width="isNarrow ? '92%' : 'min(80vw, 1200px)'"
        align-center
        class="preview-dialog"
        @closed="onDialogClosed"
    >
      <div class="preview-dialog-body">
        <img v-if="previewImage" :src="previewImage" alt="预览" />
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button link @click="previewVisible = false">关闭</el-button>
          <el-button link type="danger" @click="handleDialogClear">清除</el-button>
          <el-upload
              :show-file-list="false"
              :before-upload="handleDialogReplace"
              accept="image/*"
          >
            <el-button type="primary">修改</el-button>
          </el-upload>
        </div>
      </template>
    </el-dialog>
  </div>
  <Footer />
</template>

<style scoped>
.app {
  max-width: 1200px;
  margin: 0 auto;
  padding: 24px;
  font-family: system-ui, sans-serif;
}

.mb {
  margin-bottom: 16px;
}

.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
}

.row-right {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.hint {
  margin: 0;
  color: #6b7280;
  font-size: 13px;
}

/* 战役网格 */
.poster-grid {
  display: grid;
  grid-template-columns: repeat(var(--cols, 4), minmax(0, 1fr));
  gap: 14px;
}

/* 修复断点：列数选择器在生效范围内才显示 */
@media (max-width: 1024px) {
  .columns-selector {
    display: none;
  }
  .poster-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}
@media (max-width: 768px) {
  .poster-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}
@media (max-width: 560px) {
  .poster-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.slot {
  margin-bottom: 4px;
}

.slot-label {
  margin-top: 8px;
  font-size: 13px;
  color: #374151;
  text-align: center;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.center {
  display: flex;
  justify-content: center;
  gap: 12px;
  margin: 24px 0;
}

/* 小屏按钮堆叠 */
.center.narrow {
  flex-direction: column;
  align-items: stretch;
  gap: 8px;
}
.center.narrow :deep(.el-button + .el-button) {
  margin-left: 0;
}

/* ---------- Addon 信息区域 ---------- */
.addon-image-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
}

/* 限制头图的最大宽度，防止在宽屏下被过分拉伸 */
.addon-image-box {
  width: 100%;
  max-width: 110px;
}

.addon-image-hint {
  margin: 8px 0 0;
  font-size: 12px;
  color: #9ca3af;
  text-align: center;
  line-height: 1.4;
}

/* 预览对话框 */
.preview-dialog-body {
  display: flex;
  align-items: center;
  justify-content: center;
  background: #0f172a;
  border-radius: 8px;
  overflow: hidden;
  min-height: 200px;
}

.preview-dialog-body img {
  max-width: 100%;
  max-height: 70vh;
  display: block;
  object-fit: contain;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  align-items: center;
  gap: 8px;
}

/* ==================== 移动端适配 ==================== */
@media (max-width: 560px) {
  .app {
    padding: 12px;
  }

  h1 {
    font-size: 18px;
    margin: 8px 0 16px;
    line-height: 1.3;
  }

  .app :deep(.el-card__body) {
    padding: 12px;
  }
  .app :deep(.el-card__header) {
    padding: 10px 12px;
  }

  .row-right {
    width: 100%;
  }
  .row-right :deep(.el-button) {
    flex: 1;
  }
  .row-right :deep(.el-tag) {
    width: 100%;
    text-align: center;
  }

  /* 小屏时头图居中展示 */
  .addon-image-col {
    margin-bottom: 16px;
  }

  /* 表单 label 置顶后，item 间距适当加大 */
  .app :deep(.el-form-item) {
    margin-bottom: 14px;
  }

  .slot-label {
    font-size: 12px;
  }

  .dialog-footer {
    flex-wrap: wrap;
  }
}
</style>
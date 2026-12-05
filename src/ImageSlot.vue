<script setup lang="ts">
import {ref} from 'vue'

const props = withDefaults(defineProps<{
  url?: string
  emptyText?: string
  aspect?: string
  showClear?: boolean
  clickToPreview?: boolean
}>(), {
  url: '',
  emptyText: '点击上传',
  aspect: '16 / 9',
  showClear: true,
  clickToPreview: true,
})

const emit = defineEmits<{
  upload: [file: File]
  clear: []
  preview: []
}>()

const inputRef = ref<HTMLInputElement | null>(null)

function handleClick() {
  if (!props.url) {
    inputRef.value?.click()
  } else if (props.clickToPreview) {
    emit('preview')
  } else {
    inputRef.value?.click()
  }
}

function onFileChange(e: Event) {
  const input = e.target as HTMLInputElement
  const file = input.files?.[0]
  if (file) emit('upload', file)
  input.value = ''
}

function handleClear(e: MouseEvent) {
  e.stopPropagation()
  emit('clear')
}
</script>

<template>
  <div
      class="image-slot"
      :class="{ filled: !!url }"
      :style="{ aspectRatio: aspect }"
      @click="handleClick"
  >
    <img v-if="url" :src="url" alt=""/>
    <div v-else class="placeholder">
      <span class="plus">+</span>
      <span v-if="emptyText" class="ph-text">{{ emptyText }}</span>
    </div>

    <div v-if="url" class="overlay">
      {{ clickToPreview ? '点击预览' : '点击更换' }}
    </div>

    <div
        v-if="url && showClear"
        class="clear-icon"
        title="清除"
        @click="handleClear"
    >
      <svg viewBox="0 0 24 24" width="14" height="14">
        <path
            d="M6 6l12 12M18 6L6 18"
            stroke="currentColor"
            stroke-width="2.4"
            stroke-linecap="round"
        />
      </svg>
    </div>

    <input
        ref="inputRef"
        type="file"
        accept="image/*"
        hidden
        @change="onFileChange"
    />
  </div>
</template>

<style scoped>
.image-slot {
  position: relative;
  border-radius: 10px;
  border: 2px dashed #cbd5e1;
  background: #f1f5f9;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: border-color 0.15s, background-color 0.15s;
  user-select: none;
}

.image-slot.filled {
  border-style: solid;
  border-color: #93c5fd;
  background: #eff6ff;
  cursor: zoom-in;
}

.image-slot:hover {
  border-color: #60a5fa;
  background: #f0f9ff;
}

.image-slot img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.placeholder {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  color: #94a3b8;
  pointer-events: none;
}

.plus {
  font-size: 32px;
  line-height: 1;
  font-weight: 300;
}

.ph-text {
  font-size: 13px;
}

.overlay {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.35);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  opacity: 0;
  transition: opacity 0.15s;
  pointer-events: none;
}

.image-slot.filled:hover .overlay {
  opacity: 1;
}

.clear-icon {
  position: absolute;
  top: 6px;
  right: 6px;
  z-index: 2;
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: rgba(15, 23, 42, 0.65);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  opacity: 0;
  transition: opacity 0.15s, background-color 0.15s;
}

.image-slot:hover .clear-icon {
  opacity: 1;
}

.clear-icon:hover {
  background: rgba(220, 38, 38, 0.9);
}

@media (hover: none) {
  .clear-icon {
    opacity: 1;
  }

  .overlay {
    display: none;
  }
}
</style>
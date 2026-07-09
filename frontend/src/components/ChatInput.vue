<template>
  <div class="chat-input-container">
    <div class="quick-options">
      <div
        v-for="(option, index) in quickOptions"
        :key="index"
        :class="['option-chip', { 'custom-option-chip': option.custom }]"
        @click="$emit('useOption', option.command)"
      >
        <el-icon class="chip-icon"><component :is="option.icon || 'Star'" /></el-icon>
        {{ option.label }}
        <el-icon class="delete-chip-icon" @click.stop="$emit('removeOption', index)"><Close /></el-icon>
      </div>
      <div class="option-chip add-custom-chip" @click="$emit('showAdd')">
        <el-icon class="chip-icon"><Plus /></el-icon>新建自定义
      </div>
    </div>

    <div class="chat-input-wrapper">
      <div class="chat-input-area cyber-input-box">
        <el-input
          :model-value="modelValue"
          @update:model-value="$emit('update:modelValue', $event)"
          type="textarea"
          :rows="2"
          :placeholder="placeholder"
          resize="none"
          class="custom-input"
          @keydown.enter.prevent="$emit('send')"
        />
        <el-button
          v-if="speechSupported"
          :class="['voice-btn', { recording: isRecording }]"
          @click="toggleVoice"
          :title="isRecording ? '点击停止录音' : '点击开始语音输入'"
        >
          <el-icon><Microphone /></el-icon>
        </el-button>
        <el-button
          type="primary"
          class="send-btn"
          :disabled="!modelValue.trim() || disabled"
          @click="$emit('send')"
        >
          <el-icon><Promotion /></el-icon>
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onBeforeUnmount } from 'vue'

const props = defineProps({
  modelValue: { type: String, default: '' },
  quickOptions: { type: Array, default: () => [] },
  placeholder: { type: String, default: '输入您的问题...' },
  disabled: { type: Boolean, default: false }
})

const emit = defineEmits(['update:modelValue', 'send', 'useOption', 'removeOption', 'showAdd'])

const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
const speechSupported = ref(!!SpeechRecognition)

let recognition = null
const isRecording = ref(false)
let manualStop = false

if (speechSupported.value) {
  recognition = new SpeechRecognition()
  recognition.lang = 'zh-CN'
  recognition.continuous = true
  recognition.interimResults = true

  let baseText = ''

  recognition.onstart = () => {
    baseText = props.modelValue
  }

  recognition.onresult = (event) => {
    let finalAdd = ''
    let interim = ''
    for (let i = event.resultIndex; i < event.results.length; i++) {
      const transcript = event.results[i][0].transcript
      if (event.results[i].isFinal) {
        finalAdd += transcript
      } else {
        interim += transcript
      }
    }
    if (finalAdd) {
      baseText += finalAdd
    }
    emit('update:modelValue', baseText + interim)
  }

  recognition.onerror = (event) => {
    if (event.error !== 'aborted' && event.error !== 'no-speech') {
      console.warn('语音识别错误:', event.error)
    }
    isRecording.value = false
  }

  recognition.onend = () => {
    if (!manualStop && isRecording.value) {
      try { recognition.start() } catch { isRecording.value = false }
    } else {
      isRecording.value = false
    }
  }
}

const toggleVoice = () => {
  if (!recognition) return
  if (isRecording.value) {
    manualStop = true
    recognition.stop()
    isRecording.value = false
  } else {
    manualStop = false
    try {
      recognition.start()
      isRecording.value = true
    } catch (e) {
      console.warn('语音识别启动失败:', e)
    }
  }
}

onBeforeUnmount(() => {
  if (recognition) recognition.abort()
})
</script>

<style scoped>
.chat-input-container { flex-shrink: 0; display: flex; flex-direction: column; padding-top: 10px; }
.quick-options { display: flex; flex-wrap: wrap; gap: 10px; padding: 0 24px 10px 24px; }
.option-chip { background: var(--chip-bg); border: 1px solid var(--chip-border); border-radius: 20px; padding: 6px 14px; font-size: 13px; color: var(--text-tertiary); font-weight: 500; display: flex; align-items: center; gap: 6px; cursor: pointer; white-space: nowrap; transition: all 0.2s; box-shadow: 0 2px 6px rgba(0,0,0,0.02); }
.option-chip:hover { background: var(--chip-hover-bg); color: #409eff; border-color: #b3d8ff; transform: translateY(-2px); box-shadow: 0 4px 10px rgba(64,158,255,0.1); }
.custom-option-chip { border-color: rgba(16, 185, 129, 0.35); color: #059669; background: rgba(16, 185, 129, 0.08); }
.custom-option-chip .chip-icon { color: #10b981; }
.add-custom-chip { border-style: dashed !important; border-color: rgba(64, 158, 255, 0.38) !important; color: #409eff !important; background: rgba(64, 158, 255, 0.06) !important; }
.add-custom-chip:hover { border-color: #409eff !important; color: #409eff !important; background: var(--chip-hover-bg) !important; }
.chip-icon { font-size: 14px; }
.delete-chip-icon { margin-left: 4px; font-size: 14px; color: var(--text-placeholder); border-radius: 50%; padding: 2px; transition: all 0.2s; }
.delete-chip-icon:hover { background-color: #f56c6c; color: #ffffff; transform: scale(1.1); }

.chat-input-wrapper { padding: 0 20px 20px 20px; position: relative; flex-shrink: 0; border-top: 1px solid var(--border-light); }
.chat-input-wrapper::before { content: ''; position: absolute; top: -30px; left: 30px; width: 150px; height: 80px; background: radial-gradient(circle, rgba(114, 46, 209, 0.04) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none; z-index: 0; }
.chat-input-area { position: relative; z-index: 1; background-color: var(--bg-input); border-radius: 12px; padding: 8px 12px; border: 1px solid var(--border-light); display: flex; align-items: flex-end; gap: 12px; box-shadow: 0 8px 20px -10px rgba(0,0,0,0.05); transition: all 0.3s; }
.chat-input-area:focus-within { border-color: #c6e2ff; box-shadow: 0 10px 30px -10px rgba(64, 158, 255, 0.12); }
.custom-input { flex: 1; }
.custom-input :deep(.el-textarea__inner) { background-color: transparent; border: none; border-radius: 0; box-shadow: none !important; font-size: 14px; padding: 8px 0; color: var(--text-primary); line-height: 1.6; }
.custom-input :deep(.el-textarea__inner::-webkit-scrollbar) { width: 0; }

.send-btn { height: 40px; width: 40px; border-radius: 8px; padding: 0; font-size: 20px; border: none; background: linear-gradient(135deg, #334155 0%, #1d2129 100%); transition: all 0.3s; }
.send-btn:not(:disabled):hover { transform: translateY(-2px); box-shadow: 0 6px 16px rgba(15, 23, 42, 0.2); }

.voice-btn { height: 40px; width: 40px; border-radius: 8px; padding: 0; font-size: 20px; border: 1px solid var(--border-light); background: var(--bg-input); color: var(--text-tertiary); transition: all 0.3s; }
.voice-btn:hover { color: #409eff; border-color: #b3d8ff; transform: translateY(-2px); }
.voice-btn.recording { color: #fff; background: #f56c6c; border-color: #f56c6c; animation: voicePulse 1.2s ease-in-out infinite; }
@keyframes voicePulse { 0%, 100% { box-shadow: 0 0 0 0 rgba(245, 108, 108, 0.4); } 50% { box-shadow: 0 0 0 8px rgba(245, 108, 108, 0); } }
</style>

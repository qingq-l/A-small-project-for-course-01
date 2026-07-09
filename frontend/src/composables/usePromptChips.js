import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

export function usePromptChips(storageKey) {
  const quickOptions = ref([])
  const showAddDialog = ref(false)
  const newOption = ref({ label: '', command: '' })

  const persistOptions = () => {
    localStorage.setItem(storageKey, JSON.stringify(quickOptions.value))
  }

  const normalizeCustomOption = (item) => ({
    label: item.label,
    command: item.command,
    icon: item.icon || 'EditPen',
    custom: true
  })

  onMounted(() => {
    const saved = localStorage.getItem(storageKey)
    if (saved) {
      try {
        const parsedOptions = JSON.parse(saved)
        quickOptions.value = Array.isArray(parsedOptions)
          ? parsedOptions
            .filter(item => item?.custom && item.label && item.command)
            .map(normalizeCustomOption)
          : []
      } catch {
        quickOptions.value = []
      }
    } else {
      quickOptions.value = []
    }
    persistOptions()
  })

  const saveCustomOption = () => {
    if (!newOption.value.label || !newOption.value.command) return
    quickOptions.value.push({
      label: newOption.value.label,
      command: newOption.value.command,
      icon: 'EditPen',
      custom: true
    })
    persistOptions()
    showAddDialog.value = false
    newOption.value = { label: '', command: '' }
    ElMessage.success('快捷指令添加成功！')
  }

  const removeOption = (index) => {
    quickOptions.value.splice(index, 1)
    persistOptions()
  }

  return {
    quickOptions,
    showAddDialog,
    newOption,
    saveCustomOption,
    removeOption
  }
}

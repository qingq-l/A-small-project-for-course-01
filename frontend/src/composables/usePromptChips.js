import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'

export function usePromptChips(storageKey, defaultOptions) {
  const quickOptions = ref([])
  const showAddDialog = ref(false)
  const newOption = ref({ label: '', command: '' })

  onMounted(() => {
    const saved = localStorage.getItem(storageKey)
    if (saved) {
      quickOptions.value = JSON.parse(saved)
    } else {
      quickOptions.value = [...defaultOptions]
      localStorage.setItem(storageKey, JSON.stringify(quickOptions.value))
    }
  })

  const saveCustomOption = () => {
    if (!newOption.value.label || !newOption.value.command) return
    quickOptions.value.push({
      label: newOption.value.label,
      command: newOption.value.command,
      icon: 'Star'
    })
    localStorage.setItem(storageKey, JSON.stringify(quickOptions.value))
    showAddDialog.value = false
    newOption.value = { label: '', command: '' }
    ElMessage.success('快捷指令添加成功！')
  }

  const removeOption = (index) => {
    quickOptions.value.splice(index, 1)
    localStorage.setItem(storageKey, JSON.stringify(quickOptions.value))
  }

  return {
    quickOptions,
    showAddDialog,
    newOption,
    saveCustomOption,
    removeOption
  }
}

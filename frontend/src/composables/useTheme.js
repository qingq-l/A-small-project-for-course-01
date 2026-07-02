import { ref, watch, onMounted } from 'vue'

const theme = ref('light')

const applyTheme = (val) => {
  document.documentElement.classList.toggle('dark', val === 'dark')
  document.documentElement.setAttribute('data-theme', val)
}

const toggleTheme = () => {
  theme.value = theme.value === 'dark' ? 'light' : 'dark'
}

const initTheme = () => {
  const saved = localStorage.getItem('app_theme')
  if (saved === 'dark' || saved === 'light') {
    theme.value = saved
  } else if (window.matchMedia('(prefers-color-scheme: dark)').matches) {
    theme.value = 'dark'
  }
  applyTheme(theme.value)
}

watch(theme, (val) => {
  localStorage.setItem('app_theme', val)
  applyTheme(val)
})

export function useTheme() {
  onMounted(initTheme)
  return { theme, toggleTheme }
}

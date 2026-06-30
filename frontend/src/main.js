import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css' // 引入核心样式表
import * as ElementPlusIconsVue from '@element-plus/icons-vue' // 引入所有官方图标
import App from './App.vue'

const app = createApp(App)

// 批量注册所有图标，方便我们在任何地方直接用
for (const [key, component] of Object.entries(ElementPlusIconsVue)) {
  app.component(key, component)
}

app.use(ElementPlus)
app.mount('#app')

<template>
  <aside class="sidebar">
    
    <div class="sidebar-top">
      <div class="sidebar-header">
        <el-icon class="header-icon"><Cpu /></el-icon> 
        <span class="header-title">全局知识库</span>
      </div>

      <el-upload
        class="tech-upload"
        drag
        action="#" 
        multiple
        :auto-upload="false"
        :show-file-list="false" 
        :on-change="handleFileChange"
      >
        <el-icon class="el-icon--upload tech-cloud"><upload-filled /></el-icon>
        <div class="el-upload__text">
          将文档拖拽至此，或 <em class="tech-highlight">点击浏览</em>
        </div>
      </el-upload>
    </div>

    <div class="list-header" v-if="fileList.length > 0">
      <span>已就绪文档 ({{ fileList.length }})</span>
      <el-button link type="primary" @click="clearAll" class="clear-btn">清空全部</el-button>
    </div>

    <div class="custom-file-list">
      <div 
        v-for="(file, index) in fileList" 
        :key="index" 
        class="file-item-card"
      >
        <div class="file-info">
          <el-icon class="file-icon"><Document /></el-icon>
          <span class="file-name" :title="file.name">{{ file.name }}</span>
        </div>
        <el-icon class="delete-icon" @click="removeFile(index, file)"><Close /></el-icon>
      </div>
      
      <div v-if="fileList.length === 0" class="empty-state">
        <el-icon class="empty-icon"><Files /></el-icon>
        <p>知识库空空如也<br/>等待注入数据灵魂</p>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus' // 引入消息提示，方便联调报错

// --- 核心状态 ---
// TODO(前端架构): 如果右侧的 Tab 1、2、3 需要知道当前有哪些文件，
// 建议把 fileList 移入 Pinia (全局状态管理) 中，或者通过 App.vue 做 props 传递。
const fileList = ref([])

// 监听文件选择变化 (目前仅为前端 UI 收集)
const handleFileChange = (uploadFile, uploadFiles) => {
  // 坑点预警：Element Plus 的 on-change 会在添加文件、上传成功、上传失败时都触发。
  // 联调真实接口时，需根据 uploadFile.status (如 'ready', 'success') 来精准控制逻辑。
  fileList.value = uploadFiles
}

// 删除单个文件
const removeFile = (index, file) => {
  // TODO(后端联调):
  // axios.post('/api/v1/knowledge/delete', { file_id: file.raw.file_id })
  //   .then(() => {
  //     fileList.value.splice(index, 1)
  //     ElMessage.success('文件已从知识库移除')
  //   })
  
  // 模拟前端删除
  fileList.value.splice(index, 1)
}

// 清空全部文件
const clearAll = () => {
  // TODO(后端联调): 视业务需求决定是否需要调用后端的批量清除接口
  fileList.value = []
}
</script>

<style scoped>
/* CSS 样式无需修改，纯视觉呈现层 */
.sidebar { width: 340px; height: 100%; background: linear-gradient(145deg, #f0f4ff 0%, #e6eefe 50%, #f3f0ff 100%); border-right: 1px solid rgba(255, 255, 255, 0.6); padding: 24px; display: flex; flex-direction: column; box-sizing: border-box; box-shadow: 4px 0 20px rgba(0, 0, 0, 0.02); z-index: 10; position: relative; overflow: hidden; }
.sidebar::before { content: ''; position: absolute; top: -50px; right: -50px; width: 200px; height: 200px; background: radial-gradient(circle, rgba(114, 46, 209, 0.05) 0%, rgba(255,255,255,0) 70%); border-radius: 50%; pointer-events: none; }
.sidebar-top { flex-shrink: 0; position: relative; z-index: 1; }
.sidebar-header { display: flex; align-items: center; margin-bottom: 24px; }
.header-icon { font-size: 24px; color: #409eff; margin-right: 10px; padding: 6px; background: rgba(255,255,255,0.8); border-radius: 8px; box-shadow: 0 2px 6px rgba(64,158,255,0.1); }
.header-title { font-size: 19px; font-weight: 800; color: #2c3e50; letter-spacing: 0.5px; }

.tech-upload :deep(.el-upload-dragger) { background-color: rgba(255, 255, 255, 0.5); backdrop-filter: blur(8px); border: 2px dashed rgba(64, 158, 255, 0.4); border-radius: 12px; padding: 25px 10px; transition: all 0.3s cubic-bezier(0.25, 0.8, 0.25, 1); }
.tech-upload :deep(.el-upload-dragger:hover) { background-color: rgba(255, 255, 255, 0.8); border-color: #409eff; transform: translateY(-2px); box-shadow: 0 8px 20px rgba(64,158,255,0.12); }
.tech-cloud { color: #409eff !important; font-size: 42px !important; margin-bottom: 8px; opacity: 0.8;}
.tech-highlight { color: #409eff; font-weight: 800; font-style: normal; }

.list-header { display: flex; justify-content: space-between; align-items: center; margin-top: 28px; margin-bottom: 12px; font-size: 13px; color: #5c6b77; font-weight: 800; flex-shrink: 0; position: relative; z-index: 1; }

.custom-file-list { flex: 1; overflow-y: auto; padding-right: 4px; padding-bottom: 20px; position: relative; z-index: 1; }
.custom-file-list::-webkit-scrollbar { width: 4px; }
.custom-file-list::-webkit-scrollbar-thumb { background: rgba(0,0,0,0.1); border-radius: 4px; }

.file-item-card { display: flex; justify-content: space-between; align-items: center; padding: 14px 16px; margin-bottom: 10px; background-color: rgba(255, 255, 255, 0.6); backdrop-filter: blur(4px); border: 1px solid rgba(255,255,255,0.8); border-radius: 10px; transition: all 0.2s; }
.file-item-card:hover { background-color: rgba(255, 255, 255, 0.9); border-color: #c6e2ff; box-shadow: 0 4px 12px rgba(64,158,255,0.08); transform: translateX(2px); }
.file-info { display: flex; align-items: center; overflow: hidden; }
.file-icon { color: #a8abb2; font-size: 18px; margin-right: 10px; flex-shrink: 0;}
.file-name { font-size: 13px; color: #303133; font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }

.delete-icon { color: #f56c6c; cursor: pointer; padding: 4px; border-radius: 50%; opacity: 0; transition: all 0.2s; font-size: 16px; }
.file-item-card:hover .delete-icon { opacity: 1; }
.delete-icon:hover { background-color: #fef0f0; transform: scale(1.1); }

.empty-state { height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; color: #a8abb2; text-align: center; font-size: 14px; line-height: 1.8; }
.empty-icon { font-size: 54px; margin-bottom: 15px; color: rgba(168, 171, 178, 0.4); }
</style>
/*
提交版核心代码说明
文件路径: frontend/src/utils/session.js
说明: 该文件为项目提交时保留的核心实现，用于供评审阅读。
*/

export const getSessionId = () => {
  let sid = localStorage.getItem('smart_doc_session_id')
  if (!sid) {
    sid = 'sess_' + Math.random().toString(36).substring(2, 10)
    localStorage.setItem('smart_doc_session_id', sid)
  }
  return sid
}

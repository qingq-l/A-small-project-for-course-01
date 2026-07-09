import http from 'node:http'
import net from 'node:net'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const distRoot = path.resolve(__dirname, '../dist')
const port = Number(process.env.PORT || 5173)
const backendHost = process.env.BACKEND_HOST || '127.0.0.1'
const backendPort = Number(process.env.BACKEND_PORT || 8000)

const mimeTypes = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'application/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg',
  '.webp': 'image/webp',
  '.ico': 'image/x-icon'
}

function serveStatic(req, res) {
  const requestUrl = new URL(req.url || '/', `http://127.0.0.1:${port}`)
  const relativePath = requestUrl.pathname === '/'
    ? 'index.html'
    : decodeURIComponent(requestUrl.pathname).replace(/^\/+/, '')
  let filePath = path.resolve(distRoot, relativePath)

  if (!filePath.startsWith(distRoot) || !fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
    filePath = path.join(distRoot, 'index.html')
  }

  const ext = path.extname(filePath).toLowerCase()
  res.writeHead(200, { 'Content-Type': mimeTypes[ext] || 'application/octet-stream' })
  fs.createReadStream(filePath).pipe(res)
}

function proxyApi(req, res) {
  const options = {
    hostname: backendHost,
    port: backendPort,
    path: req.url,
    method: req.method,
    headers: req.headers
  }

  const proxyReq = http.request(options, proxyRes => {
    res.writeHead(proxyRes.statusCode || 500, proxyRes.headers)
    proxyRes.pipe(res)
  })

  proxyReq.on('error', error => {
    res.writeHead(502, { 'Content-Type': 'application/json; charset=utf-8' })
    res.end(JSON.stringify({ message: `Backend proxy failed: ${error.message}` }))
  })

  req.pipe(proxyReq)
}

const server = http.createServer((req, res) => {
  if ((req.url || '').startsWith('/api/')) {
    proxyApi(req, res)
    return
  }
  serveStatic(req, res)
})

server.on('upgrade', (req, socket, head) => {
  if (!(req.url || '').startsWith('/api/')) {
    socket.destroy()
    return
  }

  const backendSocket = net.connect(backendPort, backendHost, () => {
    backendSocket.write(`${req.method} ${req.url} HTTP/${req.httpVersion}\r\n`)
    for (const [key, value] of Object.entries(req.headers)) {
      backendSocket.write(`${key}: ${value}\r\n`)
    }
    backendSocket.write('\r\n')
    if (head.length) backendSocket.write(head)
    socket.pipe(backendSocket).pipe(socket)
  })

  backendSocket.on('error', () => socket.destroy())
})

server.listen(port, '127.0.0.1', () => {
  console.log(`Sales frontend preview: http://127.0.0.1:${port}/`)
  console.log(`Proxying /api to http://${backendHost}:${backendPort}`)
})

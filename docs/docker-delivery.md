# Docker 交付说明

本文档用于说明阶段 D 的演示优先交付方式，目标是在 Docker Desktop 或其他具备 Docker 能力的环境中，用尽量少的手工步骤启动前端、后端和 PostgreSQL + pgvector 依赖。

## 1. 适用前提

- 需要本机已安装并启动 Docker Desktop，或处于可运行 `docker compose` 的 Docker-capable environment。
- 当前仓库的 Docker 交付链路默认沿用阶段 C 的记忆后端设计，容器模式下使用 `MEMORY_BACKEND=pgvector`。
- 若当前机器没有可用的 Docker 运行环境，则可以先完成文档和配置检查，但最终运行证明仍需转到具备 Docker 能力的机器执行。

## 2. 启动方式

在项目根目录执行：

```bash
docker compose up --build
```

该命令会按仓库中的 Compose 配置构建并启动交付栈。首次启动通常会较慢，因为需要完成镜像构建、依赖安装和数据库初始化。

## 3. 访问地址

- 前端页面：`http://localhost:4173`
- 后端健康检查：`http://localhost:8000/api/health`

如需确认后端 API 已可访问，可在服务启动后访问上述健康检查地址。

## 4. 停止与清理

正常停止容器：

```bash
docker compose down
```

如果需要连同命名卷一起重置，清空 PostgreSQL 与后端持久化状态：

```bash
docker compose down -v
```

## 5. 持久化与命名卷说明

- 本项目的 Docker Compose 方案使用 named volumes 保存数据库和后端运行期持久化数据。
- 仅执行 `docker compose down` 时，容器会停止并删除，但 named volumes 会保留，因此下次启动仍会带着之前的数据库内容和持久化状态。
- 执行 `docker compose down -v` 时，相关 named volumes 会一并删除，适合在需要彻底重置演示环境时使用。

## 6. 运行模式说明

- Docker 模式下，历史记忆链路默认连接 PostgreSQL + pgvector。
- 对应环境变量应保持为 `MEMORY_BACKEND=pgvector`，以匹配阶段 C 已完成的记忆后端切换能力。
- 本文档描述的是交付与演示使用方式，不额外引入反向代理、CI/CD 或 Kubernetes 编排。

## 7. 本机验证状态

当前这台开发机器未提供可直接使用的 Docker 命令环境，因此本次阶段 D 工作先完成了交付说明、项目记录同步和文档契约测试，最终的容器运行证明仍待在 Docker-capable environment 中补做。

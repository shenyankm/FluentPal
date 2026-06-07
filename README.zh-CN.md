# FluentPal

[![CI](https://github.com/shenyankm/FluentPal/actions/workflows/ci.yml/badge.svg)](https://github.com/shenyankm/FluentPal/actions/workflows/ci.yml)

[English README](README.md)

> **CI 状态说明**:最近提交的 CI 在 GitHub 上显示为未通过。根本原因是本账号的 GitHub Actions 免费额度已用尽,工作流任务无法在 GitHub 托管的 Runner 上执行。在推送这些提交之前,相同的验证套件(见[测试与验证](#测试与验证))均已在本地运行并全部通过。

FluentPal 是一个 AI 英语口语练习平台,面向真实场景训练——面试、导师沟通、会议——提供实时语音对话、发音反馈、语法与表达纠正,以及练习后的总结报告。

本仓库包含可运行的 V1 实现:前端路由、后端 API、完整 V1 数据库 Schema、WebSocket 练习流程、录音资源、Mock/降级 AI 行为、测试以及 CI 配置。

## 演示视频

应用运行演示视频(Bilibili):

- <https://www.bilibili.com/video/BV1DQEx6MEKV/>

## 功能特性

- **场景练习** — 基于认证 WebSocket 流程的引导式练习会话,提供实时转写、AI 回复与纠错卡片。
- **实时语音** — 浏览器连续麦克风采集(AudioWorklet)经由后端持有的 Qwen-Omni 实时连接中继,支持断线重连/抢话处理,未配置模型 Key 时自动确定性降级。
- **发音评估** — 通过百炼语音模型进行音频驱动评分,无 Key 时降级为确定性文本启发式评分。
- **报告与进度** — 按场景评分细则(rubric)异步生成会话报告、自适应学习建议、历史记录、生词本与错题追踪。
- **管理工作台** — 场景/提示词/评分细则/常用语管理、数据分析、审计日志与模型调用日志。
- **面向生产的运维能力** — HttpOnly Cookie 会话(含刷新令牌轮换)、限流、审计日志、国际化(English / 简体中文)。

## 技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | Next.js 15、React 19、TypeScript、Tailwind CSS |
| 后端 | FastAPI、SQLAlchemy 2(异步)、Alembic |
| 数据库 / 缓存 | PostgreSQL 16、Redis 7 |
| AI 服务 | 阿里云百炼 / DashScope(OpenAI 兼容 HTTP + Qwen-Omni 实时),确定性 Mock 降级 |
| 对象存储 | 阿里云 OSS,带本地存储降级 |
| 工具链 | pnpm、Docker Compose、GitHub Actions |

## 项目结构

```text
frontend/  # Next.js 应用
backend/   # FastAPI 服务、Alembic 迁移、测试
infra/     # Docker Compose 本地基础设施
docs/      # 项目文档(en / zh-CN)
scripts/   # 本地验证脚本
```

## 快速开始

前置要求:Node.js 22、pnpm 10、Python 3.12、Docker Compose v2。完整环境契约与排错见 [docs/development.md](docs/development.md)。

### 1. 配置环境变量

```bash
cp .env.example .env
```

`.env.example` 是环境变量契约。真实密钥——数据库密码、`DASHSCOPE_API_KEY`、OSS 密钥——只能保存在本地环境变量中,严禁提交到仓库。

### 2. 安装依赖

```bash
pnpm install
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
```

### 3. 启动 PostgreSQL 与 Redis

```bash
docker compose -f infra/docker-compose.yml up postgres redis
```

### 4. 执行数据库迁移

```bash
python -m alembic -c backend/alembic.ini upgrade head
```

数据库 Schema 由经过评审的 Alembic 迁移版本管理。为方便本地开发,当 `AUTO_MIGRATE=true`(默认值)时应用也会在启动时执行迁移;生产环境请设置 `AUTO_MIGRATE=false`,并将 `alembic upgrade head` 作为显式部署步骤执行。

### 5. 启动后端与前端

```bash
# macOS / Linux
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000

# Windows:在仓库根目录运行,且不带 --reload
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

```bash
pnpm --dir frontend dev
```

后端:`http://127.0.0.1:8000`(健康检查 `/health`)· 前端:`http://127.0.0.1:3000`

在 Windows 上,入口会自动选择异步 psycopg 所需的 asyncio selector 事件循环策略;启动命令差异的原因见 [docs/development.md](docs/development.md#run-the-backend)。

### 使用 Docker Compose 启动完整应用

```bash
docker compose -f infra/docker-compose.yml up --build
```

### 演示账号

| 角色 | 邮箱 | 密码 |
| --- | --- | --- |
| 学习者 | `demo@example.com` | `DemoPassword123!` |
| 管理员 | `admin@example.com` | `AdminPassword123!` |

## 测试与验证

运行完整质量门禁(前端 format/typecheck/lint/test/build,后端 ruff/black/mypy/pytest):

```bash
pnpm test
```

后端 pytest 需要 `fluentpal_test` PostgreSQL 测试数据库,Docker 数据卷首次初始化时会自动创建。如果复用旧数据卷,请手动创建一次:

```bash
docker compose -f infra/docker-compose.yml exec postgres createdb -U fluentpal fluentpal_test
```

浏览器 E2E 冒烟测试基于 Playwright 与确定性的浏览器级 API fixture,无需真实数据库、AI 服务或麦克风:

```bash
pnpm exec playwright install chromium   # 如缺少 Chromium,执行一次
pnpm e2e -- core-learning
pnpm e2e -- auth-admin-i18n
```

如果无法下载内置浏览器,可设置 `E2E_BROWSER_CHANNEL=chrome` 改用系统 Chrome。

验证外部百炼与 OSS 服务(密钥只从环境变量读取,不会打印 Key 的值):

```bash
python scripts/verify_external.py --target all
```

质量门禁、覆盖率阈值与测试分层见 [docs/verification.md](docs/verification.md)。

## 文档索引

| 文档 | 用途 |
| --- | --- |
| [docs/development.md](docs/development.md) | 开发指南:版本要求、环境变量、端口、排错 |
| [docs/verification.md](docs/verification.md) | 质量门禁、覆盖率阈值、E2E 策略 |
| [docs/api-design.md](docs/api-design.md) | V1 API 设计 |
| [docs/en/](docs/en/) · [docs/zh-CN/](docs/zh-CN/) | 系统架构、功能清单、ER/流程/时序/用例图 |
| [docs/delivery-evidence.md](docs/delivery-evidence.md) | Issue/PR 交付证据日志 |
| [docs/72-hour-v1-development-plan.md](docs/72-hour-v1-development-plan.md) | V1 开发计划 |

## 依赖与原创性说明

每个新增或使用第三方库、框架、SDK 或服务集成的 PR 都必须更新本节,说明依赖名称与用途、所属层(前端、后端、AI、数据库、存储、CI 或开发工具),以及提交内容中哪些部分为原创实现。

### 第三方依赖

- **前端运行时**:Next.js、React、Tailwind CSS、lucide-react、TanStack Query、Zustand、React Hook Form、Zod、Recharts。
- **前端工具链**:TypeScript、ESLint、Prettier、Vitest、Testing Library、@vitest/coverage-v8(本地覆盖率报告)、Playwright(浏览器 E2E 冒烟测试)。
- **后端运行时**:FastAPI、Uvicorn、Pydantic Settings、SQLAlchemy 2 Async、Alembic、psycopg、aiosqlite、Redis 客户端、PyJWT、passlib、httpx、websockets、structlog。
- **后端工具链**:pytest、pytest-cov(本地覆盖率报告)、ruff、black、mypy。
- **基础设施**:PostgreSQL、Redis、Docker Compose。

### 服务集成

- **AI(阿里云百炼 / DashScope)**:通过仅限后端的环境变量和 OpenAI 兼容 HTTP 客户端接入,并为测试和演示提供确定性的 Mock 降级。发音评估接口(`POST /api/v1/pronunciation/assess`)将用户拥有的录音(`audio_asset_id`)发送给百炼语音模型并持久化模型评分;未配置 Key 时降级为确定性的文本启发式评分。提交的 `audio_asset_id` 必须属于提交的 `session_id`,否则请求会被以 HTTP 400 拒绝。
- **实时中继**:实时口语练习使用由后端持有的长连接 Qwen-Omni 实时中继,基于现有 `websockets` 客户端实现;未引入新的第三方依赖。
- **实时浏览器音频**:连续麦克风采集使用浏览器原生 AudioWorklet API(`frontend/public/worklets/pcm-capture-worklet.js`)与原生 Web Audio 播放队列;两者均为平台 API,不新增任何包依赖。
- **对象存储(阿里云 OSS)**:`StorageService` 抽象层(带本地降级)、录音上传 API、签名播放 URL,以及 `.env.example` 中的 OSS 环境变量。
- **异步报告任务**:会话报告生成基于现有 Redis 客户端排队(无新增依赖),由可选的 `report-worker` Docker Compose 服务(运行 `python -m backend.app.services.report_jobs`)处理;未配置 Worker 时,任务以进程内方式本地降级执行。
- **Cookie 会话**:Cookie 会话迁移复用了现有的 PyJWT 与 passlib 后端库,并使用 Python 标准库(`secrets`、`hashlib`)实现不透明刷新令牌;前端依赖现有 `fetch` 的 `credentials: "include"` 浏览器行为;无新增依赖。

### 原创实现

- **后端**:FastAPI 异步 API 层、SQLAlchemy 2 Async 的 V1 Schema 访问层、基于 HttpOnly Cookie 的会话认证(含服务端刷新令牌轮换与登出失效)、WebSocket 练习网关、录音资源流程、限流器、审计日志、评分启发式、Mock/降级百炼客户端,以及基于 Redis 的异步会话报告任务流水线(含 pending/failed 报告状态与幂等重试)。
- **实时音频**:长连接实时音频中继与确定性降级会话、浏览器 AudioWorklet PCM 采集路径与 Web Audio 播放队列、断线重连/抢话处理。
- **前端**:Next.js 用户路由与管理路由。
- **测试与 CI**:带确定性 API fixture 的 Playwright 核心学习者与认证/管理/国际化冒烟测试框架、测试套件、CI 以及项目配置。

## 贡献规范

提交 PR 前请阅读 [AGENTS.md](AGENTS.md)、[CONTRIBUTING.md](CONTRIBUTING.md) 与 [PR 模板](.github/pull_request_template.md)。本项目要求在整个开发周期内保持持续的 PR 与提交记录;最后一天一次性导入代码的提交无效。

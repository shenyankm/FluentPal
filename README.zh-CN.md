# FluentPal

[English README](README.md)

FluentPal 是一款 AI 英语口语练习工具,面向真实场景训练,包括面试、导师沟通、会议、发音反馈、语法与表达纠正,以及练习后的总结报告。

## 演示视频

应用运行演示视频(Bilibili):

- <https://www.bilibili.com/video/BV1DQEx6MEKV/>

## CI 状态说明

最近五次提交的 CI 在 GitHub 上显示为未通过。根本原因是本账号的 GitHub Actions 免费额度已用尽,工作流任务无法在 GitHub 托管的 Runner 上执行。在推送这些提交之前,相同的验证套件(前端 format/typecheck/lint/test/build 与后端 ruff/black/mypy/pytest,见[验证](#验证))均已在本地运行并全部通过。

## 技术栈

- 前端:Next.js + TypeScript
- 后端:FastAPI
- AI 服务:阿里云百炼 / DashScope
- 数据库:PostgreSQL
- 对象存储:阿里云 OSS

## 仓库状态

本仓库目前包含可运行的 V1 实现脚手架,涵盖前端路由、后端 API、完整 V1 数据库 Schema、Mock/降级 AI 行为、WebSocket 练习流程、录音资源、限流、审计日志、测试以及 CI 配置。

源码结构:

```text
frontend/  # Next.js 应用
backend/   # FastAPI 服务
infra/     # Docker Compose 与本地基础设施
```

## 环境变量

以 `.env.example` 作为环境变量契约。将其复制为本地 `.env` 文件或服务专用的 env 文件,并在本地替换占位符。真实密钥严禁提交到仓库。

百炼/DashScope 的 API Key 必须通过本地环境变量 `DASHSCOPE_API_KEY` 提供。不要把真实 Key 写入任何被提交的文件。

## 本地开发

安装依赖:

```bash
pnpm install
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
```

启动本地 PostgreSQL 与 Redis:

```bash
docker compose -f infra/docker-compose.yml up postgres redis
```

使用 Alembic 迁移初始化数据库 Schema:

```bash
python -m alembic -c backend/alembic.ini upgrade head
```

启动后端:

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

在 Windows 上,后端入口会自动选择 asyncio 的 selector 事件循环策略,因为当 DATABASE_URL 指向 PostgreSQL 时,psycopg 的异步驱动不兼容 Windows 默认的 ProactorEventLoop。无需额外参数;导入 `backend.app.main` 即会应用该策略。

数据库 Schema 由经过评审的 Alembic 迁移版本管理,而不是运行时元数据创建。为方便本地/开发环境,当 `AUTO_MIGRATE=true`(默认值)时应用会在启动时执行迁移。生产环境请设置 `AUTO_MIGRATE=false`,并将 `alembic upgrade head` 作为显式部署步骤执行,确保应用启动永不修改 Schema。

启动前端:

```bash
pnpm --dir frontend dev
```

使用 Docker Compose 启动完整本地应用:

```bash
docker compose -f infra/docker-compose.yml up --build
```

在设置好本地环境变量后,验证外部百炼与 OSS 服务:

```bash
python scripts/verify_external.py --target all
```

该验证脚本只从环境变量读取密钥,且不会打印 Key 的值。

运行浏览器 E2E 冒烟测试:

```bash
pnpm e2e -- core-learning
pnpm e2e -- auth-admin-i18n
```

如果本地未安装 Chromium,执行一次:

```bash
pnpm exec playwright install chromium
```

如果无法下载内置浏览器但系统已安装 Chrome,可使用以下命令运行相同冒烟测试:

```bash
E2E_BROWSER_CHANNEL=chrome pnpm e2e -- core-learning
E2E_BROWSER_CHANNEL=chrome pnpm e2e -- auth-admin-i18n
```

E2E 测试框架通过 Playwright `webServer` 启动前端开发服务器,并为核心学习者与认证/管理/国际化冒烟测试使用确定性的浏览器级 API fixture。这使冒烟测试不依赖 PostgreSQL、WebSocket、报告 Worker 和外部 AI 服务,同时仍然覆盖真实的浏览器路由与前端 API 契约。

后端预置的演示账号:

- 学习者:`demo@example.com` / `DemoPassword123!`
- 管理员:`admin@example.com` / `AdminPassword123!`

## 验证

```bash
pnpm --dir frontend format:check
pnpm --dir frontend typecheck
pnpm --dir frontend lint
pnpm --dir frontend test
pnpm --dir frontend build
ruff check backend
black --check backend
mypy backend --config-file backend/pyproject.toml
python -m pytest backend/app/tests -q
```

后端 pytest 需要一个 PostgreSQL 测试数据库。默认连接串为 `postgresql+psycopg://fluentpal:fluentpal@localhost:5432/fluentpal_test`,Docker Compose 会在 PostgreSQL 数据卷首次初始化时创建它。如果你复用了旧的本地数据卷,请手动创建一次:

```bash
docker compose -f infra/docker-compose.yml exec postgres createdb -U fluentpal fluentpal_test
```

## 依赖与原创性说明

每个新增或使用第三方库、框架、SDK 或服务集成的 PR 都必须更新本节,说明:

- 依赖名称与用途;
- 属于前端、后端、AI、数据库、存储、CI 还是开发工具;
- 提交内容中哪些部分为原创实现。

当前 V1 依赖:

- 前端运行时:Next.js、React、Tailwind CSS、lucide-react、TanStack Query、Zustand、React Hook Form、Zod、Recharts。
- 前端工具链:TypeScript、ESLint、Prettier、Vitest、Testing Library、用于本地前端覆盖率报告的 @vitest/coverage-v8、用于浏览器 E2E 冒烟测试的 Playwright。
- 后端运行时:FastAPI、Uvicorn、Pydantic Settings、SQLAlchemy 2 Async、Alembic、psycopg、aiosqlite、Redis 客户端、PyJWT、passlib、httpx、websockets、structlog。
- 后端工具链:pytest、用于本地后端覆盖率报告的 pytest-cov、ruff、black、mypy。
- 基础设施:PostgreSQL、Redis、Docker Compose。
- AI/服务集成:通过仅限后端的环境变量和 OpenAI 兼容 HTTP 客户端接入阿里云百炼/DashScope,并为测试和演示提供确定性的 Mock 降级。发音评估接口(`POST /api/v1/pronunciation/assess`)将用户拥有的录音(`audio_asset_id`)发送给百炼语音模型并持久化模型评分;未配置 Key 时降级为确定性的文本启发式评分。提交的 `audio_asset_id` 必须属于提交的 `session_id`,否则请求会被以 HTTP 400 拒绝。实时口语练习使用由后端持有的长连接 Qwen-Omni 实时中继,基于现有 `websockets` 客户端实现;未引入新的第三方依赖。
- 实时浏览器音频:连续麦克风采集使用浏览器原生 AudioWorklet API(`frontend/public/worklets/pcm-capture-worklet.js`)与原生 Web Audio 播放队列;两者均为平台 API,不新增任何包依赖。
- 对象存储集成:`StorageService` 抽象层(带本地降级)、录音上传 API、签名播放 URL,以及 `.env.example` 中的阿里云 OSS 环境变量。
- 异步报告任务:会话报告生成基于现有 Redis 客户端排队(无新增依赖),由可选的 `report-worker` Docker Compose 服务(运行 `python -m backend.app.services.report_jobs`)处理。未配置 Worker 时,任务以进程内方式本地降级执行。

本仓库的原创实现包括:FastAPI 异步 API 层、SQLAlchemy 2 Async 的 V1 Schema 访问层、基于 HttpOnly Cookie 的会话认证(含服务端刷新令牌轮换与登出失效)、WebSocket 练习网关、长连接实时音频中继与确定性降级会话、浏览器 AudioWorklet PCM 采集路径与 Web Audio 播放队列、断线重连/抢话处理、录音资源流程、限流器、审计日志、评分启发式、Mock/降级百炼客户端、基于 Redis 的异步会话报告任务流水线(含 pending/failed 报告状态与幂等重试)、Next.js 用户路由、Next.js 管理路由、带确定性 API fixture 的 Playwright 核心学习者与认证/管理/国际化冒烟测试框架、测试套件、CI 以及项目配置。

Cookie 会话迁移未新增第三方依赖:复用了现有的 PyJWT 与 passlib 后端库,并使用 Python 标准库(`secrets`、`hashlib`)实现不透明刷新令牌;前端依赖现有 `fetch` 的 `credentials: "include"` 浏览器行为。

## 贡献规范

提交 PR 前请阅读 `AGENTS.md`、`CONTRIBUTING.md` 与 `.github/pull_request_template.md`。本项目要求在整个开发周期内保持持续的 PR 与提交记录;最后一天一次性导入代码的提交无效。

# FluentPal Development Guide

本文件是 FluentPal 的本地开发环境规范。它把 README、依赖清单、Docker Compose、CI 中的版本和启动方式集中到一处，便于开发者按同一套环境复现、验证和排查问题。

如果本文件与实际配置冲突，以对应的源文件为准，并在同一次变更中更新本文档。

## Source Of Truth

| 内容 | 源文件 |
| --- | --- |
| Node.js 版本 | `.nvmrc` |
| pnpm 版本 | 根目录 `package.json` 的 `packageManager` |
| 前端依赖版本 | `frontend/package.json` 和 `pnpm-lock.yaml` |
| Python 版本 | `.python-version`、`backend/pyproject.toml` |
| 后端依赖版本 | `backend/requirements.txt`、`backend/requirements-dev.txt` |
| 本地基础设施版本 | `infra/docker-compose.yml` |
| 环境变量契约 | `.env.example` |
| CI 校验方式 | `.github/workflows/ci.yml` |
| 当前质量门禁说明 | `docs/verification.md` |

## Required Versions

| 组件 | 规定版本 | 说明 |
| --- | --- | --- |
| Node.js | `22` | 前端开发和 CI 使用 `.nvmrc`。前端 Docker 镜像使用 `node:22-alpine`。 |
| pnpm | `10.33.0` | 根目录 `package.json` 通过 `packageManager` 固定。建议用 Corepack 启用。 |
| Python | `3.12` | 后端开发、CI、Docker 与类型/格式工具目标版本保持一致。 |
| PostgreSQL | `16-alpine` | 标准本地开发和 CI 数据库版本。 |
| Redis | `7-alpine` | 标准本地限流/缓存服务版本。 |
| Docker Compose | Docker Compose v2 | 用于启动本地 PostgreSQL、Redis、后端和前端服务。 |

后端配置在没有 `DATABASE_URL` 时默认连接本地 PostgreSQL：`postgresql+psycopg://fluentpal:fluentpal@localhost:5432/fluentpal`。测试默认使用独立的 `fluentpal_test` PostgreSQL 数据库。仓库不再依赖根目录 SQLite `.db` 文件作为开发或测试兜底。

## Project Layout

```text
frontend/  # Next.js application
backend/   # FastAPI service, Alembic migrations, tests
infra/     # Docker Compose local infrastructure
docs/      # Project documentation
scripts/   # Local verification helpers
storage/   # Local runtime upload storage, not source code
```

## Environment Variables

从 `.env.example` 复制本地环境文件：

```bash
cp .env.example .env
```

Windows PowerShell 可使用：

```powershell
Copy-Item .env.example .env
```

本地 `.env` 只能保存本机占位值或私有配置，不能提交真实密钥、数据库密码、OSS 密钥、DashScope API Key 或其他凭据。

核心变量：

| 变量 | 用途 | 标准开发值 |
| --- | --- | --- |
| `NEXT_PUBLIC_API_BASE_URL` | 前端访问后端 API 的地址 | `http://localhost:8000` |
| `BACKEND_CORS_ORIGINS` | 后端允许的前端来源 | `http://localhost:3000` |
| `DATABASE_URL` | 后端数据库连接 | `postgresql+psycopg://fluentpal:<password>@localhost:5432/fluentpal` |
| `REDIS_URL` | Redis 连接 | `redis://localhost:6379/0` |
| `JWT_SECRET` | 本地 JWT 签名密钥 | 本地随机长字符串 |
| `DASHSCOPE_API_KEY` | Bailian/DashScope 调用密钥 | 仅在本地环境设置 |
| `ALIYUN_OSS_*` | OSS 上传与签名播放配置 | 仅在需要联调 OSS 时设置 |

## Install Dependencies

首次拉取仓库后，在根目录安装前端依赖：

```bash
corepack enable
pnpm install
```

后端建议使用虚拟环境。Windows PowerShell 示例：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
```

macOS/Linux 示例：

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r backend/requirements.txt -r backend/requirements-dev.txt
```

## Frontend Dependencies

前端依赖必须通过 `frontend/package.json` 和 `pnpm-lock.yaml` 管理。当前主要运行时版本：

| 依赖 | 版本 |
| --- | --- |
| `next` | `15.3.5` |
| `react` | `19.0.0` |
| `react-dom` | `19.0.0` |
| `@tanstack/react-query` | `5.91.0` |
| `zustand` | `5.0.8` |
| `react-hook-form` | `7.65.0` |
| `zod` | `3.25.76` |
| `recharts` | `2.15.4` |
| `lucide-react` | `0.468.0` |
| `tailwindcss` | `4.3.0` |
| `typescript` | `5.7.2` |
| `prettier` | `3.8.3` |
| `vitest` | `2.1.8` |

新增或升级前端依赖时，必须同步更新锁文件，并在 README 的 dependency/originality section 中说明依赖用途和原创实现范围。

## Backend Dependencies

后端依赖必须通过 `backend/requirements.txt` 和 `backend/requirements-dev.txt` 固定版本。当前主要运行时版本：

| 依赖 | 版本 |
| --- | --- |
| `fastapi` | `0.116.1` |
| `uvicorn[standard]` | `0.35.0` |
| `sqlalchemy` | `2.0.43` |
| `alembic` | `1.16.5` |
| `psycopg[binary]` | `3.2.10` |
| `redis` | `5.2.1` |
| `pydantic-settings` | `2.10.1` |
| `pyjwt` | `2.10.1` |
| `passlib[bcrypt]` | `1.7.4` |
| `httpx` | `0.28.1` |
| `websockets` | `15.0.1` |
| `oss2` | `2.19.1` |

当前后端开发工具版本：

| 工具 | 版本 |
| --- | --- |
| `ruff` | `0.13.1` |
| `black` | `25.1.0` |
| `mypy` | `1.17.1` |
| `pytest` | `8.4.2` |
| `pytest-asyncio` | `1.2.0` |

新增或升级后端依赖时，必须同步更新对应 requirements 文件，并在 README 的 dependency/originality section 中说明依赖用途和原创实现范围。

## Start Local Infrastructure

启动标准本地 PostgreSQL 和 Redis：

```bash
docker compose -f infra/docker-compose.yml up postgres redis
```

默认端口：

| 服务 | 端口 | 说明 |
| --- | --- | --- |
| PostgreSQL | `5432` | 数据库名 `fluentpal`，用户名 `fluentpal`。 |
| Redis | `6379` | 默认使用 DB `0`。 |

Compose 首次初始化 PostgreSQL volume 时也会创建 pytest 使用的 `fluentpal_test` 数据库。如果复用旧 volume 且该测试库不存在，执行一次：

```bash
docker compose -f infra/docker-compose.yml exec postgres createdb -U fluentpal fluentpal_test
```

如果本地端口已被占用，需要先停止冲突服务，或在 Docker Compose 和 `.env` 中同时调整端口与连接串。

## Run The Backend

确认 PostgreSQL 和 Redis 已启动，并且 `.env` 中的 `DATABASE_URL`、`REDIS_URL` 与本地服务一致。

执行数据库迁移：

```bash
python -m alembic -c backend/alembic.ini upgrade head
```

启动 FastAPI 后端（macOS/Linux）：

```bash
uvicorn backend.app.main:app --reload --host 0.0.0.0 --port 8000
```

Windows 必须在仓库根目录使用 `python -m uvicorn` 启动，并省略 `--reload`：

```powershell
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

原因：

- `uvicorn` 控制台脚本会在导入应用前创建默认的 ProactorEventLoop，而异步 psycopg 不支持该 loop。`python -m uvicorn` 从仓库根目录启动时会先经过仓库内的 `sitecustomize.py` 与 `uvicorn/` 兼容垫片，把 selector 事件循环策略设置在 loop 创建之前。
- `--reload` 的重载子进程会被仓库内的 `uvicorn/` 垫片包遮蔽（缺少 `uvicorn._subprocess`），在 Windows 上无法启动。
- 如果误用控制台脚本启动，后端会在启动阶段以明确的 RuntimeError 退出并提示正确命令，而不是静默退出。

后端地址：

```text
http://127.0.0.1:8000
```

健康检查：

```bash
curl http://127.0.0.1:8000/health
```

期望返回：

```json
{"status":"ok","service":"fluentpal-backend"}
```

## Run The Frontend

在另一个终端启动前端：

```bash
pnpm --dir frontend dev
```

前端地址：

```text
http://127.0.0.1:3000
```

前端默认读取：

```text
NEXT_PUBLIC_API_BASE_URL=http://localhost:8000
```

## Run The Full App With Docker Compose

如果要用容器启动完整本地环境：

```bash
docker compose -f infra/docker-compose.yml up --build
```

Compose 会启动：

| 服务 | 镜像/构建 | 端口 |
| --- | --- | --- |
| `frontend` | `frontend/Dockerfile`，基于 `node:22-alpine` | `3000` |
| `backend` | `backend/Dockerfile`，基于 `python:3.12-slim` | `8000` |
| `postgres` | `postgres:16-alpine` | `5432` |
| `redis` | `redis:7-alpine` | `6379` |

## Demo Accounts

后端启动种子数据后可使用以下演示账号：

| 角色 | 邮箱 | 密码 |
| --- | --- | --- |
| Learner | `demo@example.com` | `DemoPassword123!` |
| Admin | `admin@example.com` | `AdminPassword123!` |

## Verification

根目录质量门禁：

```bash
pnpm test
```

该命令串联执行：

```bash
pnpm --dir frontend format:check
pnpm --dir frontend typecheck
pnpm --dir frontend lint
pnpm --dir frontend test
pnpm --dir frontend build
ruff check backend
black --check backend
mypy backend --config-file backend/pyproject.toml
python -m pytest backend/app/tests
```

后端 pytest 默认连接 `postgresql+psycopg://fluentpal:fluentpal@localhost:5432/fluentpal_test`。测试启动时会拒绝重置非 `_test` 结尾的数据库，并在测试库内重置 schema 后运行 Alembic 迁移。要使用其他本地 PostgreSQL 测试库，先设置 `DATABASE_URL` 指向该库。

局部验证可以使用根目录脚本：

```bash
pnpm frontend:format:check
pnpm frontend:typecheck
pnpm frontend:lint
pnpm frontend:test
pnpm frontend:build
pnpm backend:lint
pnpm backend:format:check
pnpm backend:typecheck
pnpm backend:test
```

运行外部 Bailian 和 OSS 联调前，必须先在本地环境变量中设置真实密钥：

```bash
python scripts/verify_external.py --target all
```

该脚本只从环境变量读取密钥，不应把真实密钥写入仓库文件。

## CI Alignment

GitHub Actions 使用与本地一致的版本约束：

- 前端 job 通过 `.nvmrc` 设置 Node.js，并使用 `pnpm-lock.yaml` 安装依赖。
- 前端 CI 拆分为 format、lint、typecheck、test、build matrix checks；format 使用 Prettier 校验前端格式，不改变业务代码。
- 后端静态 CI 拆分为 lint、format、typecheck matrix checks；这些检查不启动数据库服务。
- 后端 runtime CI 使用 `postgres:16-alpine`，pytest 在 `fluentpal_test` 测试库内重置 schema 并执行 Alembic 迁移。

本地提交前应至少运行与改动范围匹配的检查。涉及跨端、数据库、鉴权、CI 或依赖变更时，运行完整 `pnpm test`。

## Dependency Change Rules

新增、升级或删除第三方依赖时，必须同时处理：

1. 更新对应 manifest 或 requirements 文件。
2. 更新锁文件或生成文件。
3. 更新 README 的 dependency/originality section，说明依赖名称、用途、归属范围和原创实现部分。
4. 运行相关 lint、typecheck、test、build。
5. 不引入真实密钥、本地 `.env`、数据库文件、上传文件或其他运行时状态。

## Runtime Files

以下内容属于本地运行状态，不是业务源码：

- `.env`
- `.venv/`
- `node_modules/`
- `.next/`
- `.pytest_cache/`
- `.mypy_cache/`
- `.ruff_cache/`
- `*.db`
- `storage/`
- `logs/`

不要把这些文件提交到仓库。

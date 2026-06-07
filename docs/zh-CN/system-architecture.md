# FluentPal 系统架构图

本文档描述 FluentPal V1 在当前代码基线 `555839d` 下的主要运行组件、外部依赖和数据流。

```mermaid
flowchart LR
    User["学习者 / 管理员浏览器"]
    Next["Next.js 前端\nfrontend/"]
    Api["FastAPI 应用\nbackend.app.main"]
    Rest["API Router\n/api/v1/*"]
    Ws["WebSocket Router\n/ws/practice/{session_id}"]
    Auth["认证与授权\nHttpOnly cookies + scoped realtime token"]
    Rate["RateLimiter\nRedis counter"]
    DB["PostgreSQL\nSQLAlchemy 2 Async"]
    Alembic["Alembic migrations"]
    Redis["Redis\nrate limit + report queue"]
    Worker["report-worker\npython -m backend.app.services.report_jobs"]
    Storage["StorageService\nAliyun OSS or local storage/"]
    Bailian["Aliyun Bailian / DashScope\ntext, realtime, speech"]
    Audit["audit_logs"]
    ModelLogs["model_call_logs"]

    User --> Next
    Next -->|"REST fetch credentials: include"| Api
    Next -->|"WebSocket audio/text events"| Ws
    Api --> Rate
    Api --> Rest
    Api --> Ws
    Rest --> Auth
    Ws --> Auth
    Rest --> DB
    Ws --> DB
    DB --- Alembic
    Rest --> Storage
    Ws --> Bailian
    Rest --> Bailian
    Rest --> Redis
    Redis --> Worker
    Worker --> DB
    Worker --> Bailian
    Rest --> Audit
    Ws --> Audit
    Rest --> ModelLogs
    Ws --> ModelLogs
    Worker --> ModelLogs
    Storage -. signed URLs .-> Next
```

## 组件职责

| 组件 | 职责 |
| --- | --- |
| Next.js 前端 | 提供注册、登录、仪表盘、场景、练习、报告、学习中心和管理后台页面。认证请求通过 `credentials: "include"` 携带 HttpOnly cookies。 |
| FastAPI 应用 | 挂载 REST API、WebSocket、CORS、限流和本地静态资产服务。启动时根据 `AUTO_MIGRATE` 初始化迁移并写入种子数据。 |
| API Router | 承载认证、用户、场景、练习、学习中心和管理后台接口。 |
| WebSocket Router | 承载实时练习会话，处理音频追加、音频提交、barge-in、结束会话和 fallback 事件。 |
| PostgreSQL / Alembic | PostgreSQL 是目标数据库；Alembic 管理版本化 schema。测试和本地路径可使用 SQLite fallback。 |
| Redis | 支持接口限流和异步报告队列。 |
| report-worker | 从 Redis 队列弹出 session id，聚合 turn/transcript/audio/correction/pronunciation 数据并生成报告。 |
| StorageService | 保存录音资产；未配置 OSS 时使用本地 `storage/`。 |
| Aliyun Bailian / DashScope | 提供实时语音、文本纠错、报告生成和发音评估能力；未配置或失败时进入 fallback。 |

## 关键边界

- 浏览器不持久化长生命周期 app token；主会话由 HttpOnly cookies 管理。
- WebSocket 可通过 session cookie 认证，也可通过短期 scoped realtime token 认证。
- 永久供应商密钥只由后端环境变量读取，不暴露给浏览器。
- 业务 schema 由 Alembic 管理；生产环境应显式运行迁移，避免应用启动时改 schema。
- 报告生成是幂等任务：同一 `session_id` 复用唯一 `session_reports` 记录。

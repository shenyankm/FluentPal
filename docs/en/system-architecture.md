# FluentPal System Architecture

This document describes the main runtime components, external dependencies, and data flow for FluentPal V1 at code baseline `555839d`.

```mermaid
flowchart LR
    User["Learner / admin browser"]
    Next["Next.js frontend\nfrontend/"]
    Api["FastAPI app\nbackend.app.main"]
    Rest["API router\n/api/v1/*"]
    Ws["WebSocket router\n/ws/practice/{session_id}"]
    Auth["Auth and authorization\nHttpOnly cookies + scoped realtime token"]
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

## Component Responsibilities

| Component | Responsibility |
| --- | --- |
| Next.js frontend | Provides registration, login, dashboard, scenario, practice, report, learning-center, and admin pages. Authenticated requests send HttpOnly cookies through `credentials: "include"`. |
| FastAPI app | Mounts REST APIs, WebSocket routes, CORS, rate limiting, and local static assets. Startup initializes migrations according to `AUTO_MIGRATE` and seeds demo data. |
| API router | Hosts auth, user, scenario, practice, learning, and admin contracts. |
| WebSocket router | Hosts realtime practice sessions, including audio append, audio commit, barge-in, session end, and fallback events. |
| PostgreSQL / Alembic | PostgreSQL is the target database; Alembic owns versioned schema changes. Test and local fallback paths can use SQLite. |
| Redis | Supports API rate limiting and the async report queue. |
| report-worker | Pops session ids from Redis, aggregates turns/transcripts/audio/corrections/pronunciation data, and generates reports. |
| StorageService | Stores recording assets; when OSS is not configured, it falls back to local `storage/`. |
| Aliyun Bailian / DashScope | Provides realtime speech, text correction, report generation, and pronunciation assessment. Missing credentials or provider failures use fallback behavior. |

## Key Boundaries

- The browser does not persist long-lived app tokens; the primary session is managed with HttpOnly cookies.
- WebSocket authentication accepts the session cookie or a short-lived scoped realtime token.
- Permanent provider secrets are read only from backend environment variables and are never exposed to the browser.
- Business schema is managed by Alembic; production should run migrations explicitly instead of mutating schema at app startup.
- Report generation is idempotent: one `session_reports` row is reused per `session_id`.

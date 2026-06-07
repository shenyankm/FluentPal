# FluentPal 时序图

本文档描述学习者从登录到实时练习、结束会话和异步报告生成的核心时序。

```mermaid
sequenceDiagram
    autonumber
    actor Learner as 学习者
    participant UI as Next.js 前端
    participant API as FastAPI REST API
    participant WS as Practice WebSocket
    participant DB as PostgreSQL
    participant Redis as Redis 队列
    participant Worker as report-worker
    participant AI as DashScope/Bailian
    participant Store as OSS/本地存储

    Learner->>UI: 提交邮箱和密码
    UI->>API: POST /api/v1/auth/login
    API->>DB: 校验 users，创建 refresh_sessions
    API-->>UI: Set-Cookie session + refresh，返回用户数据

    Learner->>UI: 选择场景并开始练习
    UI->>API: POST /api/v1/practice/sessions
    API->>DB: 创建 practice_sessions
    API-->>UI: session、ws_url、client_session_token

    UI->>WS: 连接 /ws/practice/{session_id}
    WS->>DB: 通过 session cookie 或 realtime token 校验用户与会话归属
    WS-->>UI: session.ready

    loop 每个发言回合
        UI->>WS: audio.append / audio.commit
        WS->>AI: 打开或复用实时供应商会话
        alt 供应商可用
            AI-->>WS: transcript/text/audio delta
        else 供应商缺失或失败
            WS-->>UI: provider.fallback
            WS->>WS: 使用 deterministic fallback
        end
        WS->>DB: 写入 conversation_turns 和 transcript_segments
        WS->>AI: 生成结构化纠错
        WS->>DB: 写入 corrections、mistake_items、model_call_logs
        WS-->>UI: input.transcript.delta、ai.text.delta、correction.card
    end

    opt 上传录音
        UI->>API: POST /practice/sessions/{id}/audio-assets
        API->>Store: 保存音频并生成签名 URL
        API->>DB: 写入 audio_assets
        API-->>UI: audio asset metadata
    end

    Learner->>UI: 结束会话
    UI->>WS: end
    WS->>DB: 标记 session ended，创建 pending session_reports
    WS->>Redis: 推入 report job
    WS-->>UI: session.ended，报告状态 pending

    Worker->>Redis: 弹出 session id
    Worker->>DB: 聚合 turns、transcripts、audio、corrections、pronunciation
    Worker->>AI: 请求报告分析
    Worker->>DB: 更新 session_reports 为 ready 或 failed

    UI->>API: GET /practice/sessions/{id}/report
    API->>DB: 读取 session_reports
    API-->>UI: 返回 pending、ready 或 failed 报告
```

## 失败与降级

- WebSocket 连接优先使用 HttpOnly session cookie，短期 realtime token 是兼容路径。
- 供应商打开失败或中途失败时，后端发送 `provider.fallback`，审计一次并使用 fallback 会话完成当前练习。
- Redis 队列不可达时，报告服务记录降级标记并在本进程生成报告，避免用户流程中断。
- 报告任务按 `session_id` 幂等，重复结束或重试不会创建重复报告。

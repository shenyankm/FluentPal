# FluentPal Sequence Diagram

This document describes the core sequence from learner login through realtime practice, session end, and async report generation.

```mermaid
sequenceDiagram
    autonumber
    actor Learner as Learner
    participant UI as Next.js frontend
    participant API as FastAPI REST API
    participant WS as Practice WebSocket
    participant DB as PostgreSQL
    participant Redis as Redis queue
    participant Worker as report-worker
    participant AI as DashScope/Bailian
    participant Store as OSS/local storage

    Learner->>UI: Submit email and password
    UI->>API: POST /api/v1/auth/login
    API->>DB: Validate users and create refresh_sessions
    API-->>UI: Set-Cookie session + refresh and return user data

    Learner->>UI: Select scenario and start practice
    UI->>API: POST /api/v1/practice/sessions
    API->>DB: Create practice_sessions
    API-->>UI: session, ws_url, client_session_token

    UI->>WS: Connect /ws/practice/{session_id}
    WS->>DB: Authenticate by session cookie or realtime token and check ownership
    WS-->>UI: session.ready

    loop Each speaking turn
        UI->>WS: audio.append / audio.commit
        WS->>AI: Open or reuse realtime provider session
        alt Provider available
            AI-->>WS: transcript/text/audio delta
        else Provider missing or failed
            WS-->>UI: provider.fallback
            WS->>WS: Use deterministic fallback
        end
        WS->>DB: Persist conversation_turns and transcript_segments
        WS->>AI: Generate structured correction
        WS->>DB: Persist corrections, mistake_items, and model_call_logs
        WS-->>UI: input.transcript.delta, ai.text.delta, correction.card
    end

    opt Upload recording
        UI->>API: POST /practice/sessions/{id}/audio-assets
        API->>Store: Store audio and create signed URL
        API->>DB: Persist audio_assets
        API-->>UI: audio asset metadata
    end

    Learner->>UI: End session
    UI->>WS: end
    WS->>DB: Mark session ended and create pending session_reports
    WS->>Redis: Push report job
    WS-->>UI: session.ended with pending report status

    Worker->>Redis: Pop session id
    Worker->>DB: Aggregate turns, transcripts, audio, corrections, and pronunciation
    Worker->>AI: Request report analysis
    Worker->>DB: Update session_reports to ready or failed

    UI->>API: GET /practice/sessions/{id}/report
    API->>DB: Read session_reports
    API-->>UI: Return pending, ready, or failed report
```

## Failure And Fallback

- WebSocket authentication prefers the HttpOnly session cookie; the short-lived realtime token is the compatibility path.
- When the provider fails to open or fails mid-turn, the backend emits `provider.fallback`, audits the transition once, and completes the turn through fallback behavior.
- If the Redis queue is unreachable, the report service records a degraded marker and runs the report locally so the user flow continues.
- Report jobs are idempotent by `session_id`, so repeated end calls or retries do not create duplicate reports.

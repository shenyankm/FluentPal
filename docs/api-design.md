# FluentPal V1 API Design

Base URL: `/api/v1`

All normal responses use:

```json
{
  "code": 0,
  "message": "ok",
  "data": {},
  "trace_id": null
}
```

Browser authentication uses HttpOnly session cookies. `POST /auth/register`
and `POST /auth/login` set an access cookie plus a refresh cookie; the response
body still includes an access token for programmatic clients that cannot use
cookies. Authenticated browser requests must send `credentials: "include"`.

Programmatic clients may use `Authorization: Bearer <access_token>`. Realtime
WebSocket practice authenticates with the session cookie when available, or with
a short-lived scoped token from `POST /realtime/token`.

## Auth And User

- `POST /auth/register`: create account, set session cookies, and return an access token for programmatic clients.
- `POST /auth/login`: authenticate with email/password, set session cookies, and return an access token for programmatic clients.
- `POST /auth/refresh`: rotate the refresh session and issue fresh session cookies.
- `POST /auth/logout`: revoke the active refresh session and clear session cookies.
- `GET /me`: return current user.
- `PATCH /me/profile`: update native language, CEFR target, goals, industry, accent, and daily goal.
- `PATCH /me/settings`: update audio saving, correction mode, voice, and UI language.

## Scenarios

- `GET /scenario-categories`: list scenario categories.
- `GET /scenarios`: list active scenarios with category/level pagination filters.
- `GET /scenarios/{scenario_id}`: return scenario details.
- `GET /scenarios/{scenario_id}/phrases`: return scenario phrases.
- `GET /scenarios/{scenario_id}/rubric`: return active scoring rubric.

## Practice

- `POST /practice/sessions`: create a practice session and return `ws_url` plus a client session token.
- `POST /realtime/token`: issue a backend-scoped realtime WebSocket token without exposing the permanent Bailian key.
- `GET /practice/sessions/{session_id}`: return session state with ownership checks.
- `POST /practice/sessions/{session_id}/audio-assets`: upload a session recording to local storage or OSS.
- `GET /practice/sessions/{session_id}/audio-assets`: list signed playback URLs for a session's recordings.
- `GET /audio-assets/{asset_id}`: return one signed playback URL with ownership checks.
- `PATCH /practice/sessions/{session_id}/end`: end a session and generate or return the report.
- `GET /practice/sessions/{session_id}/turns`: return conversation turns.
- `GET /practice/sessions/{session_id}/transcripts`: return transcript segments.
- `POST /practice/sessions/{session_id}/hint`: return one speaking hint.
- `POST /practice/sessions/{session_id}/regenerate`: regenerate an AI reply.
- `GET /practice/sessions/{session_id}/report`: return or generate the session report.
- `WS /ws/practice/{session_id}?token=...`: realtime practice gateway. The handshake accepts the HttpOnly session cookie or a short-lived realtime token query parameter.

Realtime WebSocket events:

- Client `audio.append`: sends `{ text?: string, audio?: string }`.
- Server `session.ready`: confirms authenticated realtime session.
- Server `input.transcript.delta`: user transcript text.
- Server `ai.text.delta`: AI reply text.
- Server `ai.audio.delta`: AI audio delta when Bailian realtime audio is available.
- Server `correction.card`: after-turn structured correction.
- Client `barge_in`: interrupt AI reply.
- Client `end`: end session and return `session.ended`.

## Learning

- `GET /history`: list the user's practice sessions.
- `GET /mistakes`: list saved correction items.
- `PATCH /mistakes/{mistake_id}`: update review status and next review date.
- `GET /vocabulary`: list saved phrases.
- `POST /vocabulary`: save a phrase.
- `PATCH /vocabulary/{item_id}`: update phrase mastery.
- `GET /learning-path`: return learning paths, review tasks, and daily tasks.
- `GET /daily-tasks`: return daily tasks.
- `POST /feedback`: save user feedback.
- `POST /pronunciation/assess`: calculate V1 pronunciation/fluency metrics.

## Admin

- `GET/POST/PATCH/DELETE /admin/scenarios`
- `GET/POST/PATCH/DELETE /admin/prompts`
- `GET/POST/PATCH/DELETE /admin/rubrics`
- `GET/POST/PATCH/DELETE /admin/phrases`
- `GET/PATCH /admin/users`
- `GET /admin/sessions`
- `GET /admin/model-logs`
- `GET /admin/analytics`
- `GET/PATCH /admin/settings`

Admin routes require an active admin session or admin bearer token. Seeded admin account:

- `admin@example.com` / `AdminPassword123!`

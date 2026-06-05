# FluentPal 72 小时全量 V1 开发计划

## 1. 目标

72 小时内交付 FluentPal V1。该版本必须完整覆盖附件方案中的 MVP + V1 能力，不做功能取舍。

V1 必须实现：

- 注册、登录、退出、JWT 刷新、用户画像和学习偏好。
- 场景选择、场景详情、练习配置和场景化 Prompt。
- 实时语音练习房间：麦克风采集、实时字幕、AI 语音/文本回复、连接状态、打断、结束会话。
- 回合级纠错：语法、词汇、表达、语用、发音、流利度、内容完整度。
- 发音评测：实时/课后发音指标、跟读模式、发音专项训练。
- 课后报告：总分、维度分、CEFR 估计、亮点、问题、建议、推荐短语、下一步任务。
- 历史记录：会话列表、报告回看、转写文本、录音回放。
- 错题本：错句、发音问题、表达优化、复习状态。
- 短语复习：收藏短语、场景短语、间隔复习。
- 学习路径：今日任务、推荐场景、趋势、每周统计。
- 用户反馈：AI 回复、纠错、评分、报告、Bug/Feature 反馈。
- 管理后台：场景、Prompt、Rubric、短语、用户、会话质检、模型配置、模型日志、运营统计、系统设置。
- PostgreSQL、Redis、OSS、百炼模型调用日志、审计日志、CI/CD、README 依赖与原创说明。

明确不属于 V1 的内容：

- 班级/教师端。
- 企业面试训练独立版本。
- 付费套餐和支付。
- 移动端 App 和小程序。

## 2. 交付策略

72 小时全量 V1 必须用并行交付，不允许单线串行开发。

### 必须并行的 6 条工作流

1. Frontend App：用户端页面、练习房间、报告、历史、错题本、短语复习、学习路径。
2. Frontend Admin：后台 CRUD、模型配置、会话质检、统计看板。
3. Backend Core：FastAPI、鉴权、用户、场景、会话、报告、历史、反馈。
4. Realtime/AI：WebSocket Gateway、百炼 Realtime、ASR/TTS、纠错、报告生成、降级策略。
5. Data/Infra：PostgreSQL schema、Alembic、Redis、OSS、Docker Compose、CI/CD。
6. QA/Docs：测试、演示脚本、README、依赖说明、原创说明、PR 规范检查。

### 技术前提

- `frontend/`：Next.js App Router + TypeScript + Tailwind + shadcn/ui。
- `backend/`：FastAPI + Pydantic v2 + SQLAlchemy 2 Async + Alembic。
- `infra/docker-compose.yml`：PostgreSQL、Redis、backend、frontend。
- 模型 ID 全部通过环境变量配置，禁止硬编码。
- 永久百炼 API Key 只存在后端环境变量。
- 前端如需直连实时模型，必须先由后端生成临时 API Key。
- 保留 `mock` provider，但只作为测试和故障降级；真实百炼链路必须作为 V1 主路径接入。

## 3. 全量 V1 数据模型

首个迁移必须覆盖 V1 全部业务表，避免后续 PR 反复拆 schema。

- `users`
- `user_profiles`
- `user_settings`
- `scenario_categories`
- `scenarios`
- `scenario_phrases`
- `rubrics`
- `rubric_dimensions`
- `prompt_versions`
- `practice_sessions`
- `conversation_turns`
- `transcript_segments`
- `corrections`
- `pronunciation_assessments`
- `session_reports`
- `mistake_items`
- `vocabulary_items`
- `review_tasks`
- `learning_paths`
- `daily_tasks`
- `audio_assets`
- `knowledge_documents`
- `knowledge_chunks`
- `model_configs`
- `model_call_logs`
- `user_feedback`
- `audit_logs`

## 4. 全量 V1 页面清单

### 用户端

- `/`
- `/auth/login`
- `/auth/register`
- `/onboarding`
- `/dashboard`
- `/scenarios`
- `/scenarios/[id]`
- `/practice/new`
- `/practice/[sessionId]`
- `/practice/[sessionId]/report`
- `/history`
- `/mistakes`
- `/vocabulary`
- `/pronunciation`
- `/profile`
- `/settings`

### 管理后台

- `/admin`
- `/admin/scenarios`
- `/admin/prompts`
- `/admin/rubrics`
- `/admin/phrases`
- `/admin/users`
- `/admin/sessions`
- `/admin/model-logs`
- `/admin/analytics`
- `/admin/settings`

## 5. 72 小时时间表

| 时间 | 主目标 | 必须完成 |
| --- | --- | --- |
| H0-H2 | 启动核验 | 初始化 Git/远程仓库；确认批次开始/截止时间；确认百炼模型、OSS、PG、Redis、部署目标；创建项目看板 |
| H2-H6 | 双端脚手架 | Next.js、FastAPI、Docker Compose、健康检查、基础 CI、环境变量加载 |
| H6-H10 | 全量 schema | Alembic 初始迁移、seed 数据、管理员账号、演示账号、权限基础 |
| H10-H14 | 鉴权与用户画像 | 注册、登录、刷新、退出、用户画像、设置、onboarding |
| H14-H20 | 场景与 Prompt | 分类、场景、短语、Rubric、Prompt 版本、用户端场景页、后台场景/Prompt/Rubric/短语 CRUD |
| H20-H28 | 练习会话基础 | 创建会话、练习配置、会话状态、turn/transcript 写入、历史列表基础 |
| H28-H38 | 实时练习房间 | 麦克风采集、WebSocket、音频流、字幕、AI 回复、打断、重连、结束会话 |
| H38-H46 | 百炼主链路 | Realtime provider、ASR/TTS/Omni 配置、模型日志、超时、失败降级、临时 Key 接口 |
| H46-H54 | 纠错与评分 | 回合后纠错、发音指标、流利度指标、任务完成度评分、错题保存 |
| H54-H60 | 课后报告 | 异步报告任务、报告 JSON、报告页、CEFR 估计、推荐短语、下一步任务 |
| H60-H64 | 复习与学习路径 | 错题本、短语复习、review task、今日任务、推荐场景、趋势统计 |
| H64-H68 | 管理后台补齐 | 用户管理、会话质检、模型配置、模型日志、运营统计、系统设置 |
| H68-H70 | OSS 与安全 | 音频资产、签名 URL、用户资产鉴权、CORS、限流、审计日志、敏感信息检查 |
| H70-H72 | 最终验收 | 全链路测试、CI、README、依赖/原创说明、演示脚本、截图/录屏、主分支可运行证明 |

## 6. PR 切分计划

每个 PR 只做一件事，但允许并行分支开发。不得在最后一天一次性导入全部代码。

| PR | 主题 | 内容 |
| --- | --- | --- |
| PR-0 | 元配置与参赛规则 | 已有配置、模板、CI、AGENTS、README |
| PR-1 | 项目脚手架 | `frontend/`、`backend/`、Docker Compose、健康检查 |
| PR-2 | 数据库全量迁移 | V1 全部 schema、seed、Alembic、测试数据 |
| PR-3 | 鉴权与用户 | 注册、登录、JWT、用户画像、设置、onboarding |
| PR-4 | 场景系统 | 用户端场景页、场景 API、短语、Rubric |
| PR-5 | 后台内容管理 | 场景、Prompt、Rubric、短语 CRUD |
| PR-6 | 会话 REST | 创建/结束会话、turn、transcript、历史基础 |
| PR-7 | 练习房间 UI | 麦克风、字幕、AI 区、纠错卡、打断、结束 |
| PR-8 | Realtime Gateway | WebSocket 协议、音频流、状态同步、重连 |
| PR-9 | 百炼 Provider | Realtime、ASR/TTS/Omni、临时 Key、模型日志 |
| PR-10 | 纠错与评分 | 结构化纠错、发音/流利度指标、错题保存 |
| PR-11 | 课后报告 | 异步报告、维度评分、CEFR、建议、报告页 |
| PR-12 | 复习系统 | 错题本、短语本、间隔复习、学习路径 |
| PR-13 | 历史与资产 | 历史回看、录音回放、OSS、签名 URL |
| PR-14 | 后台运营 | 用户、会话质检、模型配置、日志、统计、设置 |
| PR-15 | 稳定化与演示 | 权限、限流、错误态、README、演示脚本、最终验收 |

## 7. API 完成清单

### Auth/User

- `POST /api/v1/auth/register`
- `POST /api/v1/auth/login`
- `POST /api/v1/auth/refresh`
- `POST /api/v1/auth/logout`
- `GET /api/v1/me`
- `PATCH /api/v1/me/profile`
- `PATCH /api/v1/me/settings`

### Scenarios

- `GET /api/v1/scenario-categories`
- `GET /api/v1/scenarios`
- `GET /api/v1/scenarios/{scenario_id}`
- `GET /api/v1/scenarios/{scenario_id}/phrases`
- `GET /api/v1/scenarios/{scenario_id}/rubric`

### Practice

- `POST /api/v1/practice/sessions`
- `POST /api/v1/realtime/token`
- `GET /api/v1/practice/sessions/{session_id}`
- `POST /api/v1/practice/sessions/{session_id}/audio-assets`
- `GET /api/v1/practice/sessions/{session_id}/audio-assets`
- `GET /api/v1/audio-assets/{asset_id}`
- `PATCH /api/v1/practice/sessions/{session_id}/end`
- `GET /api/v1/practice/sessions/{session_id}/turns`
- `GET /api/v1/practice/sessions/{session_id}/transcripts`
- `POST /api/v1/practice/sessions/{session_id}/hint`
- `POST /api/v1/practice/sessions/{session_id}/regenerate`
- `GET /api/v1/practice/sessions/{session_id}/report`
- `WS /ws/practice/{session_id}`

### Learning

- `GET /api/v1/history`
- `GET /api/v1/mistakes`
- `PATCH /api/v1/mistakes/{mistake_id}`
- `GET /api/v1/vocabulary`
- `POST /api/v1/vocabulary`
- `PATCH /api/v1/vocabulary/{item_id}`
- `GET /api/v1/learning-path`
- `GET /api/v1/daily-tasks`
- `POST /api/v1/feedback`

### Admin

- `GET/POST/PATCH/DELETE /api/v1/admin/scenarios`
- `GET/POST/PATCH/DELETE /api/v1/admin/prompts`
- `GET/POST/PATCH/DELETE /api/v1/admin/rubrics`
- `GET/POST/PATCH/DELETE /api/v1/admin/phrases`
- `GET/PATCH /api/v1/admin/users`
- `GET /api/v1/admin/sessions`
- `GET /api/v1/admin/model-logs`
- `GET /api/v1/admin/analytics`
- `GET/PATCH /api/v1/admin/settings`

## 8. 验收标准

### 用户全链路

- 新用户能注册、完成 onboarding、进入 dashboard。
- 用户能选择任一场景，配置 AI 角色、难度、时长、纠错模式、音色。
- 用户能完成至少 5 轮实时语音对话。
- 练习房间能显示用户字幕、AI 字幕、AI 音频或可听回复、连接状态和纠错卡。
- 用户能打断 AI 回复、结束会话、进入报告页。
- 报告页展示总分、维度分、CEFR、亮点、问题、错题、推荐短语、下一步任务。
- 历史页能打开旧会话、转写、录音和报告。
- 错题本和短语复习能保存、标记、复习。
- 发音专项训练能完成跟读并生成发音/流利度反馈。

### 管理后台

- 管理员能新增、编辑、下架场景。
- 管理员能维护 Prompt、Rubric、短语。
- 管理员能查看用户、会话质检、模型调用日志和基础运营统计。
- 管理员能调整模型配置和系统设置。

### 技术与安全

- 前端不暴露永久百炼 API Key、OSS Secret、数据库连接串。
- 后端所有用户资产查询必须校验 `user_id`。
- OSS 使用私有 Bucket 和签名 URL。
- WebSocket 会话必须鉴权并校验用户拥有该 session。
- CI 运行 frontend lint/typecheck/build 和 backend ruff/black/mypy/pytest。
- Docker Compose 能启动本地完整环境。
- README 必须列明第三方依赖和原创功能部分。

## 9. 风险处理

72 小时全量 V1 的主要风险是集成失败，而不是功能缺失。因此风险处理必须是“真实路径优先，降级路径兜底”，不能删除功能。

| 风险 | 处理 |
| --- | --- |
| 百炼 Realtime 接入失败 | 保留同一 UI/API 下的 text+ASR fallback；功能仍完整，只标注实时语音质量降级 |
| OSS 权限未配置 | 使用同一 `StorageService` 接口切换本地存储；演示后补 OSS 环境变量 |
| 后台页面太多 | 使用统一 CRUD Table/Form 模板批量实现，不删除页面 |
| 数据表太多 | 首个迁移一次性建齐 V1 schema，服务层逐步接入 |
| 发音评测难度高 | V1 实现 ASR/音频指标/跟读 WER/停顿/语速/填充词；音素级 API 作为增强接口预留 |
| 72 小时测试不足 | 每个 PR 至少有 smoke test；最终做端到端手工验收和关键自动化测试 |

## 10. 执行要求

- 第 0 小时必须初始化 Git 和远程仓库，后续所有开发通过 PR 完成。
- 每 6 小时至少形成一个可运行合并点。
- 每个 PR 描述必须包含功能描述、使用方式、实现思路、测试方式。
- 每个 PR 合并后主分支必须可运行。
- 所有新增依赖必须写入 README 的依赖与原创说明。
- 不允许最后一天一次性导入全部代码。
- 不允许提交真实密钥。

# FluentPal 功能清单

| 文档属性 | 值 |
| --- | --- |
| 项目 | FluentPal - AI 英语口语练习应用 |
| 代码基线 | origin/main @ `555839d` (2026-06-07) |
| 文档用途 | 功能盘点、人工功能测试范围界定、验收对照 |
| 配套文档 | [API 设计](../api-design.md)、[系统架构图](system-architecture.md)、[流程图](flow-diagram.md) |

## 编号与状态约定

- 功能编号：`FP-<模块代号>-<两位序号>`。
- 状态：已完成、条件可用、部分实现、规划中。
- 条件可用表示功能链路已实现，但依赖外部密钥、网络、供应商能力或测试环境。

## 1. 认证与账户（AUTH）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-AUTH-01 | 用户注册 | 邮箱、密码、显示名注册，自动创建 profile 与 settings | `/auth/register` | `POST /auth/register` | 已完成 |
| FP-AUTH-02 | 用户登录 | 邮箱/密码登录，设置 HttpOnly access/refresh cookies，并在响应体回显 access token 以兼容程序化客户端 | `/auth/login` | `POST /auth/login` | 已完成 |
| FP-AUTH-03 | 会话刷新 | 使用 HttpOnly refresh cookie 轮换刷新会话，服务端持久化 `refresh_sessions` | 客户端自动 | `POST /auth/refresh` | 已完成 |
| FP-AUTH-04 | 登出 | 吊销当前 refresh session 并清理 session cookies | 导航栏 | `POST /auth/logout` | 已完成 |
| FP-AUTH-05 | 当前用户信息 | 获取登录用户资料 | 全局 | `GET /me` | 已完成 |
| FP-AUTH-06 | 角色与守卫 | learner/admin 角色隔离，管理端 AdminGuard 路由守卫 | `/admin/*` | `require_admin` 依赖 | 已完成 |

备注：issue #12 已关闭，浏览器主认证路径已使用 HttpOnly cookie sessions，并保留程序化客户端兼容 access token。

## 2. 新手引导与个人资料（USER）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-USER-01 | 新手引导 | 目标等级、学习目标、每日分钟数分步设置 | `/onboarding` | `PATCH /me/profile` | 已完成 |
| FP-USER-02 | 个人资料编辑 | 母语、目标等级、行业、口音偏好等 | `/profile` | `PATCH /me/profile` | 已完成 |
| FP-USER-03 | 偏好设置 | 音频保存开关、纠错模式、AI 语音、界面语言 | `/settings` | `PATCH /me/settings` | 已完成 |
| FP-USER-04 | 学习仪表盘 | 统计卡片、学习路径、每日任务与快捷导航 | `/dashboard` | `GET /me`、`GET /history`、`GET /learning-path`、`GET /daily-tasks` | 已完成 |

## 3. 场景内容（SCEN）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-SCEN-01 | 场景分类 | 分类列表与过滤 | `/scenarios` | `GET /scenario-categories` | 已完成 |
| FP-SCEN-02 | 场景列表 | 分页、按分类和等级过滤的活跃场景 | `/scenarios` | `GET /scenarios` | 已完成 |
| FP-SCEN-03 | 场景详情 | AI 角色、用户角色、目标、等级、开场白 | `/scenarios/[id]` | `GET /scenarios/{id}` | 已完成 |
| FP-SCEN-04 | 场景短语 | 常用短语、翻译、使用说明和标签 | 场景详情页 | `GET /scenarios/{id}/phrases` | 已完成 |
| FP-SCEN-05 | 评分量表 | 场景维度量表展示 | 场景详情页 | `GET /scenarios/{id}/rubric` | 已完成 |

备注：种子数据包含 3 个活跃场景和 4 个分类，可经管理后台扩充。

## 4. 练习会话（PRAC）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-PRAC-01 | 练习配置 | 场景、时长、纠错模式、AI 语音、角色和学习目标 | `/practice/new` | `POST /practice/sessions` | 已完成 |
| FP-PRAC-02 | 实时语音对话 | 麦克风采集经 WebSocket 转发到后端，再由 DashScope/Bailian 或 fallback 会话返回文本/音频回复 | `/practice/[sessionId]` | `WS /ws/practice/{id}` | 条件可用 |
| FP-PRAC-03 | 实时令牌 | 后端签发短期 scoped realtime token，不暴露供应商密钥；WS 也可使用 HttpOnly session cookie | 内部 | `POST /realtime/token` | 已完成 |
| FP-PRAC-04 | 即时纠错卡片 | 按回合生成语法/表达纠错并推送 `correction.card` | 练习房间 | WS 事件 `correction.card` | 条件可用 |
| FP-PRAC-05 | 打断（barge-in） | 用户可中止 AI 当前回复 | 练习房间 | WS 事件 `barge_in` | 已完成 |
| FP-PRAC-06 | 供应商降级 | 供应商不可达、无密钥或中途失败时切换 deterministic fallback | 自动 | WS 内部 | 已完成 |
| FP-PRAC-07 | 提示（hint） | 练习中获取表达提示 | 练习房间 | `POST .../hint` | 部分实现 |
| FP-PRAC-08 | 重新生成回复 | 重新生成 AI 当前回复 | 练习房间 | `POST .../regenerate` | 部分实现 |
| FP-PRAC-09 | 结束会话 | 标记会话结束并创建/排队报告分析 | 练习房间 | `PATCH .../end` 或 WS `end` | 已完成 |
| FP-PRAC-10 | 对话轮次/转录查询 | 轮次列表与转录片段 | 报告/回顾 | `GET .../turns`、`GET .../transcripts` | 已完成 |
| FP-PRAC-11 | 音频上传与回放 | 音频资产上传、签名 URL 播放，支持 OSS 或本地回退 | 练习/历史 | `POST/GET .../audio-assets` | 已完成 |

备注：FP-PRAC-02/04 的真实 AI 音频链路依赖有效 `DASHSCOPE_API_KEY` 和稳定供应商连接；fallback 路径可用于本地演示和测试。FP-PRAC-07/08 当前仍是固定内容占位。

## 5. 练习报告（REPT）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-REPT-01 | 报告生成 | 总分、CEFR 估计、维度得分、优点/弱点、建议 | `/practice/[id]/report` | `GET .../report` | 已完成 |
| FP-REPT-02 | 报告兜底 | 无供应商时通过 mock/fallback 行为保持流程不中断 | 自动 | 同上 | 已完成 |
| FP-REPT-03 | 异步报告任务 | 结束会话后创建 pending report，通过 Redis 队列和 `report-worker` 生成 ready/failed 结果；无 worker 时本地回退 | 练习结束/报告页 | `PATCH .../end`、`GET .../report` | 已完成 |

备注：issue #11 已关闭。报告已具备 pending/ready/failed 状态和幂等重试；量表加权评分仍在 issue #22 中规划。

## 6. 学习中心（LEARN）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-LEARN-01 | 练习历史 | 会话列表，链接到报告 | `/history` | `GET /history` | 已完成 |
| FP-LEARN-02 | 错题本 | 纠错项收录、状态流转、下次复习时间 | `/mistakes` | `GET/PATCH /mistakes` | 已完成 |
| FP-LEARN-03 | 词汇本 | 短语保存、掌握度管理 | `/vocabulary` | `GET/POST/PATCH /vocabulary` | 已完成 |
| FP-LEARN-04 | 发音评估 | 支持文本启发式 fallback 和可选音频资产/provider-backed 评估，结果持久化到 `pronunciation_assessments` | `/pronunciation` | `POST /pronunciation/assess` | 条件可用 |
| FP-LEARN-05 | 学习路径 | 学习计划、复习任务、每日任务聚合 | `/dashboard` | `GET /learning-path` | 已完成 |
| FP-LEARN-06 | 每日任务 | 用户每日任务列表 | `/dashboard` | `GET /daily-tasks` | 已完成 |
| FP-LEARN-07 | 用户反馈 | 会话评分与评论 | 练习结束 | `POST /feedback` | 已完成 |

备注：issue #10 已关闭。真实音频评估依赖供应商能力；无密钥时保留确定性文本启发式 fallback。

## 7. 国际化（I18N）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-I18N-01 | 中英双语切换 | zh-CN / en 全站切换，偏好持久化 | 设置/导航 | `PATCH /me/settings` | 已完成 |

## 8. 管理后台（ADMIN）

| 编号 | 功能 | 说明 | 前端入口 | 后端接口 | 状态 |
| --- | --- | --- | --- | --- | --- |
| FP-ADMIN-01 | 管理首页 | 统计卡片与工作台导航 | `/admin` | `GET /admin/analytics` | 已完成 |
| FP-ADMIN-02 | 场景管理 | 场景 CRUD 与激活/停用 | `/admin/scenarios` | `/admin/scenarios` CRUD | 已完成 |
| FP-ADMIN-03 | 提示词管理 | Prompt 版本 CRUD | `/admin/prompts` | `/admin/prompts` CRUD | 已完成 |
| FP-ADMIN-04 | 短语管理 | 场景短语 CRUD | `/admin/phrases` | `/admin/phrases` CRUD | 已完成 |
| FP-ADMIN-05 | 量表管理 | 评分量表与维度 CRUD | `/admin/rubrics` | `/admin/rubrics` CRUD | 已完成 |
| FP-ADMIN-06 | 用户管理 | 用户列表、状态更新 | `/admin/users` | `GET/PATCH /admin/users` | 已完成 |
| FP-ADMIN-07 | 会话审计 | 全量练习会话查看 | `/admin/sessions` | `GET /admin/sessions` | 已完成 |
| FP-ADMIN-08 | 模型调用日志 | 供应商调用记录（模型、延迟、成败） | `/admin/model-logs` | `GET /admin/model-logs` | 已完成 |
| FP-ADMIN-09 | 数据分析 | 用户数、会话数、完成数等汇总 | `/admin/analytics` | `GET /admin/analytics` | 已完成 |
| FP-ADMIN-10 | 模型配置 | 能力到模型名映射管理 | `/admin/settings` | `GET/PATCH /admin/settings` | 已完成 |

备注：所有关键用户与管理端操作写入 `audit_logs`。

## 9. 平台与基础设施（INFRA）

| 编号 | 功能 | 说明 | 状态 |
| --- | --- | --- | --- |
| FP-INFRA-01 | 健康检查 | `GET /health` 存活探针 | 已完成 |
| FP-INFRA-02 | 接口限流 | Redis 计数，默认 600 次/分钟，超限返回 429 | 已完成 |
| FP-INFRA-03 | 数据库迁移 | Alembic 版本化 schema，`AUTO_MIGRATE` 可在本地/开发环境启动时自动迁移 | 已完成 |
| FP-INFRA-04 | 种子数据 | 演示账号、管理员账号、分类、场景、短语、量表、模型配置、学习路径和每日任务 | 已完成 |
| FP-INFRA-05 | 对象存储 | Aliyun OSS 上传和签名播放，未配置时本地 `storage/` 回退 | 已完成 |
| FP-INFRA-06 | 审计日志 | 用户与管理员关键操作留痕 | 已完成 |
| FP-INFRA-07 | Windows 兼容 | Selector 事件循环策略、`python -m uvicorn` 启动规范、Proactor 快速失败守卫 | 已完成 |
| FP-INFRA-08 | CORS / JWT / Cookie 配置 | 环境变量驱动 `BACKEND_CORS_ORIGINS`、`JWT_SECRET`、session cookie 设置 | 已完成 |
| FP-INFRA-09 | RAG 知识库表 | `knowledge_documents` / `knowledge_chunks` 表结构已建，无面向用户的业务功能 | 部分实现 |
| FP-INFRA-10 | CI 质量门禁 | 前端 format/typecheck/lint/test/build 与后端 lint/format/typecheck/runtime 分离 | 已完成 |

## 10. 规划中 / 未完成（来自开放 issue）

| 编号 | 功能 | 来源 | 状态 |
| --- | --- | --- | --- |
| FP-PLAN-01 | 核心流程浏览器 E2E 覆盖 | issue #18 | 规划中 |
| FP-PLAN-02 | 基于练习证据的自适应学习推荐 | issue #21 | 规划中 |
| FP-PLAN-03 | 按场景量表加权评分练习报告 | issue #22 | 规划中 |

## 统计摘要

| 状态 | 数量 |
| --- | --- |
| 已完成 | 51 |
| 条件可用 | 3 |
| 部分实现 | 3 |
| 规划中 | 3 |

建议测试范围：已完成、条件可用、部分实现共 57 项纳入人工功能测试；规划中项不纳入当前验收范围。

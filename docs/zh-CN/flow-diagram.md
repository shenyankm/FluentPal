# FluentPal 流程图

本文档描述学习者主流程和管理员分支流程。

```mermaid
flowchart TD
    Start["打开 FluentPal"]
    AuthDecision{"是否已有有效会话？"}
    Login["登录或注册"]
    Onboarding{"是否需要新手引导？"}
    OnboardingPage["完成 onboarding\n目标等级 / 学习目标 / 每日分钟"]
    Dashboard["进入 dashboard"]
    ChoosePath{"选择任务"}

    ScenarioList["浏览场景列表"]
    ScenarioDetail["查看场景详情\n短语 / 量表 / 开场白"]
    PracticeSetup["配置练习\n时长 / 纠错模式 / AI 语音"]
    PracticeRoom["实时练习房间\nWebSocket 对话 / 纠错 / barge-in"]
    UploadAudio["可选：上传录音资产"]
    EndSession["结束会话"]
    ReportPending{"报告是否 ready？"}
    PendingView["显示 pending/failed 状态"]
    ReportView["查看练习报告"]
    ReviewLearning["复习错题本 / 词汇本 / 发音评估"]

    Settings["更新 profile/settings/i18n"]
    AdminDecision{"是否 admin？"}
    AdminHome["管理后台首页"]
    AdminContent["管理场景 / 短语 / 提示词 / 量表"]
    AdminUsers["管理用户 / 会话 / 模型日志 / 模型配置"]
    Audit["写入 audit_logs 和 model_call_logs"]

    Start --> AuthDecision
    AuthDecision -- 否 --> Login
    Login --> Onboarding
    AuthDecision -- 是 --> Dashboard
    Onboarding -- 是 --> OnboardingPage --> Dashboard
    Onboarding -- 否 --> Dashboard
    Dashboard --> ChoosePath
    ChoosePath -- 场景练习 --> ScenarioList --> ScenarioDetail --> PracticeSetup --> PracticeRoom
    PracticeRoom --> UploadAudio --> EndSession
    PracticeRoom --> EndSession
    EndSession --> ReportPending
    ReportPending -- 否 --> PendingView --> ReportPending
    ReportPending -- 是 --> ReportView --> ReviewLearning --> Dashboard
    ChoosePath -- 学习中心 --> ReviewLearning --> Dashboard
    ChoosePath -- 设置 --> Settings --> Dashboard
    ChoosePath -- 管理后台 --> AdminDecision
    AdminDecision -- 否 --> Dashboard
    AdminDecision -- 是 --> AdminHome --> AdminContent --> Audit
    AdminHome --> AdminUsers --> Audit
    Audit --> AdminHome
```

## 流程说明

- 学习者核心路径是：认证、场景选择、练习配置、实时练习、结束会话、报告查看、复习沉淀。
- 报告页需要兼容 `pending`、`ready`、`failed` 三种状态。
- 管理员路径通过 AdminGuard 限制，只对 role 为 `admin` 的用户开放。
- 管理端内容修改、模型配置、练习事件和供应商调用会写入审计或模型日志。

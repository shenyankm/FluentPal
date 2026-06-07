# FluentPal 用例图

Mermaid 没有原生 UML 用例图语法，本文档使用 flowchart 表达参与者、系统边界和用例关系。

```mermaid
flowchart LR
    Learner["参与者：Learner"]
    Admin["参与者：Admin"]
    Provider["外部系统：AI Provider\nDashScope/Bailian"]
    Worker["后台参与者：Report Worker"]

    subgraph FluentPal["FluentPal 系统边界"]
        Register["注册 / 登录 / 刷新 / 登出"]
        Profile["维护个人资料和偏好"]
        Browse["浏览场景和详情"]
        Practice["配置并进行实时口语练习"]
        Corrections["接收纠错卡片"]
        Audio["上传和回放录音"]
        Report["查看练习报告"]
        Mistakes["复习错题本"]
        Vocabulary["管理词汇本"]
        Pronunciation["进行发音评估"]
        Feedback["提交用户反馈"]
        I18n["切换中英文界面"]

        AdminScenarios["管理场景"]
        AdminPrompts["管理提示词"]
        AdminRubrics["管理量表"]
        AdminPhrases["管理短语"]
        AdminUsers["管理用户"]
        AdminSessions["查看会话审计"]
        AdminModels["查看模型日志和配置模型"]
        Analytics["查看数据分析"]

        RealtimeAI["实时语音 / 文本生成"]
        CorrectionAI["纠错生成"]
        ReportJob["异步报告生成"]
        SpeechAI["发音评估"]
    end

    Learner --> Register
    Learner --> Profile
    Learner --> Browse
    Learner --> Practice
    Learner --> Corrections
    Learner --> Audio
    Learner --> Report
    Learner --> Mistakes
    Learner --> Vocabulary
    Learner --> Pronunciation
    Learner --> Feedback
    Learner --> I18n

    Admin --> Register
    Admin --> AdminScenarios
    Admin --> AdminPrompts
    Admin --> AdminRubrics
    Admin --> AdminPhrases
    Admin --> AdminUsers
    Admin --> AdminSessions
    Admin --> AdminModels
    Admin --> Analytics

    Practice --> RealtimeAI
    Corrections --> CorrectionAI
    Report --> ReportJob
    Pronunciation --> SpeechAI
    RealtimeAI --> Provider
    CorrectionAI --> Provider
    SpeechAI --> Provider
    Worker --> ReportJob
    ReportJob --> Provider
```

## 参与者说明

| 参与者 | 说明 |
| --- | --- |
| Learner | 普通学习者，使用场景练习、学习中心、报告和设置。 |
| Admin | 管理员，继承学习者的认证能力，并可访问后台内容、用户、会话、模型和分析功能。 |
| AI Provider | DashScope/Bailian，提供实时语音、纠错、报告和发音评估能力。 |
| Report Worker | 后台任务进程，消费 Redis 队列并更新 `session_reports`。 |

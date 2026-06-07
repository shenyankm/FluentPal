# FluentPal Use Case Diagram

Mermaid does not provide native UML use-case syntax, so this document uses a flowchart to show actors, the system boundary, and use-case relationships.

```mermaid
flowchart LR
    Learner["Actor: Learner"]
    Admin["Actor: Admin"]
    Provider["External system: AI Provider\nDashScope/Bailian"]
    Worker["Background actor: Report Worker"]

    subgraph FluentPal["FluentPal system boundary"]
        Register["Register / login / refresh / logout"]
        Profile["Maintain profile and preferences"]
        Browse["Browse scenarios and details"]
        Practice["Configure and run realtime speaking practice"]
        Corrections["Receive correction cards"]
        Audio["Upload and replay recordings"]
        Report["View practice report"]
        Mistakes["Review mistake notebook"]
        Vocabulary["Manage vocabulary notebook"]
        Pronunciation["Run pronunciation assessment"]
        Feedback["Submit user feedback"]
        I18n["Switch Chinese/English UI"]

        AdminScenarios["Manage scenarios"]
        AdminPrompts["Manage prompts"]
        AdminRubrics["Manage rubrics"]
        AdminPhrases["Manage phrases"]
        AdminUsers["Manage users"]
        AdminSessions["Review session audit"]
        AdminModels["View model logs and configure models"]
        Analytics["View analytics"]

        RealtimeAI["Realtime speech / text generation"]
        CorrectionAI["Correction generation"]
        ReportJob["Async report generation"]
        SpeechAI["Pronunciation assessment"]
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

## Actor Notes

| Actor | Description |
| --- | --- |
| Learner | Regular learner who uses scenario practice, the learning center, reports, and settings. |
| Admin | Administrator who inherits authentication capabilities and can access backend content, user, session, model, and analytics functions. |
| AI Provider | DashScope/Bailian, which provides realtime speech, correction, report, and pronunciation assessment capabilities. |
| Report Worker | Background task process that consumes the Redis queue and updates `session_reports`. |

# FluentPal Flow Diagram

This document describes the main learner flow and the admin branch.

```mermaid
flowchart TD
    Start["Open FluentPal"]
    AuthDecision{"Valid session exists?"}
    Login["Login or register"]
    Onboarding{"Onboarding needed?"}
    OnboardingPage["Complete onboarding\ntarget level / goals / daily minutes"]
    Dashboard["Enter dashboard"]
    ChoosePath{"Choose task"}

    ScenarioList["Browse scenario list"]
    ScenarioDetail["View scenario detail\nphrases / rubric / opening prompt"]
    PracticeSetup["Configure practice\nduration / correction mode / AI voice"]
    PracticeRoom["Realtime practice room\nWebSocket dialogue / corrections / barge-in"]
    UploadAudio["Optional: upload recording asset"]
    EndSession["End session"]
    ReportPending{"Report ready?"}
    PendingView["Show pending/failed state"]
    ReportView["View practice report"]
    ReviewLearning["Review mistakes / vocabulary / pronunciation"]

    Settings["Update profile/settings/i18n"]
    AdminDecision{"Is admin?"}
    AdminHome["Admin home"]
    AdminContent["Manage scenarios / phrases / prompts / rubrics"]
    AdminUsers["Manage users / sessions / model logs / model settings"]
    Audit["Write audit_logs and model_call_logs"]

    Start --> AuthDecision
    AuthDecision -- No --> Login
    Login --> Onboarding
    AuthDecision -- Yes --> Dashboard
    Onboarding -- Yes --> OnboardingPage --> Dashboard
    Onboarding -- No --> Dashboard
    Dashboard --> ChoosePath
    ChoosePath -- Scenario practice --> ScenarioList --> ScenarioDetail --> PracticeSetup --> PracticeRoom
    PracticeRoom --> UploadAudio --> EndSession
    PracticeRoom --> EndSession
    EndSession --> ReportPending
    ReportPending -- No --> PendingView --> ReportPending
    ReportPending -- Yes --> ReportView --> ReviewLearning --> Dashboard
    ChoosePath -- Learning center --> ReviewLearning --> Dashboard
    ChoosePath -- Settings --> Settings --> Dashboard
    ChoosePath -- Admin console --> AdminDecision
    AdminDecision -- No --> Dashboard
    AdminDecision -- Yes --> AdminHome --> AdminContent --> Audit
    AdminHome --> AdminUsers --> Audit
    Audit --> AdminHome
```

## Flow Notes

- The core learner path is authentication, scenario selection, practice setup, realtime practice, session end, report review, and learning review.
- The report page must handle `pending`, `ready`, and `failed` states.
- Admin routes are guarded by AdminGuard and are available only to users with role `admin`.
- Admin content changes, model settings, practice events, and provider calls are persisted in audit or model logs.

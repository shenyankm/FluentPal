# FluentPal Database ER Diagram

This document summarizes the main table relationships from the current ORM models and Alembic migrations. Fields are limited to the columns that help explain relationships and business boundaries.

```mermaid
erDiagram
    users ||--|| user_profiles : owns
    users ||--|| user_settings : owns
    users ||--o{ refresh_sessions : has
    users ||--o{ practice_sessions : starts
    users ||--o{ audio_assets : uploads
    users ||--o{ corrections : receives
    users ||--o{ session_reports : receives
    users ||--o{ mistake_items : reviews
    users ||--o{ vocabulary_items : saves
    users ||--o{ review_tasks : has
    users ||--o{ learning_paths : follows
    users ||--o{ daily_tasks : has
    users ||--o{ pronunciation_assessments : receives
    users ||--o{ user_feedback : submits
    users ||--o{ audit_logs : acts
    users ||--o{ knowledge_documents : creates
    users ||--o{ model_call_logs : triggers

    scenario_categories ||--o{ scenarios : groups
    scenarios ||--o{ scenario_phrases : provides
    scenarios ||--o{ rubrics : scores_with
    rubrics ||--o{ rubric_dimensions : contains
    scenarios ||--o{ practice_sessions : selected_for
    scenarios ||--o{ vocabulary_items : contextualizes
    scenarios ||--o{ knowledge_documents : anchors

    practice_sessions ||--o{ conversation_turns : contains
    practice_sessions ||--o{ transcript_segments : contains
    practice_sessions ||--o{ corrections : contains
    practice_sessions ||--|| session_reports : summarizes
    practice_sessions ||--o{ audio_assets : stores
    practice_sessions ||--o{ pronunciation_assessments : evaluates
    practice_sessions ||--o{ user_feedback : receives
    practice_sessions ||--o{ model_call_logs : logs

    conversation_turns ||--o{ transcript_segments : aligns
    conversation_turns ||--o{ corrections : corrected_by
    conversation_turns ||--o{ user_feedback : receives
    conversation_turns ||--o{ model_call_logs : logs
    corrections ||--o{ mistake_items : saved_as
    audio_assets ||--o{ pronunciation_assessments : referenced_by
    knowledge_documents ||--o{ knowledge_chunks : split_into

    users {
        string id PK
        string email UK
        string display_name
        string role
        string status
    }
    user_profiles {
        string id PK
        string user_id FK
        string target_level
        json goals
    }
    user_settings {
        string id PK
        string user_id FK
        string correction_mode
        string ui_language
    }
    refresh_sessions {
        string id PK
        string user_id FK
        string token_hash UK
        datetime expires_at
        datetime revoked_at
    }
    scenario_categories {
        string id PK
        string slug UK
        string title
    }
    scenarios {
        string id PK
        string category_id FK
        string slug UK
        string level
        boolean is_active
    }
    scenario_phrases {
        string id PK
        string scenario_id FK
        text text
        json tags
    }
    rubrics {
        string id PK
        string scenario_id FK
        string title
        boolean is_active
    }
    rubric_dimensions {
        string id PK
        string rubric_id FK
        string name
        float weight
    }
    prompt_versions {
        string id PK
        string prompt_type
        int version
        boolean is_active
    }
    practice_sessions {
        string id PK
        string user_id FK
        string scenario_id FK
        string status
        datetime started_at
        datetime ended_at
    }
    conversation_turns {
        string id PK
        string session_id FK
        int turn_index
        string speaker
        text text
    }
    transcript_segments {
        string id PK
        string session_id FK
        string turn_id FK
        string speaker
        text text
    }
    corrections {
        string id PK
        string user_id FK
        string session_id FK
        string turn_id FK
        string error_type
        string status
    }
    session_reports {
        string id PK
        string user_id FK
        string session_id FK
        string status
        int attempts
        float overall_score
    }
    audio_assets {
        string id PK
        string user_id FK
        string session_id FK
        string storage_provider
        text object_key
    }
    pronunciation_assessments {
        string id PK
        string user_id FK
        string session_id FK
        string audio_asset_id FK
        float score
    }
    mistake_items {
        string id PK
        string user_id FK
        string correction_id FK
        string status
    }
    vocabulary_items {
        string id PK
        string user_id FK
        string scenario_id FK
        int mastery
    }
    review_tasks {
        string id PK
        string user_id FK
        string task_type
        string status
    }
    learning_paths {
        string id PK
        string user_id FK
        int current_step
        json plan
    }
    daily_tasks {
        string id PK
        string user_id FK
        string task_type
        string status
    }
    model_configs {
        string id PK
        string capability UK
        string provider
        string model_name
    }
    model_call_logs {
        string id PK
        string user_id FK
        string session_id FK
        string turn_id FK
        string status
    }
    user_feedback {
        string id PK
        string user_id FK
        string session_id FK
        string turn_id FK
        int rating
    }
    audit_logs {
        string id PK
        string actor_user_id FK
        string action
        string target_type
    }
    knowledge_documents {
        string id PK
        string scenario_id FK
        string created_by FK
        text source_uri
    }
    knowledge_chunks {
        string id PK
        string document_id FK
        int chunk_index
    }
```

## Grouping Notes

- User domain: `users`, `user_profiles`, `user_settings`, and `refresh_sessions` support accounts, preferences, and cookie session rotation.
- Scenario domain: `scenario_categories`, `scenarios`, `scenario_phrases`, `rubrics`, `rubric_dimensions`, and `prompt_versions` support content and scoring configuration.
- Practice domain: `practice_sessions`, `conversation_turns`, `transcript_segments`, `corrections`, `session_reports`, `audio_assets`, and `pronunciation_assessments` record realtime practice and report evidence.
- Learning domain: `mistake_items`, `vocabulary_items`, `review_tasks`, `learning_paths`, and `daily_tasks` support review and learning plans.
- Operations domain: `model_configs`, `model_call_logs`, `user_feedback`, `audit_logs`, `knowledge_documents`, and `knowledge_chunks` support management, audit, model configuration, and reserved RAG structures.

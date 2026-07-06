# Mapper Field Reference Guide

**Purpose:** Quick reference for domain property → ORM field mappings used in all mappers.

---

## UserMapper

```python
# Domain: User entity
# ORM: UserModel

email                → email
password.value       → password_hash  # NOT hashed_password
full_name            → full_name
role                 → role  # "candidate" → "user", "admin" → "admin"
is_active            → is_active
is_verified          → is_verified
last_login_at        → last_login_at
```

**Role Mapping:**
- Domain "candidate" → ORM "user"
- Domain "admin" → ORM "admin"
- ORM "premium" → Domain "candidate" (treat as candidate)

---

## ResumeMapper

```python
# Domain: Resume entity
# ORM: ResumeModel

file_info.path       → file_url  # NOT file_path
file_info.name       → file_name
file_info.file_type  → file_type
file_info.size_bytes → file_size_bytes
parsed_content       → parsed_data  # JSONB field
is_primary           → is_active  # NOT is_primary
uploaded_at          → uploaded_at
parsed_at            → parsed_at
```

---

## InterviewSessionMapper

```python
# Domain: InterviewSession entity
# ORM: InterviewSessionModel

interview_type       → interview_type  # Direct mapping
status               → status  # See status mapping below
job_description_id   → jd_id  # NOT job_description_id
context              → session_metadata  # NOT context
duration_seconds     → duration_secs
started_at           → started_at
completed_at         → completed_at
```

**Status Mapping (Domain → ORM):**
- "pending" → "PENDING"
- "in_progress" → "ACTIVE"
- "paused" → "PAUSED"
- "completing" → "COMPLETING"
- "completed" → "COMPLETED"
- "failed" → "FAILED"
- "abandoned" → "ABANDONED"

**Status Mapping (ORM → Domain):**
- "PENDING" → "pending"
- "ACTIVE" → "in_progress"
- "PAUSED" → "paused"
- "COMPLETING" → "completing"
- "COMPLETED" → "completed"
- "FAILED" → "failed"
- "ABANDONED" → "abandoned"

---

## QuestionMapper

```python
# Domain: Question entity
# ORM: QuestionModel

question_text        → question_text
question_type        → question_type  # See type mapping below
difficulty           → difficulty
sequence_number      → sequence_no  # NOT sequence_number
expected_duration    → expected_duration_secs
context              → question_metadata
asked_at             → generated_at  # NOT asked_at
```

**Question Type Mapping:**
- "opening" → "OPENING"
- "technical" → "TECHNICAL"
- "behavioral" → "BEHAVIORAL"
- "follow_up" → "FOLLOW_UP"
- "clarification" → "CLARIFICATION"
- "stress" → "STRESS"
- "closing" → "CLOSING"

---

## AnswerMapper

```python
# Domain: Answer entity
# ORM: AnswerModel

answer_text          → transcript_text  # NOT answer_text
audio_url            → audio_url
duration_seconds     → duration_secs  # Float, NOT int
transcription_confidence → stt_confidence  # NOT transcription_confidence
metadata             → answer_metadata
answered_at          → answered_at
```

---

## AnswerScoreMapper

```python
# Domain: AnswerScore entity (scores 0-100)
# ORM: ScoreModel (scores 0-10)

# ALL SCORES REQUIRE SCALE CONVERSION: domain/10 → ORM, ORM*10 → domain

relevance_score      → relevance  # 0-100 → 0-10
depth_score          → depth  # 0-100 → 0-10
clarity_score        → clarity  # 0-100 → 0-10
confidence_score     → confidence_tone  # 0-100 → 0-10
overall_score        → overall_score  # 0-100 → 0-10
feedback             → reasoning  # NOT feedback
scored_at            → scored_at
```

**Scale Conversion Functions:**
```python
def _score_to_orm(domain_score: int) -> float:
    """Convert domain score (0-100) to ORM score (0-10)"""
    return domain_score / 10.0

def _score_to_domain(orm_score: float) -> int:
    """Convert ORM score (0-10) to domain score (0-100)"""
    return int(orm_score * 10)
```

---

## InterviewReportMapper

```python
# Domain: InterviewReport entity
# ORM: ReportModel

overall_score        → overall_score  # 0-100 → 0-10 (scale conversion)
strengths            → strengths  # List[str] → JSON
areas_for_improvement → weaknesses  # NOT areas_for_improvement
detailed_feedback    → improvement_plan + summary  # Composite field
recommendations      → recommendations  # List[str] → JSON
metadata             → raw_analysis  # Dict → JSONB
generated_at         → generated_at
```

**Composite Field Mapping:**
- `detailed_feedback` (domain) splits into:
  - `improvement_plan` (ORM, required)
  - `summary` (ORM, optional)
- Reconstruction: `f"{summary}\n\n{improvement_plan}"` if both present

---

## Common Patterns

### UUID Handling
```python
# Domain → ORM
str(entity.id)  # UUID to string

# ORM → Domain
UUID(model.id)  # String to UUID
```

### Datetime Handling
```python
# Domain → ORM
entity.created_at  # Direct assignment (datetime)

# ORM → Domain
model.created_at  # Direct assignment (datetime)
```

### Enum Conversions
Use mapping dictionaries for clear, explicit conversions:
```python
_STATUS_TO_ORM = {
    SessionStatus.PENDING: "PENDING",
    SessionStatus.IN_PROGRESS: "ACTIVE",
    # ...
}

_STATUS_TO_DOMAIN = {
    "PENDING": SessionStatus.PENDING,
    "ACTIVE": SessionStatus.IN_PROGRESS,
    # ...
}
```

### Optional Field Handling
```python
# Always check for None before conversion
file_name=file_info.name if file_info else None
```

### List/Dict to JSON
```python
# Domain → ORM (JSONB)
strengths=entity.strengths  # List → JSON (automatic)
metadata=entity.metadata    # Dict → JSONB (automatic)

# ORM → Domain
strengths=list(model.strengths) if model.strengths else []
metadata=dict(model.raw_analysis) if model.raw_analysis else {}
```

---

## Critical Field Name Differences

**AVOID THESE COMMON MISTAKES:**

| ❌ Wrong ORM Field | ✅ Correct ORM Field | Entity |
|-------------------|---------------------|--------|
| hashed_password | password_hash | UserModel |
| file_path | file_url | ResumeModel |
| is_primary | is_active | ResumeModel |
| job_description_id | jd_id | InterviewSessionModel |
| context | session_metadata | InterviewSessionModel |
| sequence_number | sequence_no | QuestionModel |
| asked_at | generated_at | QuestionModel |
| answer_text | transcript_text | AnswerModel |
| duration_seconds | duration_secs | AnswerModel (also float not int) |
| transcription_confidence | stt_confidence | AnswerModel |
| feedback | reasoning | ScoreModel |
| areas_for_improvement | weaknesses | ReportModel |

---

## Testing Checklist

When writing tests for mappers:

1. ✅ Test entity → model conversion (to_model)
2. ✅ Test model → entity conversion (to_entity)
3. ✅ Test model update (update_model)
4. ✅ Test enum conversions (both directions)
5. ✅ Test scale conversions (0-100 ↔ 0-10)
6. ✅ Test UUID handling
7. ✅ Test datetime handling
8. ✅ Test None/optional field handling
9. ✅ Test nested object mapping (scores, metadata)
10. ✅ Test composite field mapping (report detailed_feedback)

---

**Last Updated:** Phase 3 Completion (2026-07-05)  
**Status:** Validated against all ORM models  
**Used By:** All repository implementations in infrastructure layer

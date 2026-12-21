# Database Design & Schema Specification
## AI-Powered Student Digital Wellbeing and Social Media Resilience Assistant

---

### 1. Entity-Relationship Overview

The database design adheres to clean document-oriented schemas in MongoDB with logical references, timestamps, and indexing.

```mermaid
erDiagram
    USERS ||--o{ USAGE_RECORDS : logs
    USERS ||--o{ SENTIMENT_ANALYSES : screens
    USERS ||--o{ CYBERBULLYING_ANALYSES : screens
    USERS ||--o{ WELLBEING_SCORES : computes
    USERS ||--o{ RECOMMENDATIONS : receives
    USERS ||--o{ ASSISTANT_CONVERSATIONS : chats

    USERS {
        string _id PK
        string name
        string email UK
        string password_hash
        string institution
        string role
        float dailyGoalHours
        datetime createdAt
    }

    USAGE_RECORDS {
        string _id PK
        string userId FK
        string date
        string platform
        int durationMinutes
        int sessions
        string purpose
        string notes
        datetime createdAt
    }

    SENTIMENT_ANALYSES {
        string _id PK
        string userId FK
        string text
        string sentiment
        float confidence
        datetime createdAt
    }

    CYBERBULLYING_ANALYSES {
        string _id PK
        string userId FK
        string text
        string category
        float confidence
        string riskLevel
        datetime createdAt
    }

    WELLBEING_SCORES {
        string _id PK
        string userId FK
        int overallScore
        string category
        object factors
        datetime calculatedAt
    }
```

---

### 2. Collection Specifications

#### 1. `users` Collection
Stores registered student and administrator credentials and preferences.
```json
{
  "_id": "uuid-v4-string",
  "name": "Alex Johnson",
  "email": "student@university.edu",
  "password": "hashed_pbkdf2_sha256_string",
  "institution": "Department of Information Technology",
  "role": "student", // 'student' or 'admin'
  "dailyGoalHours": 4.0,
  "createdAt": "2026-11-20T06:00:00Z"
}
```
- **Indexes:** `email` (Unique, Ascending).

#### 2. `usage_records` Collection
Contains voluntarily submitted application screen times.
```json
{
  "_id": "uuid-v4-string",
  "userId": "uuid-user-reference",
  "date": "2026-11-20",
  "platform": "Instagram",
  "durationMinutes": 60,
  "sessions": 4,
  "purpose": "Socializing / Messaging",
  "notes": "Checked department announcements",
  "createdAt": "2026-11-20T06:15:00Z"
}
```
- **Indexes:** `userId` (Ascending), `date` (Descending).

#### 3. `sentiment_analyses` Collection
Stores voluntarily consented sentiment scan outputs.
```json
{
  "_id": "uuid-v4-string",
  "userId": "uuid-user-reference",
  "text": "Feeling excited about presenting our AI project today!",
  "sentiment": "positive", // 'positive', 'neutral', 'negative'
  "confidence": 0.94,
  "createdAt": "2026-11-20T06:20:00Z"
}
```

#### 4. `cyberbullying_analyses` Collection
Stores voluntarily consented harm detection outputs for personal safety records.
```json
{
  "_id": "uuid-v4-string",
  "userId": "uuid-user-reference",
  "text": "Screened incoming comment string...",
  "category": "Insulting language", // 'Non-bullying', 'Insulting language', 'Harassment', 'Threatening language', 'Hate-related language'
  "confidence": 0.88,
  "riskLevel": "Medium", // 'Low', 'Medium', 'High', 'Severe'
  "createdAt": "2026-11-20T06:25:00Z"
}
```

#### 5. Privacy & Data Isolation Policy
1. Student text messages, raw inputs, and passwords are never exposed to administrators.
2. The `admin` role is restricted to platform-level aggregations (total students, system-wide app distributions, and model performance metrics).
3. Complete account erasure (`DELETE /api/auth/delete-account`) cascades across all collections, deleting all documents referencing the user's ID.

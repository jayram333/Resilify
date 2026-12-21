# REST API Documentation
## AI-Powered Student Digital Wellbeing and Social Media Resilience Assistant

**Base URL:** `http://localhost:8000/api`  
**Interactive Swagger Docs:** `http://localhost:8000/docs`

---

### Authentication & User Management

#### `POST /auth/register`
Registers a new student account.
- **Request Body:**
  ```json
  {
    "name": "Alex Johnson",
    "email": "alex@university.edu",
    "password": "Password@123",
    "institution": "Dept of IT"
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "access_token": "jwt_token_string",
    "token_type": "bearer",
    "user": {
      "id": "uuid",
      "name": "Alex Johnson",
      "email": "alex@university.edu",
      "institution": "Dept of IT",
      "role": "student",
      "dailyGoalHours": 4.0
    }
  }
  ```

#### `POST /auth/login`
Authenticates student or administrator.
- **Request Body:**
  ```json
  {
    "email": "student@university.edu",
    "password": "Student@123"
  }
  ```

#### `GET /auth/me`
Retrieves currently authenticated user profile.
- **Headers:** `Authorization: Bearer <token>`

#### `PUT /auth/profile`
Updates profile details or daily screen-time target.
- **Request Body:**
  ```json
  {
    "name": "Alex Johnson",
    "institution": "Dept of IT",
    "dailyGoalHours": 3.5
  }
  ```

#### `DELETE /auth/delete-account`
Permanently purges student account and all linked records.

---

### Digital Usage Monitoring

#### `POST /usage`
Logs a voluntary screen-time session.
- **Request Body:**
  ```json
  {
    "date": "2026-11-20",
    "platform": "Instagram",
    "durationMinutes": 90,
    "sessions": 4,
    "purpose": "Socializing / Messaging",
    "notes": "Group study discussion"
  }
  ```

#### `GET /usage`
Returns array of user's screen-time records sorted by date descending.

#### `GET /usage/summary`
Returns aggregated hours, weekly averages, and platform percentage distribution.

#### `DELETE /usage/{id}`
Deletes an individual usage record.

---

### Android Automatic Tracking & App Limits (Mobile API)

#### `POST /usage/mobile/devices/register`
Registers an Android mobile device running the Resilify AI Companion app.
- **Request Body:**
  ```json
  {
    "deviceId": "android-a1b2c3d4",
    "deviceModel": "Samsung Galaxy S23",
    "osVersion": "Android 14 (API 34)",
    "appVersion": "1.0.0"
  }
  ```

#### `GET /usage/mobile/devices`
Returns all registered Android devices for the authenticated student.

#### `DELETE /usage/mobile/devices/{deviceId}`
Unregisters and disconnects an Android companion device.

#### `POST /usage/mobile/sync`
Idempotent batch synchronization endpoint invoked by Android WorkManager (every 15 minutes or manual trigger).
- **Request Body:**
  ```json
  {
    "deviceId": "android-a1b2c3d4",
    "deviceModel": "Samsung Galaxy S23",
    "syncTimestamp": "2026-11-20T18:00:00Z",
    "records": [
      {
        "packageName": "com.instagram.android",
        "appName": "Instagram",
        "durationMinutes": 45,
        "date": "2026-11-20",
        "sessions": 6,
        "lastUsedTimestamp": 1732114800000,
        "deviceId": "android-a1b2c3d4"
      }
    ]
  }
  ```
- **Deduplication Key:** `userId + deviceId + packageName + date` (upserted without duplicates).

#### `GET /usage/mobile/status`
Returns live synchronization status, active devices count, today's total screen time, and latest tracked app records.

#### `GET /usage/mobile/history`
Returns aggregated historical usage records filtered by date range (`today`, `yesterday`, `week`, `month`) with per-app durations.

#### `GET /usage/limits`
Returns all configured per-app daily usage allowances with default presets for popular social media and productivity apps.

#### `POST /usage/limits`
Configures or overrides a daily screen-time allowance for an application.
- **Request Body:**
  ```json
  {
    "appName": "YouTube",
    "packageName": "com.google.android.youtube",
    "dailyLimitMinutes": 90,
    "enabled": true
  }
  ```

#### `PUT /usage/limits/{limitId}`
Updates an existing limit's threshold or enabled status.

#### `DELETE /usage/limits/{limitId}`
Removes an app limit.

#### `POST /usage/mobile/alerts`
Logs a threshold breach alert event (`warning_80` or `exceeded_100`). Deduplicated per app per day.

---

### AI Text Analytics

#### `POST /ai/sentiment/analyze`
Evaluates text for emotional valence.
- **Request Body:**
  ```json
  {
    "text": "Feeling excited about completing our final project presentation!",
    "consent_to_store": true
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "sentiment": "positive",
    "confidence": 0.94,
    "summary": "Text exhibits encouraging, constructive emotional markers.",
    "suggestion": "Acknowledge progress and share positive reinforcement with peers.",
    "scores": { "positive": 0.94, "neutral": 0.04, "negative": 0.02 }
  }
  ```

#### `POST /ai/cyberbullying/analyze`
Scans incoming messages for harmful content.
- **Request Body:**
  ```json
  {
    "text": "Sample incoming comment string...",
    "consent_to_store": true
  }
  ```
- **Response (200 OK):**
  ```json
  {
    "category": "Insulting language",
    "confidence": 0.88,
    "riskLevel": "Medium",
    "safeResponse": "Do not participate in escalatory retaliation...",
    "limitations": "Predictions are probabilistic linguistic classifications...",
    "categoryBreakdown": { "Insulting language": 0.88, "Non-bullying": 0.08 }
  }
  ```

---

### Digital Wellbeing Scoring & Recommendations

#### `GET /wellbeing/score`
Calculates indicative 5-factor wellbeing score (0-100).
- **Formula:** $0.30 \times \text{ScreenTime} + 0.20 \times \text{Consistency} + 0.20 \times \text{GoalCompliance} + 0.15 \times \text{Breaks} + 0.15 \times \text{Valence}$

#### `POST /wellbeing/recalculate`
Recalculates score with subjective daily check-in responses.

#### `GET /recommendations`
Retrieves personalized behavioral interventions tailored to student consumption.

---

### Wellness Assistant & Reports

#### `POST /assistant/chat`
Conversational chat answering wellness questions.
- **Request Body:** `{"message": "How can I avoid doomscrolling before sleep?"}`

#### `GET /analytics/export-pdf`
Generates and downloads an academic PDF wellness report.

---

### Administration

#### `GET /admin/dashboard`
Returns platform-wide metrics, aggregate hours, and student directory (Admin only).

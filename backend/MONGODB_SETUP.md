# MongoDB Atlas Setup Guide for Resilify AI

This guide explains how to configure **MongoDB Atlas** as the cloud database for **Resilify AI** using the **Official PyMongo Async API (`AsyncMongoClient`)** and Python 3.11.

---

## 1. Create a MongoDB Atlas Account
1. Go to [https://www.mongodb.com/cloud/atlas/register](https://www.mongodb.com/cloud/atlas/register).
2. Sign up with your email or Google account and complete onboarding.

---

## 2. Create a MongoDB Atlas Cluster
1. Click **+ Create** (or **Build a Database**).
2. Choose **M0 Free** (shared cloud tier — ideal for academic and development workloads).
3. Select a cloud provider (AWS, Google Cloud, or Azure) and the geographic region closest to your backend server.
4. Set a cluster name (e.g., `ResilifyCluster`) and click **Create Deployment**.

---

## 3. Create a Database User
1. In the left sidebar under **Security**, select **Database Access**.
2. Click **Add New Database User**.
3. Choose **Password** authentication.
4. Enter a username (e.g., `resilify_app`) and generate a strong password (avoid unescaped special characters like `@`, `:`, `/`, `#`, `%`, or URL-encode them using `urllib.parse.quote_plus`).
5. Under **Database User Privileges**, select **Read and write to any database** (or restrict read/write specifically to `digital_wellbeing_db` for least-privilege production security).
6. Click **Add User**.

---

## 4. Configure Network Access
1. In the left sidebar under **Security**, select **Network Access**.
2. Click **Add IP Address**.
3. For local development testing:
   - Click **Add Current IP Address** (recommended), or
   - Use **Allow Access from Anywhere** (`0.0.0.0/0`) strictly for temporary testing or dynamic cloud servers.
4. Click **Confirm** and wait ~1 minute for status to turn **Active**.

---

## 5. Obtain Your Connection URI
1. Go to **Database** in the left sidebar and click **Connect** next to your cluster.
2. Select **Drivers**.
3. Choose **Python** (version **3.11 or later** / PyMongo 4.13+).
4. Copy the `mongodb+srv://...` connection string. It looks like:
   ```
   mongodb+srv://<username>:<password>@<cluster>.mongodb.net/?retryWrites=true&w=majority
   ```
5. Replace `<username>` and `<password>` with your database user credentials.

---

## 6. Where to Create and Configure `backend/.env`
Create or edit the environment file at:

```
backend/.env
```

*(This file is listed in `.gitignore` so credentials are never committed to GitHub.)*

---

## 7. Configure `MONGODB_URI` and Required Variables
Paste the following template into `backend/.env` and replace the placeholder values with your real credentials:

```env
MONGODB_URI=mongodb+srv://YOUR_USERNAME:YOUR_PASSWORD@YOUR_CLUSTER.mongodb.net/?retryWrites=true&w=majority
DATABASE_NAME=digital_wellbeing_db
SECRET_KEY=YOUR_SECURE_RANDOM_SECRET
GEMINI_API_KEY=YOUR_GEMINI_API_KEY
APP_ENV=development
ALLOW_JSON_FALLBACK=true
```

### Generating a Secure `SECRET_KEY`
Run this command in PowerShell or terminal to generate a strong 64-character secret:
```powershell
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

---

## 8. Install Backend Dependencies
Ensure Python 3.11 is active and install the PyMongo Async (`pymongo>=4.13,<5`) and `dnspython` dependencies:

```powershell
pip install -r backend/requirements.txt
```

---

## 9. Start the FastAPI Backend
From the project root directory (`final/`):

```powershell
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

Expected console output when connected to Atlas:
```
[DB] Connected to MongoDB successfully (database='digital_wellbeing_db').
[DB] MongoDB indexes verified successfully.
```

---

## 10. Verify the Connection
Open your browser or use PowerShell/curl to check the health endpoint:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

Expected response when MongoDB Atlas is connected:
```json
{
  "status": "healthy",
  "database": "mongodb",
  "environment": "development",
  "databaseConnected": true,
  "fallbackMode": false,
  "ml_models": {
    "sentiment": "active",
    "cyberbullying": "active"
  }
}
```

If MongoDB is unreachable in development mode with `ALLOW_JSON_FALLBACK=true`, `/api/health` explicitly reports `"database": "fallback_store"`.

---

## 11. Troubleshooting Authentication & Network Errors

| Error | Cause | Fix |
| :--- | :--- | :--- |
| `bad auth : Authentication failed` | Wrong database username/password or unescaped special characters in password | Verify credentials in Atlas **Database Access**; URL-encode special characters in password. |
| `ServerSelectionTimeoutError` / `Timeout` | Your IP is blocked by Atlas firewall or corporate/campus network blocks port `27017` | Whitelist your IP in Atlas **Network Access**; check firewall/VPN. |
| `ConfigurationError: The "dnspython" module must be installed` | Missing DNS SRV dependency | Run `pip install dnspython>=2.6.0` (included in `backend/requirements.txt`). |
| `MongoDB connection failed and JSON fallback is disabled` | `APP_ENV=production` or `ALLOW_JSON_FALLBACK=false` when Atlas is unreachable | Fix `MONGODB_URI` & Network Access before launching production. |

---

## 12. Production Deployment Security Checklist
When deploying to Render, Railway, AWS, or another cloud host:
1. Set `APP_ENV=production` and `ALLOW_JSON_FALLBACK=false`.
2. Set a strong unique `SECRET_KEY` (at least 24+ characters; never reuse development keys).
3. Restrict `CORS_ORIGINS` env var to your exact frontend domain (e.g., `https://resilify.vercel.app`).
4. Set `SEED_DEMO_USERS=false` and bootstrap an admin account via `ADMIN_BOOTSTRAP_EMAIL` and `ADMIN_BOOTSTRAP_PASSWORD`.
5. Never expose `MONGODB_URI` in `frontend/.env` or Android app code. All frontend and Android apps communicate strictly with FastAPI REST APIs.

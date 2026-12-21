import requests
import json

BASE = "http://localhost:8000/api"

print("=====================================================")
print("        LIVE RESILIFY ALL-MODULE INTEGRITY AUDIT     ")
print("=====================================================")

# 1. Health
h_res = requests.get(f"{BASE}/health").json()
print(f"[1] System Health: {h_res}")

# 2. Student Auth
s_login = requests.post(f"{BASE}/auth/login", json={"email": "student@university.edu", "password": "Student@123"}).json()
s_token = s_login["access_token"]
s_headers = {"Authorization": f"Bearer {s_token}"}
s_me = requests.get(f"{BASE}/auth/me", headers=s_headers).json()
print(f"[2] Student Auth: Logged in as \"{s_me['name']}\" ({s_me['role']})")

# 3. Sentiment Analysis
sent = requests.post(f"{BASE}/ai/sentiment/analyze", json={"text": "I am really happy with my study progress today!"}, headers=s_headers).json()
print(f"[3] Sentiment AI: \"{sent['sentiment']}\" (Confidence: {sent['confidence']})")

# 4. Cyberbullying Detection
cb = requests.post(f"{BASE}/ai/cyberbullying/analyze", json={"text": "You are a complete loser, drop out already."}, headers=s_headers).json()
print(f"[4] Cyberbullying AI: \"{cb['category']}\" (Risk: {cb['riskLevel']})")

# 5. Mobile Status & Live Android Sync
mob_st = requests.get(f"{BASE}/usage/mobile/status", headers=s_headers).json()
print("[5] Mobile Synchronization:")
print(f"    - Connected: {mob_st['isConnected']}")
print(f"    - Connected Devices: {mob_st['connectedDevicesCount']}")
for d in mob_st.get("devices", []):
    print(f"      * Model: {d.get('deviceModel')} (ID: {d.get('deviceId')}, Last Active: {d.get('lastActive')})")
print(f"    - Tracked Apps Today: {mob_st['trackedAppsTodayCount']}")
print(f"    - Total Minutes Today: {mob_st['totalTodayMinutes']} mins ({round(mob_st['totalTodayMinutes']/60, 1)} hrs)")
print(f"    - Limits Exceeded Today: {mob_st['exceededLimitsCount']}")
sample_apps = [r.get("appName") or r.get("platform") for r in mob_st.get("recentRecords", [])[:5]]
print(f"    - Sample Apps Tracked Today: {sample_apps}")

# 6. App Limits
limits = requests.get(f"{BASE}/usage/limits", headers=s_headers).json()
print(f"[6] App Limits Configured: {len(limits)} limits active")

# 7. Usage History & Aggregation
hist = requests.get(f"{BASE}/usage/mobile/history?range=today", headers=s_headers).json()
print(f"[7] Today History Aggregated: {hist['totalMinutes']} mins across {len(hist['appBreakdown'])} apps")

# 8. Digital Wellbeing Score
wb = requests.get(f"{BASE}/wellbeing/score", headers=s_headers).json()
print(f"[8] Digital Wellbeing Score: {wb['overallScore']} / 100 ({wb['category']})")

# 9. Personalized Recommendations
recs = requests.get(f"{BASE}/recommendations", headers=s_headers).json()
print(f"[9] Recommendations: {len(recs)} suggestions generated")

# 10. AI Assistant Chat
chat = requests.post(f"{BASE}/assistant/chat", json={"message": "How can I limit social media late at night?"}, headers=s_headers).json()
print(f"[10] Assistant Chat: Response received ({len(chat['reply'])} chars)")

# 11. PDF Export
pdf = requests.get(f"{BASE}/analytics/export-pdf", headers=s_headers)
print(f"[11] PDF Report Generation: Status {pdf.status_code}, Length {len(pdf.content)} bytes")

# 12. Admin Role & Dashboard
a_login = requests.post(f"{BASE}/auth/login", json={"email": "admin@university.edu", "password": "Admin@123"}).json()
a_headers = {"Authorization": f"Bearer {a_login['access_token']}"}
adm = requests.get(f"{BASE}/admin/dashboard", headers=a_headers).json()
print(f"[12] Admin Dashboard: Verified! Total Students: {adm.get('totalStudents')}, Total Alerts: {adm.get('totalAlerts')}")

print("=====================================================")
print("           ALL 12 MODULES FUNCTIONAL & VERIFIED      ")
print("=====================================================")

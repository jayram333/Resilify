import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const srcDir = path.resolve(__dirname, '../src');

const readSrc = (relPath) => fs.readFileSync(path.join(srcDir, relPath), 'utf8');

test('DashboardPage has zero hardcoded fallback counts and polls automatically when visible', () => {
  const code = readSrc('pages/DashboardPage.jsx');
  assert.ok(!code.includes('|| 23'), 'Must not substitute fake 23 fallback for 0 sentiment analyses');
  assert.ok(!code.includes('|| 14'), 'Must not substitute fake 14 fallback for 0 positive count');
  assert.ok(!code.includes('|| 18'), 'Must not substitute fake 18 fallback for 0 cyberbullying checks');
  assert.ok(!code.includes('|| 2'), 'Must not substitute fake 2 fallback for 0 flagged count');
  assert.match(code, /visibilitychange/);
  assert.match(code, /setInterval/);
  assert.match(code, /\/analytics\/dashboard/);
});

test('UsageTrackerPage polls automatically, shows sync telemetry, and displays sub-minute usage', () => {
  const code = readSrc('pages/UsageTrackerPage.jsx');
  assert.match(code, /visibilitychange/);
  assert.match(code, /lastCollectionTime/);
  assert.match(code, /lastFailedSyncTime/);
  assert.match(code, /shortSessionSeconds/);
  assert.match(code, /\/usage\/mobile\/status/);
  assert.match(code, /\/usage\/mobile\/history/);
});

test('AnalyticsPage fetches real MongoDB reports and refreshes automatically', () => {
  const code = readSrc('pages/AnalyticsPage.jsx');
  assert.match(code, /\/analytics\/reports/);
  assert.match(code, /visibilitychange/);
  assert.match(code, /setInterval/);
});

test('Navbar polls live backend notifications and supports mark-all-read', () => {
  const code = readSrc('components/Navbar.jsx');
  assert.match(code, /\/notifications\?limit=25/);
  assert.match(code, /\/notifications\/read-all/);
});

test('AdminDashboardPage supports daily CSV/PDF exports and real database overview cards', () => {
  const code = readSrc('pages/AdminDashboardPage.jsx');
  assert.match(code, /\/admin\/dashboard/);
  assert.match(code, /\/admin\/reports\/daily\/export/);
  assert.match(code, /\/admin\/analytics/);
  assert.match(code, /\/admin\/audit-logs/);
});

test('api.js resolves LAN hostname dynamically for mobile browser access without hardcoded IP', () => {
  const code = readSrc('services/api.js');
  assert.match(code, /window\.location\.hostname/);
  assert.match(code, /X-Timezone/);
});

test('LoginPage restores Admin Login & User Login portals without demo quick-fill buttons or exposed credentials', () => {
  const code = readSrc('pages/LoginPage.jsx');
  const regCode = readSrc('pages/RegisterPage.jsx');
  const profCode = readSrc('pages/ProfilePage.jsx');
  const landingCode = readSrc('pages/LandingPage.jsx');
  const appCode = readSrc('App.jsx');

  assert.ok(!code.includes('admin@university.edu'), 'Must not contain legacy hardcoded admin email');
  assert.ok(!code.includes('Admin@123'), 'Must not contain legacy hardcoded admin password');
  assert.ok(!code.includes('Admin@333'), 'Must not contain demo admin password in LoginPage');
  assert.ok(!code.includes('23l31a12d7@gmail.com'), 'Must not contain demo admin email in LoginPage');
  assert.ok(!code.includes('student@university.edu'), 'Must not contain demo user email in LoginPage');
  assert.ok(!code.includes('Student@123'), 'Must not contain demo user password in LoginPage');
  assert.ok(!code.includes('Quick-Fill'), 'Must not render quick-fill demo section');
  assert.ok(!code.includes('Fill Demo'), 'Must not render Fill Demo buttons');
  assert.match(code, /User Login/);
  assert.match(code, /Admin Login/);
  assert.ok(!code.includes('University Email Address'), 'Must use Email Address rather than University Email Address');
  assert.match(regCode, /Create User Profile/);
  assert.match(regCode, /Location/);
  assert.ok(!regCode.includes('College / Institution'), 'Must use Location instead of College / Institution');
  assert.ok(!regCode.includes('University Email Address'), 'RegisterPage must use Email Address');
  assert.match(profCode, /User Profile/);
  assert.match(profCode, /Location/);
  assert.ok(!profCode.includes('College or Institution'), 'ProfilePage must use Location instead of College or Institution');
  assert.match(landingCode, /Start User Assessment/);
  assert.match(appCode, /path="\/admin\/login"/);
  assert.match(landingCode, /to="\/admin\/login"/);

  // Verify production dist bundle strips development-only demo credentials completely
  const distAssetsDir = path.resolve(__dirname, '../dist/assets');
  if (fs.existsSync(distAssetsDir)) {
    const jsFiles = fs.readdirSync(distAssetsDir).filter((f) => f.endsWith('.js'));
    assert.ok(jsFiles.length > 0, 'Expected compiled JS bundle in dist/assets');
    for (const file of jsFiles) {
      const bundle = fs.readFileSync(path.join(distAssetsDir, file), 'utf8');
      assert.ok(!bundle.includes('Admin@333'), `Production bundle ${file} must NOT contain dev admin password`);
      assert.ok(!bundle.includes('23l31a12d7@gmail.com'), `Production bundle ${file} must NOT contain dev admin email`);
    }
  }
});

test('SentimentPage and CyberbullyingPage do not generate fabricated local fallback predictions', () => {
  const sentCode = readSrc('pages/SentimentPage.jsx');
  const cbCode = readSrc('pages/CyberbullyingPage.jsx');
  assert.ok(!sentCode.includes('Local ML heuristic fallback'), 'Must not fabricate sentiment results');
  assert.ok(!cbCode.includes('Robust heuristic fallback'), 'Must not fabricate cyberbullying predictions');
  assert.match(sentCode, /\/ai\/sentiment\/history/);
  assert.match(cbCode, /\/ai\/cyberbullying\/history/);
});

test('ProfilePage and PrivacyPage protect fixed administrator identity', () => {
  const profCode = readSrc('pages/ProfilePage.jsx');
  const privCode = readSrc('pages/PrivacyPage.jsx');
  assert.match(profCode, /isAdmin/);
  assert.match(privCode, /isAdmin/);
});

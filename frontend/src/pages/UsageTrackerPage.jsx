import React, { useState, useEffect } from 'react';
import {
  Smartphone,
  Clock,
  PlusCircle,
  AlertTriangle,
  Calendar,
  Layers,
  Trash2,
  TrendingUp,
  CheckCircle2,
  Filter,
  RefreshCw,
  Sliders,
  ShieldCheck,
  ShieldAlert,
  ArrowUpRight,
  Edit2,
  Check,
  X,
  ExternalLink,
  Info,
  QrCode,
  Copy,
  Unlink,
  Lock,
  Key,
  Bell
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  Cell,
  PieChart,
  Pie
} from 'recharts';
import api from '../services/api';

const PLATFORMS = [
  'Instagram',
  'YouTube',
  'WhatsApp',
  'TikTok / Reels',
  'Reddit',
  'Twitter / X',
  'LinkedIn',
  'Gaming',
  'Chrome',
  'Spotify',
  'Other'
];

const PURPOSES = [
  'Academic / Study',
  'Entertainment',
  'Socializing / Messaging',
  'Work / Networking',
  'Unintentional Browsing'
];

const COLORS = ['#6366f1', '#ec4899', '#f59e0b', '#10b981', '#8b5cf6', '#06b6d4', '#3b82f6'];

const UsageTrackerPage = () => {
  const [activeTab, setActiveTab] = useState('overview'); // 'overview' | 'limits' | 'history' | 'manual'
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [alertMessage, setAlertMessage] = useState(null);

  // Mobile status & today's data
  const [mobileStatus, setMobileStatus] = useState({
    isConnected: false,
    connectedDevicesCount: 0,
    devices: [],
    lastSyncTimestamp: null,
    totalTodayMinutes: 0,
    trackedAppsTodayCount: 0,
    recentRecords: []
  });

  // App Limits
  const [appLimits, setAppLimits] = useState([]);
  const [editingLimitId, setEditingLimitId] = useState(null);
  const [editMinutesValue, setEditMinutesValue] = useState(60);

  // New limit modal
  const [showAddLimitModal, setShowAddLimitModal] = useState(false);
  const [newLimitForm, setNewLimitForm] = useState({
    appName: '',
    packageName: '',
    dailyLimitMinutes: 60
  });

  // Pairing modal state
  const [showPairingModal, setShowPairingModal] = useState(false);
  const [pairingData, setPairingData] = useState(null);
  const [pairingLoading, setPairingLoading] = useState(false);
  const [copiedCode, setCopiedCode] = useState(false);

  // Disconnect & Privacy Data Modals
  const [showDisconnectModal, setShowDisconnectModal] = useState(false);
  const [showDeleteDataModal, setShowDeleteDataModal] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);

  // Alert History state
  const [alertHistory, setAlertHistory] = useState([]);
  const [alertsLoading, setAlertsLoading] = useState(false);
  const [alertsError, setAlertsError] = useState('');

  // History state
  const [historyRange, setHistoryRange] = useState('today'); // 'today' | 'yesterday' | 'week' | 'month' | 'custom'
  const [customHistoryDate, setCustomHistoryDate] = useState('');
  const [historyData, setHistoryData] = useState({
    range: 'today',
    totalMinutes: 0,
    dailyBreakdown: [],
    appBreakdown: []
  });

  // Manual records state (preserved fallback)
  const [records, setRecords] = useState([]);
  const [submittingManual, setSubmittingManual] = useState(false);
  const [manualForm, setManualForm] = useState({
    date: new Date().toISOString().split('T')[0],
    platform: 'Instagram',
    durationMinutes: 60,
    sessions: 4,
    purpose: 'Socializing / Messaging',
    notes: '',
  });

  const fetchAlertHistory = async () => {
    setAlertsLoading(true);
    setAlertsError('');
    try {
      const res = await api.get('/usage/mobile/alerts');
      setAlertHistory(Array.isArray(res.data) ? res.data : []);
    } catch (e) {
      setAlertsError(e.response?.data?.detail || 'Failed to load screen-time alert history.');
    } finally {
      setAlertsLoading(false);
    }
  };

  // Fetch all tracking data (supports silent background polling without spinner flicker)
  const fetchAllData = async ({ silent = false } = {}) => {
    if (!silent) setLoading(true);
    try {
      const histPromise = historyRange === 'custom' && customHistoryDate
        ? api.get(`/usage/mobile/history?date=${customHistoryDate}`)
        : api.get(`/usage/mobile/history?range=${historyRange}`);

      const [statusRes, limitsRes, histRes, manualRes, alertsRes] = await Promise.allSettled([
        api.get('/usage/mobile/status'),
        api.get('/usage/limits'),
        histPromise,
        api.get('/usage'),
        api.get('/usage/mobile/alerts'),
      ]);

      if (statusRes.status === 'fulfilled') setMobileStatus(statusRes.value.data);
      if (limitsRes.status === 'fulfilled') setAppLimits(limitsRes.value.data);
      if (histRes.status === 'fulfilled') setHistoryData(histRes.value.data);
      if (manualRes.status === 'fulfilled') setRecords(manualRes.value.data);
      if (alertsRes.status === 'fulfilled' && Array.isArray(alertsRes.value.data)) {
        setAlertHistory(alertsRes.value.data);
      }
    } finally {
      if (!silent) setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    fetchAllData();
  }, []);

  // Automatically poll backend every 30s when page is visible + detect midnight rollover
  useEffect(() => {
    let lastLocalDate = new Date().toLocaleDateString('en-CA');
    const pollTimer = setInterval(() => {
      const currentLocalDate = new Date().toLocaleDateString('en-CA');
      const dateChanged = currentLocalDate !== lastLocalDate;
      if (dateChanged) {
        lastLocalDate = currentLocalDate;
        fetchAllData({ silent: true });
      } else if (document.visibilityState === 'visible') {
        fetchAllData({ silent: true });
      }
    }, 30000);

    const onVisChange = () => {
      if (document.visibilityState === 'visible') {
        fetchAllData({ silent: true });
      }
    };
    document.addEventListener('visibilitychange', onVisChange);
    return () => {
      clearInterval(pollTimer);
      document.removeEventListener('visibilitychange', onVisChange);
    };
  }, [historyRange, customHistoryDate]);

  const handleRefresh = async () => {
    setRefreshing(true);
    await fetchAllData();
  };

  const handleRangeChange = async (range) => {
    setHistoryRange(range);
    setCustomHistoryDate('');
    try {
      const res = await api.get(`/usage/mobile/history?range=${range}`);
      setHistoryData(res.data);
    } catch (e) {
      console.warn('History range load error:', e);
    }
  };

  const handleCustomDateChange = async (selectedDate) => {
    setCustomHistoryDate(selectedDate);
    if (!selectedDate) return;
    setHistoryRange('custom');
    try {
      const res = await api.get(`/usage/mobile/history?date=${selectedDate}`);
      setHistoryData(res.data);
    } catch (e) {
      console.warn('Custom date history error:', e);
    }
  };

  // Toggle limit enable/disable
  const handleToggleLimit = async (limit) => {
    try {
      const updated = await api.put(`/usage/limits/${limit.id}`, {
        enabled: !limit.enabled
      });
      setAppLimits(appLimits.map(l => l.id === limit.id ? updated.data : l));
    } catch (e) {
      console.error('Failed to toggle limit:', e);
    }
  };

  // Save edited limit
  const handleSaveEditLimit = async (limitId) => {
    try {
      const updated = await api.put(`/usage/limits/${limitId}`, {
        dailyLimitMinutes: Number(editMinutesValue)
      });
      setAppLimits(appLimits.map(l => l.id === limitId ? updated.data : l));
      setEditingLimitId(null);
    } catch (e) {
      console.error('Failed to update limit:', e);
    }
  };

  // Add new limit
  const handleAddLimit = async (e) => {
    e.preventDefault();
    try {
      const res = await api.post('/usage/limits', {
        appName: newLimitForm.appName.trim(),
        packageName: newLimitForm.packageName.trim() || `com.${newLimitForm.appName.toLowerCase().replace(/\s+/g, '')}.android`,
        dailyLimitMinutes: Number(newLimitForm.dailyLimitMinutes),
        enabled: true
      });
      setAppLimits([...appLimits, res.data]);
      setShowAddLimitModal(false);
      setNewLimitForm({ appName: '', packageName: '', dailyLimitMinutes: 60 });
    } catch (err) {
      console.error('Failed to add limit:', err);
    }
  };

  // Delete limit
  const handleDeleteLimit = async (limitId) => {
    try {
      await api.delete(`/usage/limits/${limitId}`);
      setAppLimits(appLimits.filter(l => l.id !== limitId));
    } catch (err) {
      console.error('Failed to delete limit:', err);
    }
  };

  // Manual submit handler
  const handleManualSubmit = async (e) => {
    e.preventDefault();
    setSubmittingManual(true);
    setAlertMessage(null);

    const minutes = Number(manualForm.durationMinutes);
    if (minutes > 240) {
      setAlertMessage({
        type: 'warning',
        text: `Notice: ${minutes / 60} hours logged for ${manualForm.platform}. This exceeds the recommended 3-hour daily threshold for single apps.`,
      });
    }

    try {
      const payload = {
        date: manualForm.date,
        platform: manualForm.platform,
        durationMinutes: minutes,
        sessions: Number(manualForm.sessions),
        purpose: manualForm.purpose,
        notes: manualForm.notes,
      };
      const res = await api.post('/usage', payload);
      setRecords([res.data, ...records]);
      setManualForm({
        ...manualForm,
        durationMinutes: 60,
        sessions: 3,
        notes: '',
      });
      fetchAllData();
    } catch (err) {
      const fallbackItem = {
        id: Date.now().toString(),
        ...manualForm,
        durationMinutes: minutes,
        sessions: Number(manualForm.sessions),
      };
      setRecords([fallbackItem, ...records]);
    } finally {
      setSubmittingManual(false);
    }
  };

  const handleManualDelete = async (id) => {
    try {
      await api.delete(`/usage/${id}`);
      setRecords(records.filter((r) => r.id !== id));
      fetchAllData();
    } catch (err) {
      setRecords(records.filter((r) => r.id !== id));
    }
  };

  // Device Pairing & Management Handlers
  const handleOpenPairingModal = async () => {
    setShowPairingModal(true);
    setPairingLoading(true);
    setCopiedCode(false);
    try {
      const res = await api.post('/usage/pairing-code/generate');
      setPairingData(res.data);
    } catch (err) {
      console.error('Failed to generate pairing code:', err);
      setAlertMessage({
        type: 'warning',
        text: 'Failed to generate mobile pairing code. Please try again.',
      });
    } finally {
      setPairingLoading(false);
    }
  };

  const handleCopyCode = () => {
    if (pairingData?.pairingCode) {
      navigator.clipboard.writeText(pairingData.pairingCode);
      setCopiedCode(true);
      setTimeout(() => setCopiedCode(false), 2000);
    }
  };

  const handleDisconnectDevice = async () => {
    setActionLoading(true);
    try {
      await api.post('/usage/device-disconnect');
      setShowDisconnectModal(false);
      setAlertMessage({
        type: 'info',
        text: 'Android companion device disconnected successfully.',
      });
      await fetchAllData();
    } catch (err) {
      console.error('Failed to disconnect device:', err);
    } finally {
      setActionLoading(false);
    }
  };

  const handleDeleteMobileData = async () => {
    setActionLoading(true);
    try {
      const res = await api.delete('/usage/mobile-data');
      setShowDeleteDataModal(false);
      setAlertMessage({
        type: 'info',
        text: res.data?.message || 'Mobile tracking history deleted successfully.',
      });
      await fetchAllData();
    } catch (err) {
      console.error('Failed to delete mobile data:', err);
    } finally {
      setActionLoading(false);
    }
  };

  // Format helpers
  const formatMins = (mins) => {
    const h = Math.floor(mins / 60);
    const m = mins % 60;
    if (h === 0) return `${m}m`;
    return `${h}h ${m > 0 ? `${m}m` : ''}`;
  };

  // Match records with limits for Today's Breakdown
  const limitsMap = {};
  (appLimits || []).forEach(l => {
    if (l && l.enabled) {
      if (l.appName) limitsMap[l.appName.toLowerCase()] = l;
      if (l.packageName) limitsMap[l.packageName.toLowerCase()] = l;
    }
  });

  const totalTodayMins = Number(mobileStatus.totalTodayMinutes || 0);
  const todayAppsList = (mobileStatus.recentRecords || []).map(r => {
    const appName = r.appName || r.platform || r.packageName || 'App';
    const pkg = r.packageName || '';
    const limit = limitsMap[appName.toLowerCase()] || (pkg ? limitsMap[pkg.toLowerCase()] : null);
    const limitMins = limit ? limit.dailyLimitMinutes : null;
    const ratio = limitMins ? (r.durationMinutes / limitMins) : 0;
    const daySharePct = totalTodayMins > 0 ? Math.round((r.durationMinutes / totalTodayMins) * 100) : 0;
    return {
      ...r,
      appName,
      packageName: pkg,
      limitMins,
      ratio,
      daySharePct,
      status: ratio >= 1.0 ? 'exceeded' : ratio >= 0.8 ? 'warning' : 'ok'
    };
  });

  // Calculate exceeded limits count
  const exceededCount = todayAppsList.filter(a => a.status === 'exceeded').length;
  const warningCount = todayAppsList.filter(a => a.status === 'warning').length;

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Digital Screen-Time &amp; Mobile Synchronization
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Real-time automatic foreground tracking from Android companion with per-app daily limit enforcement.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={handleOpenPairingModal}
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm shadow-indigo-500/20 hover:bg-indigo-500 transition"
          >
            <QrCode className="h-3.5 w-3.5" />
            Pair Android Device
          </button>
          <button
            onClick={handleRefresh}
            disabled={refreshing}
            className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 transition"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${refreshing ? 'animate-spin' : ''}`} />
            Sync Refresh
          </button>
        </div>
      </div>

      {/* Android Device Connection Status Banner */}
      <div className={`rounded-2xl border p-5 transition-all ${
        mobileStatus.isConnected
          ? 'border-emerald-200 bg-emerald-50/70 dark:border-emerald-900/40 dark:bg-emerald-950/20'
          : 'border-indigo-200 bg-indigo-50/60 dark:border-indigo-900/40 dark:bg-indigo-950/20'
      }`}>
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div className="flex items-start gap-3.5">
            <div className={`p-2.5 rounded-xl ${
              mobileStatus.isConnected
                ? 'bg-emerald-100 text-emerald-600 dark:bg-emerald-900/50 dark:text-emerald-400'
                : 'bg-indigo-100 text-indigo-600 dark:bg-indigo-900/50 dark:text-indigo-400'
            }`}>
              <Smartphone className="h-6 w-6" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                  {mobileStatus.isConnected ? 'Android Companion Connected & Active' : 'Resilify Android Companion'}
                </h3>
                {mobileStatus.isConnected ? (
                  <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-0.5 text-xs font-semibold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                    <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                    Live Syncing
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 rounded-full bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                    Waiting for Device
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs text-slate-600 dark:text-slate-300 max-w-2xl">
                {mobileStatus.isConnected
                  ? `Device: ${mobileStatus.devices?.[0]?.deviceModel || 'Android Device'} (${mobileStatus.devices?.[0]?.deviceId || 'android-main'}) · Last Upload: ${
                      mobileStatus.lastSyncTimestamp
                        ? new Date(mobileStatus.lastSyncTimestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                        : 'Awaiting first sync'
                    } · Timezone: ${mobileStatus.timezone || 'Local'} · Auto-refresh every 30s.`
                  : 'Install and connect the Resilify AI Android Companion app to automatically collect foreground app screen-time and receive 80% & 100% limit alerts.'}
              </p>
              {mobileStatus.isConnected && (
                <div className="mt-2 flex flex-wrap gap-x-4 gap-y-1 text-[11px] text-slate-500 dark:text-slate-400">
                  <span>
                    Last Collection: {mobileStatus.lastCollectionTime ? new Date(mobileStatus.lastCollectionTime).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : '—'}
                  </span>
                  <span>
                    Last Upload: {mobileStatus.lastSyncTimestamp ? new Date(mobileStatus.lastSyncTimestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Never'}
                  </span>
                  {mobileStatus.lastFailedSyncTime && (
                    <span className="text-rose-600 dark:text-rose-400">
                      Last Failed Sync: {new Date(mobileStatus.lastFailedSyncTime).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                    </span>
                  )}
                  {mobileStatus.diagnosticsSummary && (
                    <span>
                      Events Included: {Math.round((mobileStatus.diagnosticsSummary.includedAppSeconds || 0) / 60)}m · Short (&lt;30s): {mobileStatus.diagnosticsSummary.shortSessionSeconds || 0}s · Excluded System: {Math.round((mobileStatus.diagnosticsSummary.excludedSystemSeconds || 0) / 60)}m
                    </span>
                  )}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 shrink-0">
            {mobileStatus.isConnected ? (
              <>
                <button
                  onClick={handleRefresh}
                  className="rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-semibold text-white shadow-sm hover:bg-emerald-500 transition"
                >
                  Fetch Latest Sync
                </button>
                <button
                  onClick={() => setShowDisconnectModal(true)}
                  className="flex items-center gap-1.5 rounded-xl border border-rose-200 bg-white px-3 py-2 text-xs font-semibold text-rose-600 hover:bg-rose-50 dark:border-rose-900/50 dark:bg-slate-900 dark:text-rose-400 transition"
                  title="Disconnect Android Device"
                >
                  <Unlink className="h-3.5 w-3.5" />
                  Disconnect
                </button>
                <button
                  onClick={() => setShowDeleteDataModal(true)}
                  className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-600 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400 transition"
                  title="Purge mobile usage records for privacy"
                >
                  <Lock className="h-3.5 w-3.5" />
                  Privacy Purge
                </button>
              </>
            ) : (
              <>
                <button
                  onClick={handleOpenPairingModal}
                  className="flex items-center gap-1.5 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-indigo-500 transition"
                >
                  <QrCode className="h-3.5 w-3.5" />
                  Pair Device
                </button>
                <button
                  onClick={() => setActiveTab('manual')}
                  className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 transition"
                >
                  Manual Log
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="glass-card p-5">
          <div className="flex items-center justify-between">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Today's Tracked Time</p>
            <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
              {mobileStatus.currentDate || new Date().toLocaleDateString('en-CA')}
            </span>
          </div>
          <p className="mt-2 text-2xl font-black text-indigo-600 dark:text-indigo-400">
            {formatMins(mobileStatus.totalTodayMinutes || 0)}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {mobileStatus.trackedAppsTodayCount} active apps · {mobileStatus.timezone || 'Local'}
          </p>
        </div>

        <div className="glass-card p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Connected Devices</p>
          <p className="mt-2 text-2xl font-black text-emerald-600 dark:text-emerald-400">
            {mobileStatus.connectedDevicesCount} Device{mobileStatus.connectedDevicesCount === 1 ? '' : 's'}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {mobileStatus.isConnected ? 'Automatic sync active' : 'Awaiting mobile login'}
          </p>
        </div>

        <div className="glass-card p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Daily Limits Status</p>
          <div className="mt-2 flex items-baseline gap-2">
            <p className={`text-2xl font-black ${
              exceededCount > 0 ? 'text-rose-600 dark:text-rose-400' : 'text-slate-800 dark:text-white'
            }`}>
              {exceededCount} Exceeded
            </p>
            {warningCount > 0 && (
              <span className="text-xs font-semibold text-amber-500">({warningCount} at 80%)</span>
            )}
          </div>
          <p className="mt-1 text-xs text-slate-500">
            Across {appLimits.filter(l => l.enabled).length} active limits
          </p>
        </div>

        <div className="glass-card p-5">
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">Weekly Daily Average</p>
          <p className="mt-2 text-2xl font-black text-purple-600 dark:text-purple-400">
            {(records.length > 0 ? (records.reduce((a, b) => a + (b.durationMinutes || 0), 0) / (Math.max(1, new Set(records.map(r => r.date)).size) * 60)).toFixed(1) : '0.0')} hrs/day
          </p>
          <p className="mt-1 text-xs text-slate-500">Goal: &le; 4.0 hrs/day</p>
        </div>
      </div>

      {alertMessage && (
        <div className="flex items-center gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-800 dark:border-amber-900/40 dark:bg-amber-950/40 dark:text-amber-300">
          <AlertTriangle className="h-5 w-5 shrink-0 text-amber-600" />
          <p>{alertMessage.text}</p>
        </div>
      )}

      {/* Navigation Tabs */}
      <div className="flex overflow-x-auto border-b border-slate-200 dark:border-slate-800">
        <button
          onClick={() => setActiveTab('overview')}
          className={`flex items-center gap-2 border-b-2 px-5 py-3 text-sm font-semibold transition ${
            activeTab === 'overview'
              ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
          }`}
        >
          <Layers className="h-4 w-4" />
          Today's App Breakdown &amp; Limits
        </button>

        <button
          onClick={() => setActiveTab('limits')}
          className={`flex items-center gap-2 border-b-2 px-5 py-3 text-sm font-semibold transition ${
            activeTab === 'limits'
              ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
          }`}
        >
          <Sliders className="h-4 w-4" />
          Manage App Limits ({appLimits.length})
        </button>

        <button
          onClick={() => setActiveTab('history')}
          className={`flex items-center gap-2 border-b-2 px-5 py-3 text-sm font-semibold transition ${
            activeTab === 'history'
              ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
          }`}
        >
          <TrendingUp className="h-4 w-4" />
          Usage History &amp; Analytics
        </button>

        <button
          onClick={() => {
            setActiveTab('alerts');
            fetchAlertHistory();
          }}
          className={`flex items-center gap-2 border-b-2 px-5 py-3 text-sm font-semibold transition whitespace-nowrap ${
            activeTab === 'alerts'
              ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
          }`}
        >
          <Bell className="h-4 w-4" />
          Alert History ({alertHistory.length})
        </button>

        <button
          onClick={() => setActiveTab('manual')}
          className={`flex items-center gap-2 border-b-2 px-5 py-3 text-sm font-semibold transition whitespace-nowrap ${
            activeTab === 'manual'
              ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
              : 'border-transparent text-slate-500 hover:text-slate-700 dark:text-slate-400 dark:hover:text-slate-200'
          }`}
        >
          <PlusCircle className="h-4 w-4" />
          Manual Voluntary Log
        </button>
      </div>

      {/* TAB 1: TODAY'S LIVE APP BREAKDOWN & LIMIT STATUS */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="glass-card p-6">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
              <div>
                <h3 className="font-bold text-base text-slate-900 dark:text-white">
                  Today's Active Applications
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Tracked foreground duration compared against daily limits. Gentle alerts fire on mobile at 80% and 100%.
                </p>
              </div>
              <button
                onClick={() => setActiveTab('limits')}
                className="flex items-center gap-1.5 text-xs font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
              >
                <Sliders className="h-3.5 w-3.5" />
                Configure App Limits
              </button>
            </div>

            {todayAppsList.length === 0 ? (
              <div className="text-center py-12">
                <Clock className="h-10 w-10 text-slate-300 dark:text-slate-600 mx-auto mb-3" />
                <h4 className="font-bold text-sm text-slate-700 dark:text-slate-300">No screen-time recorded today yet</h4>
                <p className="text-xs text-slate-400 mt-1 max-w-md mx-auto">
                  Usage data will automatically populate as you use your Android device with the Resilify AI Companion app running.
                </p>
              </div>
            ) : (
              <div className="space-y-4">
                {todayAppsList.map((app, idx) => {
                  const percent = app.limitMins ? Math.min(100, Math.round((app.durationMinutes / app.limitMins) * 100)) : 0;
                  return (
                    <div
                      key={app.packageName || idx}
                      className="p-4 rounded-xl border border-slate-100 bg-white/50 dark:border-slate-800 dark:bg-slate-900/50 hover:border-slate-200 transition"
                    >
                      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 mb-2">
                        <div className="flex items-center gap-3">
                          <div className="h-9 w-9 rounded-lg bg-indigo-50 dark:bg-indigo-950 flex items-center justify-center font-bold text-indigo-600 dark:text-indigo-400 text-sm">
                            {(app.appName || app.platform || 'A').charAt(0).toUpperCase()}
                          </div>
                          <div>
                            <div className="flex items-center gap-2">
                              <h4 className="font-bold text-sm text-slate-900 dark:text-white">{app.appName || app.platform || 'App'}</h4>
                              {app.status === 'exceeded' && (
                                <span className="inline-flex items-center gap-1 rounded-md bg-rose-100 px-2 py-0.5 text-xs font-semibold text-rose-800 dark:bg-rose-950 dark:text-rose-300">
                                  <AlertTriangle className="h-3 w-3" /> Limit Exceeded
                                </span>
                              )}
                              {app.status === 'warning' && (
                                <span className="inline-flex items-center gap-1 rounded-md bg-amber-100 px-2 py-0.5 text-xs font-semibold text-amber-800 dark:bg-amber-950 dark:text-amber-300">
                                  <AlertTriangle className="h-3 w-3" /> 80% Warning
                                </span>
                              )}
                              {app.status === 'ok' && app.limitMins && (
                                <span className="inline-flex items-center gap-1 rounded-md bg-emerald-100 px-2 py-0.5 text-xs font-semibold text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300">
                                  <Check className="h-3 w-3" /> Within Limit
                                </span>
                              )}
                            </div>
                            <p className="text-xs text-slate-400">{app.packageName}</p>
                          </div>
                        </div>

                        <div className="flex items-center gap-4">
                          <div className="text-right">
                            <span className="font-extrabold text-sm text-slate-900 dark:text-white">
                              {app.durationMinutes > 0
                                ? formatMins(app.durationMinutes)
                                : `${app.durationSeconds || app.usage_duration_seconds || 0}s`}
                            </span>
                            <span className="ml-1.5 text-[11px] font-semibold text-indigo-500">
                              ({app.daySharePct}% of today)
                            </span>
                            {app.limitMins ? (
                              <p className="text-xs text-slate-400">
                                limit: {formatMins(app.limitMins)} ({percent}%)
                              </p>
                            ) : (
                              <p className="text-xs text-slate-400">no limit set</p>
                            )}
                          </div>
                        </div>
                      </div>

                      {/* Progress Bar */}
                      {app.limitMins && (
                        <div className="w-full bg-slate-100 dark:bg-slate-800 h-2 rounded-full overflow-hidden mt-2">
                          <div
                            className={`h-full rounded-full transition-all duration-500 ${
                              app.status === 'exceeded'
                                ? 'bg-rose-500'
                                : app.status === 'warning'
                                ? 'bg-amber-500'
                                : 'bg-indigo-600'
                            }`}
                            style={{ width: `${percent}%` }}
                          />
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: MANAGE APP LIMITS */}
      {activeTab === 'limits' && (
        <div className="space-y-6">
          <div className="glass-card p-6">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
              <div>
                <h3 className="font-bold text-base text-slate-900 dark:text-white">
                  Per-App Daily Screen-Time Allowances
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Set daily maximum thresholds for apps. Your Android device will alert you when you hit 80% and 100% of the limit.
                </p>
              </div>
              <button
                onClick={() => setShowAddLimitModal(true)}
                className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-sm hover:bg-indigo-500 transition"
              >
                <PlusCircle className="h-4 w-4" />
                Add App Limit
              </button>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-50 dark:bg-slate-800/50 text-slate-400 uppercase font-semibold">
                  <tr>
                    <th className="p-3.5 rounded-l-xl">App Name</th>
                    <th className="p-3.5">Package Identifier</th>
                    <th className="p-3.5">Daily Allowance</th>
                    <th className="p-3.5">Status</th>
                    <th className="p-3.5 rounded-r-xl text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {appLimits.map((limit) => (
                    <tr key={limit.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/20">
                      <td className="p-3.5 font-bold text-slate-900 dark:text-white">
                        {limit.appName}
                      </td>
                      <td className="p-3.5 text-slate-400 font-mono text-[11px]">
                        {limit.packageName}
                      </td>
                      <td className="p-3.5">
                        {editingLimitId === limit.id ? (
                          <div className="flex items-center gap-2">
                            <input
                              type="number"
                              min="5"
                              max="720"
                              value={editMinutesValue}
                              onChange={(e) => setEditMinutesValue(e.target.value)}
                              className="w-20 rounded-lg border border-indigo-400 p-1 text-xs text-slate-900 dark:bg-slate-800 dark:text-white"
                            />
                            <span className="text-slate-400 text-xs">mins</span>
                            <button
                              onClick={() => handleSaveEditLimit(limit.id)}
                              className="p-1 rounded bg-emerald-500 text-white hover:bg-emerald-600"
                            >
                              <Check className="h-3.5 w-3.5" />
                            </button>
                            <button
                              onClick={() => setEditingLimitId(null)}
                              className="p-1 rounded bg-slate-300 text-slate-700 hover:bg-slate-400"
                            >
                              <X className="h-3.5 w-3.5" />
                            </button>
                          </div>
                        ) : (
                          <span className="font-semibold text-indigo-600 dark:text-indigo-400">
                            {formatMins(limit.dailyLimitMinutes)} ({limit.dailyLimitMinutes}m)
                          </span>
                        )}
                      </td>
                      <td className="p-3.5">
                        <button
                          onClick={() => handleToggleLimit(limit)}
                          className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                            limit.enabled
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400'
                          }`}
                        >
                          {limit.enabled ? 'Enabled' : 'Disabled'}
                        </button>
                      </td>
                      <td className="p-3.5 text-right space-x-2">
                        <button
                          onClick={() => {
                            setEditingLimitId(limit.id);
                            setEditMinutesValue(limit.dailyLimitMinutes);
                          }}
                          className="p-1.5 text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 transition"
                          title="Edit Limit"
                        >
                          <Edit2 className="h-4 w-4" />
                        </button>
                        <button
                          onClick={() => handleDeleteLimit(limit.id)}
                          className="p-1.5 text-slate-400 hover:text-rose-600 transition"
                          title="Remove Limit"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: USAGE HISTORY & ANALYTICS */}
      {activeTab === 'history' && (
        <div className="space-y-6">
          <div className="glass-card p-6">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
              <div>
                <h3 className="font-bold text-base text-slate-900 dark:text-white">
                  Screen-Time Analytics &amp; Trends
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Aggregated historical records over your selected timeframe.
                </p>
              </div>

              {/* Range Selector & Specific Date Picker */}
              <div className="flex flex-wrap items-center gap-2">
                <div className="flex rounded-xl bg-slate-100 p-1 dark:bg-slate-800 text-xs font-semibold">
                  {['today', 'yesterday', 'week', 'month'].map((r) => (
                    <button
                      key={r}
                      onClick={() => handleRangeChange(r)}
                      className={`rounded-lg px-3 py-1.5 capitalize transition ${
                        historyRange === r
                          ? 'bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-400'
                          : 'text-slate-500 hover:text-slate-700 dark:text-slate-400'
                      }`}
                    >
                      {r === 'week' ? 'Last 7 Days' : r === 'month' ? 'Last 30 Days' : r}
                    </button>
                  ))}
                </div>
                <input
                  type="date"
                  value={customHistoryDate}
                  onChange={(e) => handleCustomDateChange(e.target.value)}
                  className="rounded-xl border border-slate-200 bg-white px-2.5 py-1.5 text-xs text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
                  title="Inspect a specific historical date"
                />
              </div>
            </div>

            {/* Total Duration Banner */}
            <div className="mb-6 p-4 rounded-xl bg-indigo-50/60 dark:bg-indigo-950/30 border border-indigo-100 dark:border-indigo-900/30 flex items-center justify-between">
              <div>
                <p className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 uppercase tracking-wider">
                  Total Tracked ({historyRange === 'custom' && customHistoryDate ? customHistoryDate : historyRange})
                </p>
                <p className="text-2xl font-black text-slate-900 dark:text-white">
                  {formatMins(historyData.totalMinutes || 0)}
                </p>
              </div>
              <p className="text-xs text-slate-500">
                {historyData.appBreakdown?.length || 0} unique apps logged
              </p>
            </div>

            {/* App Breakdown Bar Chart */}
            {historyData.appBreakdown && historyData.appBreakdown.length > 0 ? (
              <div className="space-y-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">
                  Top Applications by Screen Time
                </h4>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={historyData.appBreakdown.slice(0, 7)}>
                      <XAxis dataKey="appName" stroke="#94a3b8" fontSize={11} tickLine={false} />
                      <YAxis
                        stroke="#94a3b8"
                        fontSize={11}
                        tickLine={false}
                        tickFormatter={(v) => `${Math.round(v / 60)}h`}
                      />
                      <Tooltip
                        formatter={(val) => [`${formatMins(val)} (${val} mins)`, 'Duration']}
                        contentStyle={{
                          backgroundColor: '#1e293b',
                          borderColor: '#334155',
                          borderRadius: '12px',
                          color: '#f8fafc',
                          fontSize: '12px'
                        }}
                      />
                      <Bar dataKey="durationMinutes" fill="#6366f1" radius={[6, 6, 0, 0]}>
                        {historyData.appBreakdown.map((_, i) => (
                          <Cell key={i} fill={COLORS[i % COLORS.length]} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            ) : (
              <p className="text-center text-xs text-slate-400 py-8">
                No historical usage entries found for this range.
              </p>
            )}
          </div>
        </div>
      )}

      {/* TAB 4: ALERT HISTORY */}
      {activeTab === 'alerts' && (
        <div className="space-y-6">
          <div className="glass-card p-6">
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
              <div>
                <h3 className="font-bold text-base text-slate-900 dark:text-white flex items-center gap-2">
                  <Bell className="h-4 w-4 text-rose-500" />
                  Screen-Time Limit Alert History
                </h3>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Native Android limit exceedance alerts triggered on your connected device(s).
                </p>
              </div>
              <button
                onClick={fetchAlertHistory}
                disabled={alertsLoading}
                className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 transition"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${alertsLoading ? 'animate-spin' : ''}`} />
                Refresh Alerts
              </button>
            </div>

            {alertsError && (
              <div className="mb-4 flex items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 dark:border-rose-900/40 dark:bg-rose-950/30 dark:text-rose-300">
                <div className="flex items-center gap-2">
                  <AlertTriangle className="h-4 w-4 shrink-0" />
                  <span>{alertsError}</span>
                </div>
                <button
                  onClick={fetchAlertHistory}
                  className="font-bold underline hover:no-underline"
                >
                  Retry
                </button>
              </div>
            )}

            {alertsLoading ? (
              <div className="py-12 text-center text-xs text-slate-400">
                <RefreshCw className="h-7 w-7 animate-spin mx-auto mb-2 text-indigo-500" />
                Loading alert history...
              </div>
            ) : alertHistory.length === 0 ? (
              <div className="py-12 text-center">
                <ShieldCheck className="h-10 w-10 text-emerald-400 mx-auto mb-3 opacity-80" />
                <h4 className="font-bold text-sm text-slate-700 dark:text-slate-300">
                  No daily limit alerts triggered
                </h4>
                <p className="text-xs text-slate-400 mt-1 max-w-md mx-auto">
                  When an app reaches or exceeds your configured daily limit on Android, a native notification will fire and log here automatically.
                </p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 dark:bg-slate-800/50 text-slate-400 uppercase font-semibold">
                    <tr>
                      <th className="p-3.5 rounded-l-xl">Application</th>
                      <th className="p-3.5">Configured Limit</th>
                      <th className="p-3.5">Actual Usage</th>
                      <th className="p-3.5">Date</th>
                      <th className="p-3.5">Alert Time</th>
                      <th className="p-3.5 rounded-r-xl text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {alertHistory.map((al) => {
                      const ts = al.alertTimestamp || al.createdAt;
                      const formattedTime = ts
                        ? new Date(ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                        : '—';
                      return (
                        <tr key={al.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/20">
                          <td className="p-3.5">
                            <div className="font-bold text-slate-900 dark:text-white">{al.appName}</div>
                            <div className="text-[11px] font-mono text-slate-400">{al.packageName}</div>
                          </td>
                          <td className="p-3.5 font-semibold text-slate-700 dark:text-slate-300">
                            {formatMins(al.dailyLimitMinutes)} ({al.dailyLimitMinutes}m)
                          </td>
                          <td className="p-3.5 font-bold text-rose-600 dark:text-rose-400">
                            {formatMins(al.durationMinutes)} ({al.durationMinutes}m)
                          </td>
                          <td className="p-3.5 text-slate-600 dark:text-slate-300">{al.date}</td>
                          <td className="p-3.5 text-slate-500">{formattedTime}</td>
                          <td className="p-3.5 text-right">
                            <span className={`inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${
                              al.alertType === 'warning_80'
                                ? 'bg-amber-100 text-amber-800 dark:bg-amber-950 dark:text-amber-300'
                                : 'bg-rose-100 text-rose-800 dark:bg-rose-950 dark:text-rose-300'
                            }`}>
                              <AlertTriangle className="h-3 w-3" />
                              {al.alertType === 'warning_80' ? '80% Warning' : 'Limit Exceeded'}
                            </span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 5: MANUAL VOLUNTARY LOG (Preserved Fallback) */}
      {activeTab === 'manual' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
          {/* Entry Form */}
          <div className="glass-card p-6 h-fit">
            <div className="flex items-center gap-2 mb-4 border-b border-slate-100 dark:border-slate-800 pb-3">
              <PlusCircle className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
              <h2 className="font-bold text-base text-slate-900 dark:text-white">Record Screen Time</h2>
            </div>

            <p className="text-xs text-slate-500 mb-4">
              Optional fallback if you are not using the Android Companion application.
            </p>

            <form onSubmit={handleManualSubmit} className="space-y-4 text-sm">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Date
                </label>
                <input
                  type="date"
                  required
                  value={manualForm.date}
                  onChange={(e) => setManualForm({ ...manualForm, date: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Platform / App Name
                </label>
                <select
                  value={manualForm.platform}
                  onChange={(e) => setManualForm({ ...manualForm, platform: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                >
                  {PLATFORMS.map((p) => (
                    <option key={p} value={p}>
                      {p}
                    </option>
                  ))}
                </select>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Duration (Mins)
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="1440"
                    required
                    value={manualForm.durationMinutes}
                    onChange={(e) => setManualForm({ ...manualForm, durationMinutes: e.target.value })}
                    className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                    Sessions / Opens
                  </label>
                  <input
                    type="number"
                    min="1"
                    max="100"
                    required
                    value={manualForm.sessions}
                    onChange={(e) => setManualForm({ ...manualForm, sessions: e.target.value })}
                    className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Purpose of Usage
                </label>
                <select
                  value={manualForm.purpose}
                  onChange={(e) => setManualForm({ ...manualForm, purpose: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                >
                  {PURPOSES.map((pur) => (
                    <option key={pur} value={pur}>
                      {pur}
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Reflective Notes (Optional)
                </label>
                <textarea
                  rows="2"
                  placeholder="e.g. Watched ML tutorials, scrolled feeds before sleep..."
                  value={manualForm.notes}
                  onChange={(e) => setManualForm({ ...manualForm, notes: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-xs text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200"
                />
              </div>

              <button
                type="submit"
                disabled={submittingManual}
                className="w-full rounded-xl bg-indigo-600 py-3 text-xs font-bold text-white shadow-md shadow-indigo-500/25 hover:bg-indigo-500 transition"
              >
                {submittingManual ? 'Saving Entry...' : 'Save Manual Record'}
              </button>
            </form>
          </div>

          {/* Past Logged Entries Table */}
          <div className="glass-card p-6 lg:col-span-2">
            <div className="flex items-center justify-between mb-4 border-b border-slate-100 dark:border-slate-800 pb-3">
              <div className="flex items-center gap-2">
                <Layers className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
                <h2 className="font-bold text-base text-slate-900 dark:text-white">Logged Usage History</h2>
              </div>
              <span className="text-xs text-slate-400 font-medium">{records.length} records</span>
            </div>

            {records.length === 0 ? (
              <div className="text-center py-12">
                <Clock className="h-10 w-10 text-slate-300 dark:text-slate-600 mx-auto mb-3" />
                <p className="text-xs text-slate-400">No screen-time entries logged yet.</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-50 dark:bg-slate-800/50 text-slate-400 uppercase font-semibold">
                    <tr>
                      <th className="p-3.5 rounded-l-xl">Date</th>
                      <th className="p-3.5">Platform</th>
                      <th className="p-3.5">Source</th>
                      <th className="p-3.5">Duration</th>
                      <th className="p-3.5">Sessions</th>
                      <th className="p-3.5 rounded-r-xl text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {records.map((r) => (
                      <tr key={r.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/20">
                        <td className="p-3.5 font-medium text-slate-900 dark:text-white">{r.date}</td>
                        <td className="p-3.5 font-bold text-indigo-600 dark:text-indigo-400">{r.platform}</td>
                        <td className="p-3.5">
                          <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[10px] font-semibold ${
                            r.source === 'android'
                              ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                              : 'bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                          }`}>
                            {r.source === 'android' ? 'Android Auto' : 'Manual'}
                          </span>
                        </td>
                        <td className="p-3.5 font-semibold text-slate-800 dark:text-slate-200">
                          {formatMins(r.durationMinutes)}
                        </td>
                        <td className="p-3.5 text-slate-500">{r.sessions} opens</td>
                        <td className="p-3.5 text-right">
                          <button
                            onClick={() => handleManualDelete(r.id)}
                            className="p-1 text-slate-400 hover:text-rose-600 transition"
                            title="Delete"
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Add New Limit Modal */}
      {showAddLimitModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
          <div className="glass-card max-w-md w-full p-6 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl rounded-2xl">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <h3 className="font-bold text-base text-slate-900 dark:text-white">Add New App Daily Limit</h3>
              <button
                onClick={() => setShowAddLimitModal(false)}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <form onSubmit={handleAddLimit} className="space-y-4 mt-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Application Name
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. TikTok, Discord, Netflix"
                  value={newLimitForm.appName}
                  onChange={(e) => setNewLimitForm({ ...newLimitForm, appName: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-800 dark:text-slate-200"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Package Name (Optional / Auto-generated)
                </label>
                <input
                  type="text"
                  placeholder="e.g. com.zhiliaoapp.musically"
                  value={newLimitForm.packageName}
                  onChange={(e) => setNewLimitForm({ ...newLimitForm, packageName: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-800 dark:text-slate-200"
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  Daily Limit (Minutes)
                </label>
                <input
                  type="number"
                  min="5"
                  max="1440"
                  required
                  value={newLimitForm.dailyLimitMinutes}
                  onChange={(e) => setNewLimitForm({ ...newLimitForm, dailyLimitMinutes: e.target.value })}
                  className="w-full rounded-xl border border-slate-200 bg-white p-2.5 text-slate-800 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-800 dark:text-slate-200"
                />
                <p className="mt-1 text-[11px] text-slate-400">
                  {formatMins(Number(newLimitForm.dailyLimitMinutes) || 0)} per day
                </p>
              </div>

              <div className="flex justify-end gap-3 pt-3">
                <button
                  type="button"
                  onClick={() => setShowAddLimitModal(false)}
                  className="rounded-xl border border-slate-200 px-4 py-2 text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:text-slate-300"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="rounded-xl bg-indigo-600 px-4 py-2 font-bold text-white hover:bg-indigo-500 shadow-md shadow-indigo-500/20"
                >
                  Save Limit
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* 1. Android Companion Pairing Modal */}
      {showPairingModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
          <div className="glass-card max-w-md w-full p-6 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl rounded-2xl animate-in fade-in zoom-in-95 duration-150">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-slate-800">
              <div className="flex items-center gap-2.5">
                <div className="p-2 rounded-xl bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-400">
                  <Smartphone className="h-5 w-5" />
                </div>
                <div>
                  <h3 className="font-bold text-base text-slate-900 dark:text-white">Pair Android Companion</h3>
                  <p className="text-[11px] text-slate-500">Quick passwordless mobile pairing</p>
                </div>
              </div>
              <button
                onClick={() => { setShowPairingModal(false); fetchAllData(); }}
                className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
              >
                <X className="h-5 w-5" />
              </button>
            </div>

            <div className="mt-5 space-y-5">
              {pairingLoading ? (
                <div className="flex flex-col items-center justify-center py-8">
                  <RefreshCw className="h-8 w-8 animate-spin text-indigo-600 mb-2" />
                  <p className="text-xs text-slate-500">Generating secure 6-digit pairing code...</p>
                </div>
              ) : (
                <>
                  <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-indigo-200 bg-indigo-50/50 p-6 dark:border-indigo-900/60 dark:bg-indigo-950/20">
                    <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                      Enter in RESILIFY Mobile
                    </p>
                    <div className="flex items-center gap-3">
                      <span className="font-mono text-3xl sm:text-4xl font-extrabold tracking-[0.25em] text-indigo-600 dark:text-indigo-400">
                        {pairingData?.pairingCode || '------'}
                      </span>
                      <button
                        onClick={handleCopyCode}
                        className="rounded-xl border border-indigo-200 bg-white p-2 text-indigo-600 shadow-sm hover:bg-indigo-50 dark:border-slate-700 dark:bg-slate-800 dark:text-indigo-400 transition"
                        title="Copy Code"
                      >
                        {copiedCode ? <Check className="h-4 w-4 text-emerald-500" /> : <Copy className="h-4 w-4" />}
                      </button>
                    </div>
                    <p className="mt-3 text-[11px] font-medium text-slate-500 dark:text-slate-400">
                      ⏱ Code expires in {pairingData?.expiresInMinutes || 10} minutes
                    </p>
                  </div>

                  <div className="space-y-2.5 rounded-xl bg-slate-50 p-3.5 text-xs text-slate-600 dark:bg-slate-800/50 dark:text-slate-300">
                    <p className="font-bold text-slate-800 dark:text-white flex items-center gap-1.5">
                      <Key className="h-3.5 w-3.5 text-indigo-500" />
                      Pairing Instructions:
                    </p>
                    <ol className="list-decimal list-inside space-y-1 text-[11px] text-slate-500 dark:text-slate-400">
                      <li>Open the <span className="font-semibold text-slate-700 dark:text-slate-200">RESILIFY Mobile</span> app on your Android device.</li>
                      <li>On the login screen, tap <span className="font-semibold text-slate-700 dark:text-slate-200">"Pair with Web Dashboard"</span>.</li>
                      <li>Enter this 6-digit code to pair instantly without entering your password.</li>
                      <li>Grant <span className="font-semibold text-slate-700 dark:text-slate-200">Usage Access</span> in Android settings when prompted.</li>
                    </ol>
                  </div>
                </>
              )}

              <div className="flex justify-between items-center pt-2">
                <button
                  type="button"
                  onClick={handleOpenPairingModal}
                  disabled={pairingLoading}
                  className="text-xs font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
                >
                  Generate New Code
                </button>
                <button
                  type="button"
                  onClick={() => { setShowPairingModal(false); fetchAllData(); }}
                  className="rounded-xl bg-slate-900 px-4 py-2 text-xs font-bold text-white hover:bg-slate-800 dark:bg-white dark:text-slate-900 transition"
                >
                  Done
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* 2. Disconnect Device Confirmation Modal */}
      {showDisconnectModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
          <div className="glass-card max-w-sm w-full p-6 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl rounded-2xl">
            <div className="flex items-center gap-3 text-rose-600 dark:text-rose-400 mb-3">
              <Unlink className="h-6 w-6" />
              <h3 className="font-bold text-base text-slate-900 dark:text-white">Disconnect Android Companion?</h3>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Unlinking your device will suspend automatic 15-minute background screen-time synchronization. You can re-pair or log in again at any time.
            </p>
            <div className="flex justify-end gap-2.5 mt-5">
              <button
                type="button"
                onClick={() => setShowDisconnectModal(false)}
                className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:text-slate-300"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={actionLoading}
                onClick={handleDisconnectDevice}
                className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-bold text-white hover:bg-rose-500 shadow-sm"
              >
                {actionLoading ? 'Disconnecting...' : 'Yes, Disconnect'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 3. Privacy Delete Mobile Data Confirmation Modal */}
      {showDeleteDataModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/60 backdrop-blur-sm p-4">
          <div className="glass-card max-w-md w-full p-6 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 shadow-2xl rounded-2xl">
            <div className="flex items-center gap-3 text-amber-600 dark:text-amber-400 mb-3">
              <Lock className="h-6 w-6" />
              <h3 className="font-bold text-base text-slate-900 dark:text-white">Delete All Mobile Tracking Data</h3>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
              This will permanently delete all foreground application screen-time records synchronized from your Android device to protect your digital privacy.
            </p>
            <div className="mt-3 rounded-xl bg-amber-50 p-3 text-[11px] text-amber-800 dark:bg-amber-950/40 dark:text-amber-300">
              <strong>Notice:</strong> Your voluntary manual records, cyberbullying detection checks, and profile settings will NOT be deleted.
            </div>
            <div className="flex justify-end gap-2.5 mt-5">
              <button
                type="button"
                onClick={() => setShowDeleteDataModal(false)}
                className="rounded-xl border border-slate-200 px-3.5 py-2 text-xs text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:text-slate-300"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={actionLoading}
                onClick={handleDeleteMobileData}
                className="rounded-xl bg-rose-600 px-4 py-2 text-xs font-bold text-white hover:bg-rose-500 shadow-sm"
              >
                {actionLoading ? 'Purging...' : 'Permanently Delete Mobile Records'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default UsageTrackerPage;

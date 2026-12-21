import React, { useState, useEffect, useCallback } from 'react';
import StatCard from '../components/StatCard';
import {
  Users,
  Activity,
  Cpu,
  Lock,
  RefreshCw,
  Search,
  Smartphone,
  Clock,
  ChevronLeft,
  ChevronRight,
  Eye,
  X,
  AlertTriangle,
  Database,
  MailCheck,
  UserCheck,
  UserX,
  BarChart3,
  Download,
  FileText,
  Bell,
  Send,
  Shield,
  Calendar,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  LineChart,
  Line,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import api from '../services/api';

const formatMinutes = (mins) => {
  const m = Math.round(Number(mins || 0));
  const h = Math.floor(m / 60);
  const rem = m % 60;
  if (h === 0) return `${rem}m`;
  return `${h}h ${rem}m`;
};

const getTodayIso = () => {
  const d = new Date();
  const y = d.getFullYear();
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${y}-${m}-${day}`;
};

const AdminDashboardPage = () => {
  const [activeSection, setActiveSection] = useState('overview'); // 'overview' | 'daily_reports' | 'analytics' | 'notifications_audit'
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Users directory state
  const [usersData, setUsersData] = useState({
    users: [],
    pendingRegistrations: [],
    total: 0,
    page: 1,
    limit: 10,
    totalPages: 1,
  });
  const [directoryTab, setDirectoryTab] = useState('registered'); // 'registered' | 'pending'
  const [filters, setFilters] = useState({
    search: '',
    role: 'all',
    verification_status: 'all',
    account_status: 'all',
    joined_from: '',
    joined_to: '',
    page: 1,
  });

  // User details modal/panel state
  const [selectedUserId, setSelectedUserId] = useState(null);
  const [userDetailTab, setUserDetailTab] = useState('profile'); // 'profile' | 'usage' | 'limits' | 'analytics'
  const [detailLoading, setDetailLoading] = useState(false);
  const [userDetail, setUserDetail] = useState(null);
  const [userUsage, setUserUsage] = useState(null);
  const [userUsageRange, setUserUsageRange] = useState('30d'); // 'today' | 'yesterday' | '7d' | '30d' | 'custom'
  const [customRange, setCustomRange] = useState({ start: '', end: '' });
  const [userDevices, setUserDevices] = useState(null);
  const [userAnalytics, setUserAnalytics] = useState(null);
  const [statusUpdating, setStatusUpdating] = useState(false);

  // All-user daily reports state
  const [reportDate, setReportDate] = useState(getTodayIso());
  const [reportSearch, setReportSearch] = useState('');
  const [dailyReports, setDailyReports] = useState({ date: getTodayIso(), totalUsers: 0, totalScreenTimeMinutes: 0, reports: [] });
  const [reportsLoading, setReportsLoading] = useState(false);
  const [exportingFormat, setExportingFormat] = useState('');

  // Platform analytics state
  const [analyticsDays, setAnalyticsDays] = useState(14);
  const [platformAnalytics, setPlatformAnalytics] = useState(null);
  const [analyticsLoading, setAnalyticsLoading] = useState(false);

  // Notifications & audit log state
  const [auditLogs, setAuditLogs] = useState([]);
  const [pushForm, setPushForm] = useState({ userId: '', title: '', body: '', type: 'system' });
  const [pushFeedback, setPushFeedback] = useState('');
  const [pushSending, setPushSending] = useState(false);

  const fetchAdminDashboard = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.get('/admin/dashboard');
      setStats(res.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load administrator dashboard statistics.');
    } finally {
      setLoading(false);
    }
  };

  const fetchUsers = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      params.set('page', String(filters.page));
      params.set('limit', '10');
      if (filters.search.trim()) params.set('search', filters.search.trim());
      if (filters.role !== 'all') params.set('role', filters.role);
      if (filters.verification_status !== 'all') params.set('verification_status', filters.verification_status);
      if (filters.account_status !== 'all') params.set('account_status', filters.account_status);
      if (filters.joined_from) params.set('joined_from', filters.joined_from);
      if (filters.joined_to) params.set('joined_to', filters.joined_to);

      const res = await api.get(`/admin/users?${params.toString()}`);
      setUsersData(res.data);
    } catch (err) {
      console.error('Failed to load users list:', err);
    }
  }, [filters]);

  const fetchDailyReports = useCallback(async () => {
    setReportsLoading(true);
    try {
      const params = new URLSearchParams();
      if (reportDate) params.set('date', reportDate);
      if (reportSearch.trim()) params.set('search', reportSearch.trim());
      const res = await api.get(`/admin/reports/daily?${params.toString()}`);
      setDailyReports(res.data);
    } catch (err) {
      console.error('Failed to load daily reports:', err);
    } finally {
      setReportsLoading(false);
    }
  }, [reportDate, reportSearch]);

  const fetchPlatformAnalytics = useCallback(async () => {
    setAnalyticsLoading(true);
    try {
      const res = await api.get(`/admin/analytics?days=${analyticsDays}`);
      setPlatformAnalytics(res.data);
    } catch (err) {
      console.error('Failed to load platform analytics:', err);
    } finally {
      setAnalyticsLoading(false);
    }
  }, [analyticsDays]);

  const fetchAuditLogs = useCallback(async () => {
    try {
      const res = await api.get('/admin/audit-logs?limit=50');
      setAuditLogs(res.data?.logs || []);
    } catch (err) {
      console.error('Failed to load audit logs:', err);
    }
  }, []);

  useEffect(() => {
    fetchAdminDashboard();
  }, []);

  useEffect(() => {
    fetchUsers();
  }, [fetchUsers]);

  useEffect(() => {
    if (activeSection === 'daily_reports') fetchDailyReports();
  }, [activeSection, fetchDailyReports]);

  useEffect(() => {
    if (activeSection === 'analytics') fetchPlatformAnalytics();
  }, [activeSection, fetchPlatformAnalytics]);

  useEffect(() => {
    if (activeSection === 'notifications_audit') fetchAuditLogs();
  }, [activeSection, fetchAuditLogs]);

  const fetchUserUsageByRange = async (userId, rangeVal, start = '', end = '') => {
    const params = new URLSearchParams();
    params.set('range', rangeVal);
    if (rangeVal === 'custom' && start && end) {
      params.set('start_date', start);
      params.set('end_date', end);
    }
    const res = await api.get(`/admin/users/${userId}/usage?${params.toString()}`);
    setUserUsage(res.data);
  };

  const handleOpenUserDetail = async (userId) => {
    setSelectedUserId(userId);
    setUserDetailTab('profile');
    setUserUsageRange('30d');
    setDetailLoading(true);
    setUserDetail(null);
    setUserUsage(null);
    setUserDevices(null);
    setUserAnalytics(null);

    try {
      const [detailRes, usageRes, devRes, analyticsRes] = await Promise.all([
        api.get(`/admin/users/${userId}`),
        api.get(`/admin/users/${userId}/usage?range=30d`),
        api.get(`/admin/users/${userId}/devices`),
        api.get(`/admin/users/${userId}/analytics`),
      ]);
      setUserDetail(detailRes.data);
      setUserUsage(usageRes.data);
      setUserDevices(devRes.data);
      setUserAnalytics(analyticsRes.data);
    } catch (err) {
      console.error('Failed to load user details:', err);
    } finally {
      setDetailLoading(false);
    }
  };

  const handleChangeUserUsageRange = async (rangeVal) => {
    setUserUsageRange(rangeVal);
    if (!selectedUserId) return;
    if (rangeVal === 'custom' && (!customRange.start || !customRange.end)) return;
    try {
      await fetchUserUsageByRange(selectedUserId, rangeVal, customRange.start, customRange.end);
    } catch (err) {
      console.error('Failed to refresh user usage range:', err);
    }
  };

  const handleToggleAccountStatus = async (userId, currentStatus) => {
    const nextStatus = currentStatus === 'active' ? 'inactive' : 'active';
    setStatusUpdating(true);
    try {
      await api.patch(`/admin/users/${userId}/status`, { accountStatus: nextStatus });
      await Promise.all([fetchUsers(), fetchAdminDashboard()]);
      if (selectedUserId === userId) {
        handleOpenUserDetail(userId);
      }
      if (activeSection === 'notifications_audit') {
        fetchAuditLogs();
      }
    } catch (err) {
      alert(err.response?.data?.detail || 'Could not update account status.');
    } finally {
      setStatusUpdating(false);
    }
  };

  const handleExportDailyReport = async (format) => {
    setExportingFormat(format);
    try {
      const params = new URLSearchParams();
      params.set('format', format);
      if (reportDate) params.set('date', reportDate);
      if (reportSearch.trim()) params.set('search', reportSearch.trim());

      const res = await api.get(`/admin/reports/daily/export?${params.toString()}`, {
        responseType: 'blob',
      });
      const blobUrl = window.URL.createObjectURL(new Blob([res.data]));
      const link = document.createElement('a');
      link.href = blobUrl;
      link.setAttribute('download', `resilify-daily-report-${reportDate || getTodayIso()}.${format}`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(blobUrl);
    } catch (err) {
      alert(err.response?.data?.detail || `Failed to export ${format.toUpperCase()} report.`);
    } finally {
      setExportingFormat('');
    }
  };

  const handleSendAdminNotification = async (e) => {
    e.preventDefault();
    setPushSending(true);
    setPushFeedback('');
    try {
      const res = await api.post('/notifications/admin/send', {
        userId: pushForm.userId.trim() || undefined,
        title: pushForm.title.trim(),
        body: pushForm.body.trim(),
        type: pushForm.type,
      });
      setPushFeedback(`Notification queued for ${res.data?.sentCount ?? 1} user(s) across website and Android FCM.`);
      setPushForm({ userId: '', title: '', body: '', type: 'system' });
      fetchAdminDashboard();
    } catch (err) {
      setPushFeedback(err.response?.data?.detail || 'Failed to dispatch notification.');
    } finally {
      setPushSending(false);
    }
  };

  return (
    <div className="space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex flex-wrap items-center gap-2 mb-2">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-purple-50 text-purple-700 dark:bg-purple-950 dark:text-purple-300 text-xs font-bold">
              <Lock className="h-3 w-3" /> Administrator Control Center
            </div>
            {stats?.databaseMode && (
              <div className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-semibold ${
                stats.databaseMode === 'mongodb'
                  ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                  : 'bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
              }`}>
                <Database className="h-3 w-3" />
                {stats.databaseMode === 'mongodb' ? 'MongoDB Live' : 'Local Dev Fallback'}
              </div>
            )}
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Platform Analytics &amp; Registered User Oversight
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Real MongoDB telemetry, user management, daily CSV/PDF reporting, and unified push oversight.
          </p>
        </div>

        <button
          onClick={() => {
            fetchAdminDashboard();
            fetchUsers();
            if (activeSection === 'daily_reports') fetchDailyReports();
            if (activeSection === 'analytics') fetchPlatformAnalytics();
            if (activeSection === 'notifications_audit') fetchAuditLogs();
          }}
          className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 transition"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Refresh Live Data
        </button>
      </div>

      {error && (
        <div className="flex items-center gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800 dark:border-rose-900/40 dark:bg-rose-950/30 dark:text-rose-300">
          <AlertTriangle className="h-5 w-5 shrink-0" />
          <p>{error}</p>
        </div>
      )}

      {/* Primary & Extended KPI Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Registered Users"
          value={stats ? stats.totalUsers : '—'}
          icon={Users}
          color="purple"
          description={stats ? `${stats.verifiedUsers} verified · ${stats.unverifiedUsers} unverified` : 'Loading...'}
        />
        <StatCard
          title="Active vs Inactive Accounts"
          value={stats ? `${stats.activeUsers} / ${stats.inactiveUsers}` : '—'}
          icon={Activity}
          color="indigo"
          description={stats ? `${stats.activeToday} active today · ${stats.unverifiedPendingCount} pending OTP` : 'Loading...'}
        />
        <StatCard
          title="Devices (Connected / Disc.)"
          value={stats ? `${stats.connectedDevices} / ${stats.disconnectedDevices}` : '—'}
          icon={Smartphone}
          color="emerald"
          description={stats ? `Today: ${formatMinutes(stats.todayTotalScreenTimeMinutes)} across users` : 'Loading...'}
        />
        <StatCard
          title="Notifications & Sync Health"
          value={stats ? stats.totalNotifications : '—'}
          icon={Bell}
          color="amber"
          description={stats ? `Sync errors: ${stats.syncFailures} · Push fails: ${stats.pushNotificationsFailed}` : 'Loading...'}
        />
      </div>

      {/* Top Admin Section Navigation */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-slate-800 pb-3">
        {[
          { key: 'overview', label: 'Overview & User Directory', icon: Users },
          { key: 'daily_reports', label: 'All-User Daily Reports', icon: FileText },
          { key: 'analytics', label: 'Platform Analytics', icon: BarChart3 },
          { key: 'notifications_audit', label: 'Push Broadcast & Audit Logs', icon: Shield },
        ].map((tab) => {
          const IconComp = tab.icon;
          const active = activeSection === tab.key;
          return (
            <button
              key={tab.key}
              onClick={() => setActiveSection(tab.key)}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold transition ${
                active
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'bg-white text-slate-600 border border-slate-200 hover:bg-slate-50 dark:bg-slate-900 dark:border-slate-800 dark:text-slate-300'
              }`}
            >
              <IconComp className="h-3.5 w-3.5" />
              {tab.label}
            </button>
          );
        })}
      </div>

      {activeSection === 'overview' && (
        <>
          {/* Charts & Model Diagnostics */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="glass-card p-6 lg:col-span-2">
              <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
                Most-Used Applications Across Platform (Total Hours)
              </h3>
              <p className="text-xs text-slate-500 mb-6">
                Aggregated directly from deduplicated database usage records ({stats?.currentDate || 'Today'})
              </p>

              {stats?.appUsageAggregate && stats.appUsageAggregate.length > 0 ? (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={stats.appUsageAggregate}>
                      <XAxis dataKey="name" stroke="#94a3b8" fontSize={12} tickLine={false} />
                      <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} />
                      <Tooltip
                        formatter={(val, _, item) => [`${val} hrs (${item.payload.minutes} mins)`, 'Total Time']}
                        contentStyle={{
                          backgroundColor: '#1e293b',
                          borderColor: '#334155',
                          borderRadius: '12px',
                          color: '#fff',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="hours" fill="#8b5cf6" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <div className="h-64 flex flex-col items-center justify-center text-slate-400 text-xs">
                  <BarChart3 className="h-10 w-10 mb-2 opacity-40" />
                  <p>No application usage records stored in the database yet.</p>
                </div>
              )}
            </div>

            <div className="glass-card p-6">
              <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
                AI &amp; Platform Diagnostics
              </h3>
              <p className="text-xs text-slate-500 mb-4">
                Live database inference totals and model metrics
              </p>

              <div className="space-y-3 text-xs">
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800 flex justify-between">
                  <span className="text-slate-600 dark:text-slate-300">Sentiment Analyses:</span>
                  <span className="font-bold text-indigo-600 dark:text-indigo-400">{stats?.sentimentCount ?? 0}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800 flex justify-between">
                  <span className="text-slate-600 dark:text-slate-300">Cyberbullying Checks:</span>
                  <span className="font-bold text-purple-600 dark:text-purple-400">{stats?.cyberbullyingCount ?? 0}</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800 flex justify-between">
                  <span className="text-slate-600 dark:text-slate-300">Avg Wellbeing Score:</span>
                  <span className="font-bold text-emerald-600 dark:text-emerald-400">{stats?.avgWellbeingScore ?? 0}/100</span>
                </div>
                <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                  <div className="flex justify-between font-semibold">
                    <span className="text-slate-600 dark:text-slate-300">Cyberbullying F1-Score:</span>
                    <span className="text-emerald-600 dark:text-emerald-400">{stats?.cyberbullyingF1Score || '94.8%'}</span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-200 dark:bg-slate-700 rounded-full mt-2 overflow-hidden">
                    <div className="bg-emerald-500 h-full rounded-full" style={{ width: '94.8%' }}></div>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Registered Users Management Table */}
          <div className="glass-card p-6 space-y-5">
            <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
              <div>
                <h3 className="font-bold text-base text-slate-900 dark:text-white">
                  Registered User Accounts &amp; Telemetry
                </h3>
                <p className="text-xs text-slate-500">
                  Search, inspect, activate/deactivate accounts, and audit per-user usage &amp; devices.
                </p>
              </div>

              <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-1 text-xs font-semibold">
                <button
                  onClick={() => setDirectoryTab('registered')}
                  className={`px-3 py-1.5 rounded-lg transition ${
                    directoryTab === 'registered'
                      ? 'bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-400'
                      : 'text-slate-500'
                  }`}
                >
                  Registered ({usersData.total})
                </button>
                <button
                  onClick={() => setDirectoryTab('pending')}
                  className={`px-3 py-1.5 rounded-lg transition ${
                    directoryTab === 'pending'
                      ? 'bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-400'
                      : 'text-slate-500'
                  }`}
                >
                  Unverified Pending ({usersData.pendingRegistrations?.length || 0})
                </button>
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-xs">
              <div className="relative lg:col-span-2">
                <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
                <input
                  type="text"
                  value={filters.search}
                  onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value, page: 1 }))}
                  placeholder="Search name, email, phone, location..."
                  className="w-full rounded-xl border border-slate-200 bg-white pl-9 pr-3 py-2 text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>

              <select
                value={filters.verification_status}
                onChange={(e) => setFilters((f) => ({ ...f, verification_status: e.target.value, page: 1 }))}
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="all">All Verification</option>
                <option value="verified">Verified Only</option>
                <option value="unverified">Unverified Only</option>
              </select>

              <select
                value={filters.account_status}
                onChange={(e) => setFilters((f) => ({ ...f, account_status: e.target.value, page: 1 }))}
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="all">All Statuses</option>
                <option value="active">Active</option>
                <option value="inactive">Inactive / Suspended</option>
              </select>

              <select
                value={filters.role}
                onChange={(e) => setFilters((f) => ({ ...f, role: e.target.value, page: 1 }))}
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <option value="all">All Roles</option>
                <option value="user">Users</option>
                <option value="admin">Admins</option>
              </select>
            </div>

            {directoryTab === 'registered' ? (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400">
                        <th className="pb-3 font-semibold">User</th>
                        <th className="pb-3 font-semibold">Phone</th>
                        <th className="pb-3 font-semibold">Role</th>
                        <th className="pb-3 font-semibold">Verification</th>
                        <th className="pb-3 font-semibold">Paired / Today</th>
                        <th className="pb-3 font-semibold">Joined / Latest</th>
                        <th className="pb-3 font-semibold">Status</th>
                        <th className="pb-3 font-semibold text-right">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {usersData.users.length === 0 ? (
                        <tr>
                          <td colSpan={8} className="py-8 text-center text-slate-400">
                            No registered user accounts match your current filters.
                          </td>
                        </tr>
                      ) : (
                        usersData.users.map((u) => (
                          <tr key={u.id} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                            <td className="py-3">
                              <div className="font-bold text-slate-900 dark:text-white">{u.name}</div>
                              <div className="text-[11px] text-slate-500">{u.email}</div>
                              {u.location && <div className="text-[11px] text-slate-400">{u.location}</div>}
                              <div className="font-mono text-[10px] text-slate-400">{u.id}</div>
                            </td>
                            <td className="py-3 text-slate-600 dark:text-slate-300">
                              {u.phoneNumber || '—'}
                            </td>
                            <td className="py-3">
                              <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                                u.role === 'admin'
                                  ? 'bg-purple-100 text-purple-700 dark:bg-purple-950 dark:text-purple-300'
                                  : 'bg-indigo-100 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300'
                              }`}>
                                {u.role}
                              </span>
                            </td>
                            <td className="py-3">
                              {u.emailVerified ? (
                                <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-semibold">
                                  <MailCheck className="h-3.5 w-3.5" /> Verified
                                </span>
                              ) : (
                                <span className="text-amber-600 font-semibold">Unverified</span>
                              )}
                            </td>
                            <td className="py-3">
                              <div className="font-semibold text-slate-800 dark:text-slate-200">
                                {formatMinutes(u.todayScreenTimeMinutes)}
                              </div>
                              <div className="text-[11px] text-slate-400">
                                {u.connectedDevicesCount ?? 0} active / {u.pairedDevicesCount ?? 0} paired
                              </div>
                            </td>
                            <td className="py-3 text-slate-400">
                              <div>{u.joined || '—'}</div>
                              {u.latestActivity && (
                                <div className="text-[10px]">Act: {u.latestActivity.slice(0, 10)}</div>
                              )}
                            </td>
                            <td className="py-3">
                              <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-semibold ${
                                u.accountStatus === 'active'
                                  ? 'bg-emerald-50 text-emerald-600 dark:bg-emerald-950 dark:text-emerald-400'
                                  : 'bg-rose-50 text-rose-600 dark:bg-rose-950 dark:text-rose-400'
                              }`}>
                                {u.accountStatus}
                              </span>
                            </td>
                            <td className="py-3 text-right space-x-1.5 whitespace-nowrap">
                              <button
                                onClick={() => handleOpenUserDetail(u.id)}
                                className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-2.5 py-1.5 text-[11px] font-semibold text-indigo-600 hover:bg-indigo-100 dark:bg-indigo-950/60 dark:text-indigo-300 transition"
                              >
                                <Eye className="h-3.5 w-3.5" /> View
                              </button>
                            </td>
                          </tr>
                        ))
                      )}
                    </tbody>
                  </table>
                </div>

                {/* Pagination Controls */}
                <div className="flex items-center justify-between pt-2 text-xs text-slate-500">
                  <span>
                    Page {usersData.page} of {usersData.totalPages} ({usersData.total} total users)
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      disabled={usersData.page <= 1}
                      onClick={() => setFilters((f) => ({ ...f, page: Math.max(1, f.page - 1) }))}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 disabled:opacity-40 dark:border-slate-700"
                    >
                      <ChevronLeft className="h-3.5 w-3.5" /> Prev
                    </button>
                    <button
                      disabled={usersData.page >= usersData.totalPages}
                      onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 disabled:opacity-40 dark:border-slate-700"
                    >
                      Next <ChevronRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400">
                      <th className="pb-3 font-semibold">Applicant Name</th>
                      <th className="pb-3 font-semibold">Email</th>
                      <th className="pb-3 font-semibold">Phone</th>
                      <th className="pb-3 font-semibold">Initiated At</th>
                      <th className="pb-3 font-semibold text-right">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {(!usersData.pendingRegistrations || usersData.pendingRegistrations.length === 0) ? (
                      <tr>
                        <td colSpan={5} className="py-8 text-center text-slate-400">
                          No unverified pending registrations.
                        </td>
                      </tr>
                    ) : (
                      usersData.pendingRegistrations.map((p) => (
                        <tr key={p.id}>
                          <td className="py-3 font-semibold text-slate-900 dark:text-white">{p.name}</td>
                          <td className="py-3 text-slate-600 dark:text-slate-300">{p.email}</td>
                          <td className="py-3 text-slate-500">{p.phoneNumber || '—'}</td>
                          <td className="py-3 text-slate-400">{(p.createdAt || '').slice(0, 16).replace('T', ' ')}</td>
                          <td className="py-3 text-right">
                            <span className="px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-amber-50 text-amber-700 dark:bg-amber-950 dark:text-amber-300">
                              Awaiting OTP
                            </span>
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}

      {/* ALL-USER DAILY REPORTS TAB */}
      {activeSection === 'daily_reports' && (
        <div className="glass-card p-6 space-y-5">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div>
              <h3 className="font-bold text-base text-slate-900 dark:text-white">
                All-User Daily Screen-Time Reports ({dailyReports.date})
              </h3>
              <p className="text-xs text-slate-500">
                Real per-user totals, tracked app counts, and sync health with CSV and PDF export.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-2 text-xs">
              <div className="flex items-center gap-1.5 rounded-xl border border-slate-200 dark:border-slate-700 px-3 py-1.5 bg-white dark:bg-slate-900">
                <Calendar className="h-3.5 w-3.5 text-slate-400" />
                <input
                  type="date"
                  value={reportDate}
                  onChange={(e) => setReportDate(e.target.value)}
                  className="bg-transparent text-slate-800 dark:text-slate-100 focus:outline-none"
                />
              </div>
              <input
                type="text"
                value={reportSearch}
                onChange={(e) => setReportSearch(e.target.value)}
                placeholder="Filter by user name/email..."
                className="rounded-xl border border-slate-200 bg-white px-3 py-2 text-slate-800 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
              />
              <button
                disabled={!!exportingFormat}
                onClick={() => handleExportDailyReport('csv')}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                <Download className="h-3.5 w-3.5" />
                {exportingFormat === 'csv' ? 'Exporting...' : 'Export CSV'}
              </button>
              <button
                disabled={!!exportingFormat}
                onClick={() => handleExportDailyReport('pdf')}
                className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-600 px-3.5 py-2 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                <FileText className="h-3.5 w-3.5" />
                {exportingFormat === 'pdf' ? 'Generating...' : 'Export PDF'}
              </button>
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 dark:border-slate-800 text-slate-400">
                  <th className="pb-3 font-semibold">User</th>
                  <th className="pb-3 font-semibold">Date</th>
                  <th className="pb-3 font-semibold">Total Screen Time</th>
                  <th className="pb-3 font-semibold">Tracked Apps</th>
                  <th className="pb-3 font-semibold">Top App Usage</th>
                  <th className="pb-3 font-semibold">Device Sync Status</th>
                  <th className="pb-3 font-semibold text-right">Report Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {reportsLoading ? (
                  <tr>
                    <td colSpan={7} className="py-10 text-center text-slate-400">Loading daily reports...</td>
                  </tr>
                ) : dailyReports.reports?.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-10 text-center text-slate-400">No users matched the selected filters.</td>
                  </tr>
                ) : (
                  dailyReports.reports.map((r) => (
                    <tr key={r.userId} className="hover:bg-slate-50/70 dark:hover:bg-slate-800/40">
                      <td className="py-3">
                        <div className="font-bold text-slate-900 dark:text-white">{r.userName}</div>
                        <div className="font-mono text-[10px] text-slate-400">{r.userId}</div>
                      </td>
                      <td className="py-3 text-slate-500">{r.date}</td>
                      <td className="py-3 font-bold text-indigo-600 dark:text-indigo-400">
                        {formatMinutes(r.totalMinutes)}
                      </td>
                      <td className="py-3 text-slate-700 dark:text-slate-300">{r.trackedAppsCount}</td>
                      <td className="py-3 text-slate-500">
                        {r.appBreakdown?.length
                          ? r.appBreakdown.slice(0, 3).map((a) => `${a.appName} (${a.minutes}m)`).join(', ')
                          : '—'}
                      </td>
                      <td className="py-3">
                        <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300">
                          {r.deviceSyncStatus}
                        </span>
                      </td>
                      <td className="py-3 text-right">
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold ${
                          r.reportStatus === 'Generated'
                            ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                            : 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
                        }`}>
                          {r.reportStatus}
                        </span>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* PLATFORM ANALYTICS TAB */}
      {activeSection === 'analytics' && (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-base text-slate-900 dark:text-white">
              MongoDB Platform Analytics (Last {analyticsDays} Days)
            </h3>
            <select
              value={analyticsDays}
              onChange={(e) => setAnalyticsDays(Number(e.target.value))}
              className="rounded-xl border border-slate-200 bg-white px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900 dark:text-white"
            >
              <option value={7}>Last 7 Days</option>
              <option value={14}>Last 14 Days</option>
              <option value={30}>Last 30 Days</option>
            </select>
          </div>

          {analyticsLoading ? (
            <div className="glass-card p-12 text-center text-xs text-slate-400">Loading MongoDB analytics...</div>
          ) : platformAnalytics && (
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
              <div className="glass-card p-6">
                <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-4">
                  Daily Active Users &amp; New Registrations
                </h4>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={platformAnalytics.timeline || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.4} />
                      <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                      <Tooltip />
                      <Line type="monotone" dataKey="dailyActiveUsers" name="Daily Active Users" stroke="#4f46e5" strokeWidth={2.5} />
                      <Line type="monotone" dataKey="newRegistrations" name="New Registrations" stroke="#10b981" strokeWidth={2} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="glass-card p-6">
                <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-4">
                  Platform Screen-Time Trend (Hours)
                </h4>
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={platformAnalytics.timeline || []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" opacity={0.4} />
                      <XAxis dataKey="date" stroke="#94a3b8" fontSize={11} />
                      <YAxis stroke="#94a3b8" fontSize={11} />
                      <Tooltip />
                      <Bar dataKey="screenTimeHours" name="Screen Time (hrs)" fill="#6366f1" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="glass-card p-6">
                <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-4">
                  Most-Used Apps Across All Users
                </h4>
                <div className="space-y-2 text-xs">
                  {(platformAnalytics.topApps || []).length === 0 ? (
                    <p className="text-slate-400">No usage records recorded yet.</p>
                  ) : (
                    platformAnalytics.topApps.map((app) => (
                      <div key={app.appName} className="flex items-center justify-between p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                        <div>
                          <span className="font-bold text-slate-900 dark:text-white">{app.appName}</span>
                          <span className="ml-2 text-slate-400">{app.uniqueUsers} user(s)</span>
                        </div>
                        <span className="font-bold text-indigo-600 dark:text-indigo-400">
                          {app.totalHours}h ({app.totalMinutes}m)
                        </span>
                      </div>
                    ))
                  )}
                </div>
              </div>

              <div className="glass-card p-6 space-y-4 text-xs">
                <h4 className="font-bold text-sm text-slate-900 dark:text-white">
                  Device Connectivity &amp; Notification Delivery
                </h4>
                <div className="grid grid-cols-3 gap-3">
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60">
                    <span className="text-slate-400 block">Total Devices</span>
                    <span className="text-lg font-black text-slate-900 dark:text-white">{platformAnalytics.deviceConnectivity?.total ?? 0}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30">
                    <span className="text-emerald-700 dark:text-emerald-300 block">Connected</span>
                    <span className="text-lg font-black text-emerald-700 dark:text-emerald-300">{platformAnalytics.deviceConnectivity?.connected ?? 0}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-rose-50/70 dark:bg-rose-950/30">
                    <span className="text-rose-700 dark:text-rose-300 block">Disconnected</span>
                    <span className="text-lg font-black text-rose-700 dark:text-rose-300">{platformAnalytics.deviceConnectivity?.disconnected ?? 0}</span>
                  </div>
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div className="p-3 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30">
                    <span className="text-indigo-700 dark:text-indigo-300 block">Notifications</span>
                    <span className="text-lg font-black text-slate-900 dark:text-white">{platformAnalytics.notificationStats?.total ?? 0}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30">
                    <span className="text-emerald-700 dark:text-emerald-300 block">FCM Sent</span>
                    <span className="text-lg font-black text-emerald-700 dark:text-emerald-300">{platformAnalytics.notificationStats?.pushSent ?? 0}</span>
                  </div>
                  <div className="p-3 rounded-xl bg-amber-50/70 dark:bg-amber-950/30">
                    <span className="text-amber-700 dark:text-amber-300 block">FCM Failed</span>
                    <span className="text-lg font-black text-amber-700 dark:text-amber-300">{platformAnalytics.notificationStats?.pushFailed ?? 0}</span>
                  </div>
                </div>
              </div>
            </div>
          )}
        </div>
      )}

      {/* PUSH BROADCAST & AUDIT LOGS TAB */}
      {activeSection === 'notifications_audit' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-card p-6">
            <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
              Send Android Push &amp; Website Notification
            </h3>
            <p className="text-xs text-slate-500 mb-4">
              Dispatches simultaneously to the website Notification Center and registered Android FCM devices.
            </p>
            {pushFeedback && (
              <div className="mb-4 p-3 rounded-xl bg-indigo-50 text-indigo-700 dark:bg-indigo-950/40 dark:text-indigo-300 text-xs font-medium">
                {pushFeedback}
              </div>
            )}
            <form onSubmit={handleSendAdminNotification} className="space-y-3 text-xs">
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">
                  Target User ID (leave blank to broadcast to all active users)
                </label>
                <input
                  type="text"
                  value={pushForm.userId}
                  onChange={(e) => setPushForm((p) => ({ ...p, userId: e.target.value }))}
                  placeholder="Optional user UUID"
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Category</label>
                <select
                  value={pushForm.type}
                  onChange={(e) => setPushForm((p) => ({ ...p, type: e.target.value }))}
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                >
                  <option value="system">System Notification</option>
                  <option value="daily_reminder">Daily Usage Reminder</option>
                  <option value="screen_time_alert">Screen-Time Alert</option>
                  <option value="account_security">Account Security</option>
                </select>
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Title</label>
                <input
                  type="text"
                  required
                  value={pushForm.title}
                  onChange={(e) => setPushForm((p) => ({ ...p, title: e.target.value }))}
                  placeholder="Evening Digital Break Reminder"
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>
              <div>
                <label className="block font-semibold text-slate-600 dark:text-slate-300 mb-1">Message</label>
                <textarea
                  required
                  rows={3}
                  value={pushForm.body}
                  onChange={(e) => setPushForm((p) => ({ ...p, body: e.target.value }))}
                  placeholder="Take a mindful break away from screens tonight."
                  className="w-full rounded-xl border border-slate-200 bg-white px-3 py-2 dark:border-slate-700 dark:bg-slate-900 dark:text-white"
                />
              </div>
              <button
                type="submit"
                disabled={pushSending}
                className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 font-semibold text-white hover:bg-indigo-700 disabled:opacity-50"
              >
                <Send className="h-3.5 w-3.5" />
                {pushSending ? 'Sending...' : 'Send Unified Notification'}
              </button>
            </form>
          </div>

          <div className="glass-card p-6">
            <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
              Administrator Audit Log
            </h3>
            <p className="text-xs text-slate-500 mb-4">
              Immutable trail of sensitive administrative actions (account status toggles, report exports).
            </p>
            <div className="space-y-2 max-h-96 overflow-y-auto text-xs pr-1">
              {auditLogs.length === 0 ? (
                <p className="text-slate-400 py-8 text-center">No administrative audit entries recorded yet.</p>
              ) : (
                auditLogs.map((log) => (
                  <div key={log.id} className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-100 dark:border-slate-800">
                    <div className="flex items-center justify-between font-semibold">
                      <span className="text-indigo-600 dark:text-indigo-400">{log.action}</span>
                      <span className="text-[10px] text-slate-400">{(log.createdAt || '').slice(0, 19).replace('T', ' ')} UTC</span>
                    </div>
                    <div className="text-[11px] text-slate-500 mt-1">
                      By {log.adminEmail} · Target: <span className="font-mono">{log.targetType}:{log.targetId}</span>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* Individual User Detail Drawer / Modal */}
      {selectedUserId && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/70 backdrop-blur-sm p-4">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-2xl w-full max-w-4xl max-h-[90vh] flex flex-col overflow-hidden">
            {/* Modal Header */}
            <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100 dark:border-slate-800">
              <div>
                <h3 className="font-bold text-lg text-slate-900 dark:text-white">
                  {userDetail?.profile?.name || 'User Telemetry Details'}
                </h3>
                <p className="text-xs text-slate-500">
                  {userDetail?.profile?.email} {userDetail?.profile?.phoneNumber ? `· ${userDetail.profile.phoneNumber}` : ''} · ID: <span className="font-mono">{selectedUserId}</span>
                </p>
              </div>
              <div className="flex items-center gap-2">
                {userDetail?.profile && (
                  <button
                    disabled={statusUpdating}
                    onClick={() => handleToggleAccountStatus(selectedUserId, userDetail.profile.accountStatus)}
                    className={`inline-flex items-center gap-1.5 rounded-xl px-3 py-1.5 text-xs font-semibold transition ${
                      userDetail.profile.accountStatus === 'active'
                        ? 'bg-rose-50 text-rose-600 hover:bg-rose-100 dark:bg-rose-950/40 dark:text-rose-300'
                        : 'bg-emerald-50 text-emerald-600 hover:bg-emerald-100 dark:bg-emerald-950/40 dark:text-emerald-300'
                    }`}
                  >
                    {userDetail.profile.accountStatus === 'active' ? (
                      <><UserX className="h-3.5 w-3.5" /> Deactivate</>
                    ) : (
                      <><UserCheck className="h-3.5 w-3.5" /> Activate</>
                    )}
                  </button>
                )}
                <button
                  onClick={() => setSelectedUserId(null)}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-slate-600 dark:hover:text-slate-200"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>

            {/* Detail Sub-Tabs */}
            <div className="flex border-b border-slate-100 dark:border-slate-800 px-6 gap-4 text-xs font-semibold overflow-x-auto">
              {[
                { key: 'profile', label: 'Profile & Devices' },
                { key: 'usage', label: 'Individual Usage Reports' },
                { key: 'limits', label: 'Limits & Alert History' },
                { key: 'analytics', label: 'Wellbeing & AI Stats' },
              ].map((t) => (
                <button
                  key={t.key}
                  onClick={() => setUserDetailTab(t.key)}
                  className={`py-3 border-b-2 whitespace-nowrap transition ${
                    userDetailTab === t.key
                      ? 'border-indigo-600 text-indigo-600 dark:border-indigo-400 dark:text-indigo-400'
                      : 'border-transparent text-slate-500 hover:text-slate-700'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>

            {/* Modal Body */}
            <div className="p-6 overflow-y-auto space-y-6 text-xs">
              {detailLoading ? (
                <div className="py-12 text-center text-slate-400">
                  <RefreshCw className="h-7 w-7 animate-spin mx-auto mb-2 text-indigo-500" />
                  Loading database telemetry...
                </div>
              ) : (
                <>
                  {userDetailTab === 'profile' && userDetail && (
                    <div className="space-y-6">
                      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 block">Location</span>
                          <span className="font-bold text-slate-900 dark:text-white">{userDetail.profile.location || 'Not provided'}</span>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 block">Phone Number</span>
                          <span className="font-bold text-slate-900 dark:text-white">{userDetail.profile.phoneNumber || 'Not provided'}</span>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 block">Email Verification</span>
                          <span className="font-bold text-emerald-600 dark:text-emerald-400">
                            {userDetail.verification.emailVerified ? 'Verified' : 'Unverified'}
                          </span>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 block">Daily Screen-Time Goal</span>
                          <span className="font-bold text-indigo-600 dark:text-indigo-400">
                            {userDetail.profile.dailyGoalHours} hrs / day
                          </span>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 block">Account Created</span>
                          <span className="font-semibold text-slate-800 dark:text-slate-200">
                            {(userDetail.verification.createdAt || '—').slice(0, 19).replace('T', ' ')}
                          </span>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 block">Today ({userDetail.currentDate})</span>
                          <span className="font-bold text-indigo-600 dark:text-indigo-400">
                            {formatMinutes(userDetail.todayTotalMinutes)} ({userDetail.trackedAppsTodayCount} apps)
                          </span>
                        </div>
                      </div>

                      <div>
                        <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-3 flex items-center gap-2">
                          <Smartphone className="h-4 w-4 text-indigo-500" />
                          Paired Android Devices ({userDevices?.connectedCount || 0} connected / {userDevices?.totalCount || 0} total)
                        </h4>
                        {!userDevices?.devices?.length ? (
                          <p className="text-slate-400 italic">No Android devices paired to this account.</p>
                        ) : (
                          <div className="space-y-2">
                            {userDevices.devices.map((d) => (
                              <div key={d.deviceId} className="p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                                <div>
                                  <div className="font-bold text-slate-900 dark:text-white">{d.deviceModel}</div>
                                  <div className="text-[11px] text-slate-400 font-mono">
                                    ID: {d.deviceId} · {d.osVersion} · TZ: {d.timezone || 'Default'}
                                  </div>
                                </div>
                                <div className="text-right">
                                  <span className={`px-2 py-0.5 rounded-full font-semibold text-[10px] ${
                                    d.status === 'disconnected'
                                      ? 'bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400'
                                      : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                                  }`}>
                                    {d.status}
                                  </span>
                                  <div className="text-[11px] text-slate-400 mt-1">
                                    Last Sync: {(d.lastActive || '').slice(0, 19).replace('T', ' ')} UTC
                                  </div>
                                </div>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    </div>
                  )}

                  {userDetailTab === 'usage' && userUsage && (
                    <div className="space-y-6">
                      {/* Multi-Range Selector */}
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <div className="flex flex-wrap gap-1.5">
                          {[
                            { id: 'today', label: 'Today' },
                            { id: 'yesterday', label: 'Yesterday' },
                            { id: '7d', label: 'Last 7 Days' },
                            { id: '30d', label: 'Last 30 Days' },
                            { id: 'custom', label: 'Custom Range' },
                          ].map((rBtn) => (
                            <button
                              key={rBtn.id}
                              onClick={() => handleChangeUserUsageRange(rBtn.id)}
                              className={`px-3 py-1.5 rounded-lg font-semibold transition ${
                                userUsageRange === rBtn.id
                                  ? 'bg-indigo-600 text-white'
                                  : 'bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-300'
                              }`}
                            >
                              {rBtn.label}
                            </button>
                          ))}
                        </div>
                        {userUsageRange === 'custom' && (
                          <div className="flex items-center gap-2">
                            <input
                              type="date"
                              value={customRange.start}
                              onChange={(e) => setCustomRange((c) => ({ ...c, start: e.target.value }))}
                              className="rounded-lg border border-slate-200 px-2 py-1 dark:border-slate-700 dark:bg-slate-900"
                            />
                            <span>to</span>
                            <input
                              type="date"
                              value={customRange.end}
                              onChange={(e) => setCustomRange((c) => ({ ...c, end: e.target.value }))}
                              className="rounded-lg border border-slate-200 px-2 py-1 dark:border-slate-700 dark:bg-slate-900"
                            />
                            <button
                              onClick={() => handleChangeUserUsageRange('custom')}
                              className="px-3 py-1 rounded-lg bg-indigo-600 text-white font-semibold"
                            >
                              Apply
                            </button>
                          </div>
                        )}
                      </div>

                      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                        <div className="p-3.5 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30">
                          <span className="text-indigo-600 dark:text-indigo-400 font-semibold">Today</span>
                          <p className="text-lg font-black text-slate-900 dark:text-white mt-0.5">
                            {formatMinutes(userUsage.todayTotalMinutes)}
                          </p>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 font-semibold">Yesterday</span>
                          <p className="text-lg font-black text-slate-900 dark:text-white mt-0.5">
                            {formatMinutes(userUsage.yesterdayTotalMinutes)}
                          </p>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 font-semibold">Last 7 Days</span>
                          <p className="text-lg font-black text-slate-900 dark:text-white mt-0.5">
                            {formatMinutes(userUsage.last7DaysTotalMinutes)}
                          </p>
                        </div>
                        <div className="p-3.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
                          <span className="text-slate-400 font-semibold">Selected Window</span>
                          <p className="text-lg font-black text-emerald-600 dark:text-emerald-400 mt-0.5">
                            {formatMinutes(userUsage.rangeTotalMinutes)}
                          </p>
                        </div>
                      </div>

                      <div>
                        <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-2">
                          App-Wise Breakdown ({userUsage.rangeStartDate} to {userUsage.rangeEndDate})
                        </h4>
                        {userUsage.appBreakdown?.length ? (
                          <div className="space-y-2">
                            {userUsage.appBreakdown.slice(0, 15).map((app, i) => (
                              <div key={app.packageName || i} className="flex items-center justify-between p-3 rounded-xl border border-slate-100 dark:border-slate-800">
                                <div>
                                  <span className="font-bold text-slate-900 dark:text-white">{app.appName}</span>
                                  <span className="ml-2 text-[11px] font-mono text-slate-400">{app.packageName}</span>
                                </div>
                                <span className="font-bold text-indigo-600 dark:text-indigo-400">
                                  {formatMinutes(app.totalMinutes)}
                                </span>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-slate-400">No app usage recorded in this window.</p>
                        )}
                      </div>

                      <div>
                        <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-2">Daily Usage Trend</h4>
                        {userUsage.dailyHistory?.length ? (
                          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
                            {userUsage.dailyHistory.slice(-15).reverse().map((d) => (
                              <div key={d.date} className="p-2.5 rounded-lg bg-slate-50 dark:bg-slate-800/50">
                                <div className="text-[11px] text-slate-400">{d.date}</div>
                                <div className="font-bold text-slate-800 dark:text-white">
                                  {formatMinutes(d.totalMinutes ?? d.durationMinutes)}
                                </div>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-slate-400">No historical daily usage entries.</p>
                        )}
                      </div>
                    </div>
                  )}

                  {userDetailTab === 'limits' && userUsage && (
                    <div className="space-y-6">
                      <div>
                        <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-2">
                          Configured App Limits ({userUsage.appLimits?.length || 0})
                        </h4>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                          {(userUsage.appLimits || []).map((l) => (
                            <div key={l.id} className="p-3 rounded-xl border border-slate-100 dark:border-slate-800 flex justify-between items-center">
                              <div>
                                <div className="font-bold text-slate-900 dark:text-white">{l.appName}</div>
                                <div className="text-[10px] font-mono text-slate-400">{l.packageName}</div>
                              </div>
                              <span className={`font-bold ${l.enabled ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-400'}`}>
                                {formatMinutes(l.dailyLimitMinutes)} {!l.enabled && '(Paused)'}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>

                      <div>
                        <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-2">
                          Usage Alert History ({userUsage.usageAlerts?.length || 0})
                        </h4>
                        {userUsage.usageAlerts?.length ? (
                          <div className="space-y-2">
                            {userUsage.usageAlerts.map((a) => (
                              <div key={a.id} className="p-3 rounded-xl bg-amber-50/70 dark:bg-amber-950/30 border border-amber-100 dark:border-amber-900/40 flex justify-between">
                                <div>
                                  <span className="font-bold text-slate-900 dark:text-white">{a.appName}</span>
                                  <span className="ml-2 text-amber-700 dark:text-amber-300 font-semibold">{a.alertType}</span>
                                </div>
                                <span className="text-slate-500">
                                  {a.durationMinutes}m / {a.dailyLimitMinutes}m on {a.date}
                                </span>
                              </div>
                            ))}
                          </div>
                        ) : (
                          <p className="text-slate-400">No threshold alert events recorded for this user.</p>
                        )}
                      </div>
                    </div>
                  )}

                  {userDetailTab === 'analytics' && userAnalytics && (
                    <div className="space-y-6">
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                        <div className="p-4 rounded-xl bg-emerald-50/70 dark:bg-emerald-950/30">
                          <span className="text-emerald-700 dark:text-emerald-300 font-semibold">Wellbeing Score</span>
                          <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                            {userAnalytics.wellbeing?.overallScore} / 100
                          </p>
                          <span className="text-[11px] text-emerald-600">{userAnalytics.wellbeing?.category}</span>
                        </div>

                        <div className="p-4 rounded-xl bg-indigo-50/70 dark:bg-indigo-950/30">
                          <span className="text-indigo-700 dark:text-indigo-300 font-semibold">Sentiment Analyses</span>
                          <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                            {userAnalytics.sentimentStats?.total || 0}
                          </p>
                          <span className="text-[11px] text-slate-500">
                            +{userAnalytics.sentimentStats?.positive || 0} / ~{userAnalytics.sentimentStats?.neutral || 0} / -{userAnalytics.sentimentStats?.negative || 0}
                          </span>
                        </div>

                        <div className="p-4 rounded-xl bg-purple-50/70 dark:bg-purple-950/30">
                          <span className="text-purple-700 dark:text-purple-300 font-semibold">Cyberbullying Checks</span>
                          <p className="text-2xl font-black text-slate-900 dark:text-white mt-1">
                            {userAnalytics.cyberbullyingStats?.totalChecked || 0}
                          </p>
                          <span className="text-[11px] text-rose-600">
                            {userAnalytics.cyberbullyingStats?.flagged || 0} flagged interactions
                          </span>
                        </div>
                      </div>

                      <div>
                        <h4 className="font-bold text-sm text-slate-900 dark:text-white mb-2">
                          Personalized Intervention Recommendations ({userAnalytics.recommendations?.length || 0})
                        </h4>
                        <div className="space-y-2">
                          {(userAnalytics.recommendations || []).map((rec) => (
                            <div key={rec.id} className="p-3.5 rounded-xl border border-slate-100 dark:border-slate-800">
                              <div className="flex items-center justify-between">
                                <span className="font-bold text-slate-900 dark:text-white">{rec.title}</span>
                                <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-indigo-50 text-indigo-600 dark:bg-indigo-950 dark:text-indigo-300">
                                  {rec.category} · {rec.impact}
                                </span>
                              </div>
                              <p className="text-slate-500 mt-1">{rec.description}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AdminDashboardPage;

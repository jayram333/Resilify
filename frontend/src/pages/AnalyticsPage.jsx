import React, { useState, useEffect, useCallback } from 'react';
import {
  Download,
  RefreshCw,
  AlertTriangle,
  BarChart3,
  Clock,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import api from '../services/api';

const AnalyticsPage = () => {
  const [range, setRange] = useState('7d');
  const [exporting, setExporting] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [analytics, setAnalytics] = useState({
    days: 7,
    startDate: '',
    endDate: '',
    timezone: '',
    totalMinutes: 0,
    dailyData: [],
    sentimentData: [],
    sentimentTotal: 0,
    cyberbullyingStats: [],
    cyberbullyingTotal: 0,
    topApps: [],
  });

  const fetchAnalytics = useCallback(async ({ silent = false } = {}) => {
    if (!silent) setLoading(true);
    setError('');
    try {
      const days = range === '30d' ? 30 : 7;
      const res = await api.get(`/analytics/reports?days=${days}`);
      setAnalytics(res.data);
    } catch (err) {
      if (!silent) {
        setError(err.response?.data?.detail || 'Failed to load analytics data from database.');
      }
    } finally {
      if (!silent) setLoading(false);
    }
  }, [range]);

  useEffect(() => {
    fetchAnalytics();
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') {
        fetchAnalytics({ silent: true });
      }
    }, 60000);
    const onVis = () => {
      if (document.visibilityState === 'visible') {
        fetchAnalytics({ silent: true });
      }
    };
    document.addEventListener('visibilitychange', onVis);
    return () => {
      clearInterval(timer);
      document.removeEventListener('visibilitychange', onVis);
    };
  }, [fetchAnalytics]);

  const handleExportPDF = async () => {
    setExporting(true);
    try {
      const response = await api.get('/analytics/export-pdf', {
        responseType: 'blob',
      });
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `Resilify_Wellbeing_Report_${range}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
    } catch (err) {
      window.print();
    } finally {
      setExporting(false);
    }
  };

  const formatTotalTime = (mins) => {
    const h = Math.floor((mins || 0) / 60);
    const m = (mins || 0) % 60;
    return `${h}h ${m}m`;
  };

  const hasUsageData = analytics.dailyData.some((d) => d.totalMinutes > 0);
  const hasSentimentData = analytics.sentimentTotal > 0;

  return (
    <div className="space-y-8">
      {/* Header with Date Range and PDF Export */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Analytics &amp; Longitudinal Reports
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Live database analytics ({analytics.startDate || '—'} to {analytics.endDate || '—'} · Total: {formatTotalTime(analytics.totalMinutes)})
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex rounded-xl bg-slate-100 dark:bg-slate-800 p-1 text-xs font-semibold">
            <button
              onClick={() => setRange('7d')}
              className={`px-3 py-1.5 rounded-lg transition ${
                range === '7d' ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm' : 'text-slate-500'
              }`}
            >
              7 Days
            </button>
            <button
              onClick={() => setRange('30d')}
              className={`px-3 py-1.5 rounded-lg transition ${
                range === '30d' ? 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400 shadow-sm' : 'text-slate-500'
              }`}
            >
              30 Days
            </button>
          </div>

          <button
            onClick={fetchAnalytics}
            disabled={loading}
            className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 transition"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>

          <button
            onClick={handleExportPDF}
            disabled={exporting}
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2.5 text-xs font-semibold text-white shadow-md shadow-indigo-500/25 hover:bg-indigo-500 transition"
          >
            <Download className="h-4 w-4" />
            {exporting ? 'Generating PDF...' : 'Export Wellness Report (PDF)'}
          </button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 dark:border-rose-900/40 dark:bg-rose-950/30 dark:text-rose-300">
          <AlertTriangle className="h-5 w-5 shrink-0" />
          <p>{error}</p>
        </div>
      )}

      {/* Main Charts: Daily Categorical Breakdown & Sentiment Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="glass-card p-6 lg:col-span-2">
          <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
            Daily Screen Time by Category (Hours)
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-6">
            Calculated directly from stored Android &amp; manual records ({range === '30d' ? 'Last 30 Calendar Days' : 'Last 7 Calendar Days'})
          </p>

          {loading ? (
            <div className="h-72 flex items-center justify-center text-xs text-slate-400">
              <RefreshCw className="h-6 w-6 animate-spin mr-2 text-indigo-500" /> Loading database usage trends...
            </div>
          ) : hasUsageData ? (
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.dailyData}>
                  <XAxis dataKey="day" stroke="#94a3b8" fontSize={11} tickLine={false} />
                  <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: '#1e293b',
                      borderColor: '#334155',
                      borderRadius: '12px',
                      color: '#fff',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="study" fill="#6366f1" name="Academic / Utility" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="entertainment" fill="#ec4899" name="Entertainment / Apps" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="social" fill="#f59e0b" name="Social Messaging" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="h-72 flex flex-col items-center justify-center text-xs text-slate-400">
              <Clock className="h-9 w-9 mb-2 opacity-40" />
              <p>No screen-time records recorded during this {range === '30d' ? '30-day' : '7-day'} window.</p>
            </div>
          )}
        </div>

        {/* Sentiment Polarity Distribution */}
        <div className="glass-card p-6">
          <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
            Sentiment Polarity Distribution
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">
            {analytics.sentimentTotal} voluntarily screened text(s)
          </p>

          {hasSentimentData ? (
            <>
              <div className="h-56 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={analytics.sentimentData}
                      cx="50%"
                      cy="50%"
                      innerRadius={50}
                      outerRadius={75}
                      paddingAngle={5}
                      dataKey="value"
                    >
                      {analytics.sentimentData.map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <Tooltip formatter={(val) => `${val}%`} />
                  </PieChart>
                </ResponsiveContainer>
              </div>

              <div className="space-y-2 mt-2 text-xs">
                {analytics.sentimentData.map((s) => (
                  <div key={s.name} className="flex justify-between items-center">
                    <span className="flex items-center gap-2 text-slate-600 dark:text-slate-400">
                      <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: s.color }} />
                      {s.name} ({s.count})
                    </span>
                    <span className="font-bold text-slate-900 dark:text-white">{s.value}%</span>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <div className="h-56 flex flex-col items-center justify-center text-xs text-slate-400 text-center">
              <BarChart3 className="h-8 w-8 mb-2 opacity-40" />
              <p>No sentiment analyses saved yet. Screen a message in Sentiment Analysis to populate real metrics.</p>
            </div>
          )}
        </div>
      </div>

      {/* Top Apps & Cyberbullying Classification Breakdown */}
      {analytics.topApps && analytics.topApps.length > 0 && (
        <div className="glass-card p-6">
          <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
            Top Applications in Selected Period
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">
            App-wise breakdown from synced and manual logs
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-3 text-xs">
            {analytics.topApps.slice(0, 5).map((app) => (
              <div key={app.appName} className="p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40">
                <p className="font-bold text-slate-900 dark:text-white truncate">{app.appName}</p>
                <p className="text-lg font-black text-indigo-600 dark:text-indigo-400 mt-1">{formatTotalTime(app.durationMinutes)}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Cyberbullying Classification History Breakdown */}
      <div className="glass-card p-6">
        <h3 className="font-bold text-base text-slate-900 dark:text-white mb-1">
          Cyberbullying Detection Statistics
        </h3>
        <p className="text-xs text-slate-500 dark:text-slate-400 mb-6">
          Distribution across {analytics.cyberbullyingTotal} screened communication(s)
        </p>

        <div className="grid grid-cols-1 sm:grid-cols-5 gap-4">
          {analytics.cyberbullyingStats.map((item) => (
            <div key={item.category} className="p-4 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-850 text-center">
              <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 truncate">{item.category}</p>
              <p className="text-2xl font-black text-indigo-600 dark:text-indigo-400 mt-1">{item.count}</p>
              <span className="text-[10px] text-slate-400">Logged Scans</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

export default AnalyticsPage;

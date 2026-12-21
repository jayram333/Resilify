import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import StatCard from '../components/StatCard';
import {
  Clock,
  Award,
  ShieldAlert,
  MessageSquareHeart,
  TrendingDown,
  TrendingUp,
  Sparkles,
  ArrowRight,
  Lightbulb,
  CheckCircle,
  AlertTriangle,
  RefreshCw,
  Smartphone
} from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  BarChart,
  Bar
} from 'recharts';
import { Link } from 'react-router-dom';
import api from '../services/api';

const COLORS = ['#6366f1', '#ec4899', '#f59e0b', '#10b981', '#8b5cf6', '#06b6d4'];

const DashboardPage = () => {
  const { user } = useAuth();
  const [loading, setLoading] = useState(true);
  const [dashboardData, setDashboardData] = useState({
    dailyScreenTime: '0m',
    todayTotalMinutes: 0,
    todayTotalSeconds: 0,
    lastSyncTimestamp: null,
    weeklyAverage: '0 hrs',
    wellbeingScore: 82,
    scoreCategory: 'Good',
    sentimentSummary: { positive: 0, neutral: 0, negative: 0 },
    cyberbullyingStats: { totalChecked: 0, flagged: 0 },
    weeklyProgress: [],
    platformDistribution: [],
    recommendations: [],
    recentActivities: [],
    connectedDevicesCount: 0,
    exceededLimitsCount: 0,
    mostUsedPlatform: 'None',
  });

  const fetchDashboard = async ({ silent = false } = {}) => {
    if (!silent) setLoading(true);
    try {
      const res = await api.get('/analytics/dashboard');
      setDashboardData(res.data);
    } catch (err) {
      if (!silent) {
        console.warn('Failed to fetch dashboard analytics from backend:', err);
      }
    } finally {
      if (!silent) setLoading(false);
    }
  };

  useEffect(() => {
    fetchDashboard();
    const intervalId = setInterval(() => {
      if (document.visibilityState === 'visible') {
        fetchDashboard({ silent: true });
      }
    }, 30000);
    const onVisibility = () => {
      if (document.visibilityState === 'visible') {
        fetchDashboard({ silent: true });
      }
    };
    document.addEventListener('visibilitychange', onVisibility);
    return () => {
      clearInterval(intervalId);
      document.removeEventListener('visibilitychange', onVisibility);
    };
  }, []);

  return (
    <div className="space-y-8">
      {/* Welcome & Overview Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            Hello, {user?.name ? user.name.split(' ')[0] : 'User'} 👋
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Here is your daily digital wellbeing overview and psychological resilience metrics.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={fetchDashboard}
            className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs font-semibold text-slate-700 shadow-sm hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-300 transition"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh Data
          </button>
          <Link
            to="/usage"
            className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-sm shadow-indigo-500/25 hover:bg-indigo-500 transition"
          >
            <Smartphone className="h-3.5 w-3.5" />
            Screen Time &amp; Limits
          </Link>
        </div>
      </div>

      {/* Android Device Status & Limit Alerts Banner */}
      {dashboardData.exceededLimitsCount > 0 ? (
        <div className="flex items-center justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50/80 p-4 text-xs text-rose-800 dark:border-rose-900/40 dark:bg-rose-950/30 dark:text-rose-300">
          <div className="flex items-center gap-3">
            <AlertTriangle className="h-5 w-5 shrink-0 text-rose-600" />
            <div>
              <p className="font-bold">
                Daily Limit Alert: {dashboardData.exceededLimitsCount} application limit{dashboardData.exceededLimitsCount > 1 ? 's' : ''} exceeded today!
              </p>
              <p className="text-[11px] text-rose-600/80 dark:text-rose-400">
                Resilify AI recommends taking a digital break or reviewing your active application limits.
              </p>
            </div>
          </div>
          <Link
            to="/usage"
            className="rounded-lg bg-rose-600 px-3 py-1.5 font-semibold text-white hover:bg-rose-500 transition text-[11px]"
          >
            Review Limits
          </Link>
        </div>
      ) : (
        <div className="flex items-center justify-between rounded-xl border border-slate-100 bg-white/60 p-3 text-xs text-slate-600 dark:border-slate-800/80 dark:bg-slate-900/40 dark:text-slate-400">
          <div className="flex items-center gap-2.5">
            <Smartphone className="h-4 w-4 text-indigo-500" />
            <span>
              {dashboardData.connectedDevicesCount > 0
                ? `Android Tracking: ${dashboardData.connectedDevicesCount} device synced automatically via WorkManager.`
                : 'Android Tracking: No mobile device connected. Download the Resilify companion app for automatic screen-time sync.'}
            </span>
          </div>
          <Link
            to="/usage"
            className="font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400 transition"
          >
            Manage Synchronization &rarr;
          </Link>
        </div>
      )}

      {/* KPI Stats Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <StatCard
          title="Today's Screen Time"
          value={dashboardData.dailyScreenTime}
          icon={Clock}
          color="indigo"
          change={`Avg ${dashboardData.weeklyAverage}`}
          changeType="positive"
          description={dashboardData.lastSyncTimestamp ? `Synced ${new Date(dashboardData.lastSyncTimestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}` : 'Today local calendar day'}
        />
        <StatCard
          title="Digital Wellbeing Score"
          value={dashboardData.wellbeingScore}
          unit="/ 100"
          icon={Award}
          color="emerald"
          change={dashboardData.scoreCategory}
          changeType="positive"
          description="Calculated from 5 metrics"
        />
        <StatCard
          title="Sentiment Evaluated"
          value={(dashboardData.sentimentSummary?.positive ?? 0) + (dashboardData.sentimentSummary?.neutral ?? 0) + (dashboardData.sentimentSummary?.negative ?? 0)}
          icon={MessageSquareHeart}
          color="amber"
          description={`${dashboardData.sentimentSummary?.positive ?? 0} positive interactions`}
        />
        <StatCard
          title="Cyberbullying Shield"
          value={dashboardData.cyberbullyingStats?.totalChecked ?? 0}
          icon={ShieldAlert}
          color="purple"
          description={`${dashboardData.cyberbullyingStats?.flagged ?? 0} harmful texts intercepted`}
        />
      </div>

      {/* Charts Section: Weekly Progression & Platform Distribution */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Weekly Screen Time & Score Progression */}
        <div className="glass-card p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="font-bold text-base text-slate-900 dark:text-white">
                Weekly Screen Time & Wellbeing Trend
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Comparison of daily hours vs calculated wellbeing index
              </p>
            </div>
            <span className="text-xs font-medium text-indigo-600 dark:text-indigo-400">
              Avg: {dashboardData.weeklyAverage}
            </span>
          </div>

          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={dashboardData.weeklyProgress}>
                <defs>
                  <linearGradient id="scoreGrad" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4}/>
                    <stop offset="95%" stopColor="#6366f1" stopOpacity={0.0}/>
                  </linearGradient>
                </defs>
                <XAxis dataKey="day" stroke="#94a3b8" fontSize={12} tickLine={false} />
                <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1e293b',
                    borderColor: '#334155',
                    borderRadius: '12px',
                    color: '#f8fafc',
                    fontSize: '12px'
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="score"
                  stroke="#6366f1"
                  strokeWidth={3}
                  fillOpacity={1}
                  fill="url(#scoreGrad)"
                  name="Wellbeing Index"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Social Media Usage Distribution */}
        <div className="glass-card p-6">
          <h3 className="font-bold text-base text-slate-900 dark:text-white">
            Platform Consumption
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mb-4">
            Voluntary breakdown of tracked apps
          </p>

          <div className="h-52 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={dashboardData.platformDistribution}
                  cx="50%"
                  cy="50%"
                  innerRadius={50}
                  outerRadius={75}
                  paddingAngle={4}
                  dataKey="value"
                >
                  {dashboardData.platformDistribution.map((entry, index) => (
                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#1e293b',
                    borderColor: '#334155',
                    borderRadius: '12px',
                    color: '#fff',
                    fontSize: '12px'
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>

          <div className="mt-3 flex flex-wrap gap-2 justify-center text-[11px]">
            {dashboardData.platformDistribution.map((item, idx) => (
              <span key={item.name} className="flex items-center gap-1.5 text-slate-600 dark:text-slate-400">
                <span className="h-2 w-2 rounded-full" style={{ backgroundColor: COLORS[idx % COLORS.length] }}></span>
                {item.name} ({item.value}%)
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Two Column Grid: AI Recommendations & Recent Activity */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Personalized Recommendations */}
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <div className="p-2 rounded-xl bg-amber-500/10 text-amber-600 dark:text-amber-400">
                <Lightbulb className="h-5 w-5" />
              </div>
              <h3 className="font-bold text-base text-slate-900 dark:text-white">
                Personalized Interventions
              </h3>
            </div>
            <Link
              to="/recommendations"
              className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline flex items-center gap-1"
            >
              View All <ArrowRight className="h-3 w-3" />
            </Link>
          </div>

          <div className="space-y-3">
            {dashboardData.recommendations.map((rec) => (
              <div
                key={rec.id}
                className="p-4 rounded-xl border border-slate-200/80 bg-slate-50/50 dark:border-slate-800 dark:bg-slate-800/40"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-indigo-600 dark:text-indigo-400">
                    {rec.category}
                  </span>
                  <span className="text-[10px] font-semibold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-600 dark:bg-emerald-950/60 dark:text-emerald-400">
                    {rec.impact}
                  </span>
                </div>
                <h4 className="mt-1 font-semibold text-sm text-slate-900 dark:text-white">
                  {rec.title}
                </h4>
                <p className="mt-1 text-xs text-slate-600 dark:text-slate-400">
                  {rec.description}
                </p>
              </div>
            ))}
          </div>
        </div>

        {/* Recent Resilience Log */}
        <div className="glass-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="font-bold text-base text-slate-900 dark:text-white">
              Recent Activity & Safety Logs
            </h3>
            <Link
              to="/analytics"
              className="text-xs font-semibold text-indigo-600 dark:text-indigo-400 hover:underline flex items-center gap-1"
            >
              Full History <ArrowRight className="h-3 w-3" />
            </Link>
          </div>

          <div className="space-y-3">
            {dashboardData.recentActivities.map((act, index) => (
              <div
                key={index}
                className="flex items-center justify-between p-3.5 rounded-xl border border-slate-100 bg-white dark:border-slate-800 dark:bg-slate-900/60"
              >
                <div className="flex items-center gap-3">
                  <div className="h-8 w-8 rounded-lg bg-indigo-50 dark:bg-indigo-950/50 text-indigo-600 dark:text-indigo-400 flex items-center justify-center">
                    <Sparkles className="h-4 w-4" />
                  </div>
                  <div>
                    <p className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                      {act.title}
                    </p>
                    <p className="text-[10px] text-slate-400">{act.time}</p>
                  </div>
                </div>
                <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400">
                  {act.badge}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};

export default DashboardPage;

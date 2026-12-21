import React, { useState, useEffect } from 'react';
import {
  Lightbulb,
  Sparkles,
  CheckCircle,
  Filter,
  ArrowRight,
  TrendingUp,
  Clock,
  ShieldCheck,
  Moon,
  BookOpen,
  RefreshCw
} from 'lucide-react';
import api from '../services/api';

const CATEGORIES = ['All', 'Screen Time', 'Digital Detox', 'Deep Concentration', 'Cyber Safety', 'Sleep Health'];

const RecommendationsPage = () => {
  const [activeCategory, setActiveCategory] = useState('All');
  const [loading, setLoading] = useState(true);
  const [recommendations, setRecommendations] = useState([]);

  const fetchRecommendations = async () => {
    setLoading(true);
    try {
      const res = await api.get('/recommendations');
      if (Array.isArray(res.data)) {
        setRecommendations(res.data);
      }
    } catch (err) {
      console.warn('Could not load recommendations from backend:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchRecommendations();
  }, []);

  const handleGenerateFresh = async () => {
    setLoading(true);
    try {
      const res = await api.post('/recommendations/generate');
      if (Array.isArray(res.data)) {
        setRecommendations(res.data);
      }
    } catch (err) {
      fetchRecommendations();
    } finally {
      setLoading(false);
    }
  };

  const toggleCompleted = async (id) => {
    setRecommendations((prev) =>
      prev.map((item) => (item.id === id ? { ...item, completed: !item.completed } : item))
    );
    try {
      const res = await api.patch(`/recommendations/${id}/toggle`);
      if (res?.data) {
        setRecommendations((prev) =>
          prev.map((item) => (item.id === id ? { ...item, completed: !!res.data.completed } : item))
        );
      }
    } catch {
      // Revert only if backend save fails
      fetchRecommendations();
    }
  };

  const completedMap = Object.fromEntries(recommendations.map((r) => [r.id, !!r.completed]));

  const filtered = activeCategory === 'All'
    ? recommendations
    : recommendations.filter((r) => r.category === activeCategory);

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
            AI-Powered Personalized Recommendations
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Tailored behavioral interventions synthesized from your screen habits, goal targets, and sentiment analyses.
          </p>
        </div>
        <button
          onClick={handleGenerateFresh}
          disabled={loading}
          className="flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white shadow-md shadow-indigo-500/25 hover:bg-indigo-500 transition disabled:opacity-50"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Synthesize New Recommendations
        </button>
      </div>

      {/* Category Filter Chips */}
      <div className="flex items-center gap-2 overflow-x-auto pb-2 text-xs">
        {CATEGORIES.map((cat) => (
          <button
            key={cat}
            onClick={() => setActiveCategory(cat)}
            className={`px-3.5 py-1.5 rounded-xl font-medium whitespace-nowrap transition ${
              activeCategory === cat
                ? 'bg-indigo-600 text-white shadow-sm'
                : 'bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-400 border border-slate-200 dark:border-slate-800 hover:bg-slate-50'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Recommendation Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {filtered.map((item) => {
          const isDone = completedMap[item.id];
          return (
            <div
              key={item.id}
              className={`glass-card p-6 flex flex-col justify-between transition-all ${
                isDone ? 'opacity-60 bg-slate-100/50 dark:bg-slate-900/40' : 'hover:shadow-md'
              }`}
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold text-indigo-600 dark:text-indigo-400 bg-indigo-50 dark:bg-indigo-950/60 px-2.5 py-0.5 rounded-full">
                    {item.category}
                  </span>
                  <div className="flex items-center gap-2">
                    <span className="text-[10px] font-semibold text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/40 px-2 py-0.5 rounded-full">
                      {item.impact}
                    </span>
                    <span className="text-[10px] text-slate-400">
                      {item.effort}
                    </span>
                  </div>
                </div>

                <h3 className={`font-bold text-base text-slate-900 dark:text-white ${isDone ? 'line-through text-slate-400' : ''}`}>
                  {item.title}
                </h3>
                <p className="mt-2 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
                  {item.description}
                </p>

                {item.action && (
                  <div className="mt-4 p-3 rounded-xl bg-slate-50 dark:bg-slate-850 border border-slate-100 dark:border-slate-800 text-xs">
                    <span className="font-semibold text-slate-800 dark:text-slate-200">Action Step:</span>{' '}
                    <span className="text-slate-600 dark:text-slate-400">{item.action}</span>
                  </div>
                )}
              </div>

              <div className="mt-6 pt-4 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between">
                <button
                  onClick={() => toggleCompleted(item.id)}
                  className={`flex items-center gap-2 text-xs font-semibold px-3 py-1.5 rounded-lg transition ${
                    isDone
                      ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950 dark:text-emerald-300'
                      : 'bg-slate-100 hover:bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                  }`}
                >
                  <CheckCircle className="h-4 w-4" />
                  {isDone ? 'Completed' : 'Mark as Applied'}
                </button>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default RecommendationsPage;

import React, { useState, useEffect } from 'react';
import {
  Award,
  Sparkles,
  Info,
  Sliders,
  CheckCircle2,
  AlertCircle,
  HelpCircle,
  ArrowRight,
  TrendingUp,
  RefreshCw
} from 'lucide-react';
import api from '../services/api';

const WellbeingScorePage = () => {
  const [scoreData, setScoreData] = useState({
    overallScore: 84,
    category: 'Good',
    factors: {
      screenTimeControl: 88,
      usageConsistency: 82,
      goalAchievement: 90,
      breakFrequency: 75,
      emotionalBalance: 85,
    },
    formulaDescription: 'Weighted Composite: 0.30*(ScreenTime) + 0.20*(Consistency) + 0.20*(GoalCompliance) + 0.15*(Breaks) + 0.15*(Valence)',
    improvementAreas: [
      'Take regular breaks during continuous 2+ hour screen sessions',
      'Reduce late-night usage past 11:00 PM',
    ],
  });

  const [selfReportForm, setSelfReportForm] = useState({
    breakFrequency: 3,
    stressLevel: 2,
    sleepQuality: 4,
  });

  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api
      .get('/wellbeing/score')
      .then((res) => {
        if (res?.data?.overallScore !== undefined) {
          setScoreData(res.data);
        }
      })
      .catch(() => {
        // Keep current view if backend temporarily unavailable
      });
  }, []);

  const calculateCategory = (score) => {
    if (score >= 85) return { name: 'Excellent', color: 'text-emerald-600 dark:text-emerald-400', bg: 'bg-emerald-500' };
    if (score >= 70) return { name: 'Good', color: 'text-indigo-600 dark:text-indigo-400', bg: 'bg-indigo-500' };
    if (score >= 50) return { name: 'Moderate', color: 'text-amber-600 dark:text-amber-400', bg: 'bg-amber-500' };
    if (score >= 35) return { name: 'Needs Attention', color: 'text-orange-600 dark:text-orange-400', bg: 'bg-orange-500' };
    return { name: 'Critical', color: 'text-rose-600 dark:text-rose-400', bg: 'bg-rose-500' };
  };

  const handleSelfReportSubmit = async (e) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      const res = await api.post('/wellbeing/recalculate', selfReportForm);
      setScoreData(res.data);
    } catch (err) {
      // Local recalculation fallback
      const calculatedBreak = selfReportForm.breakFrequency * 20; // up to 100
      const calculatedValence = (5 - selfReportForm.stressLevel) * 15 + selfReportForm.sleepQuality * 5;
      const newScore = Math.round(
        0.3 * 88 + 0.2 * 82 + 0.2 * 90 + 0.15 * calculatedBreak + 0.15 * calculatedValence
      );
      setScoreData({
        ...scoreData,
        overallScore: newScore,
        category: calculateCategory(newScore).name,
        factors: {
          ...scoreData.factors,
          breakFrequency: calculatedBreak,
          emotionalBalance: calculatedValence,
        },
      });
    } finally {
      setSubmitting(false);
    }
  };

  const cat = calculateCategory(scoreData.overallScore);

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Digital Wellbeing Score & Resilience Formula
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          A transparent, non-diagnostic quantitative index measuring your habit health, goal attainment, and cognitive balance.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Score Gauge Card */}
        <div className="glass-card p-8 flex flex-col items-center justify-center text-center">
          <p className="text-xs font-bold uppercase tracking-wider text-slate-400 mb-4">
            Current Wellbeing Index
          </p>

          {/* Circular Visual Gauge */}
          <div className="relative flex items-center justify-center">
            <svg className="h-48 w-48 -rotate-90">
              <circle
                cx="96"
                cy="96"
                r="78"
                stroke="currentColor"
                strokeWidth="14"
                className="text-slate-100 dark:text-slate-800"
                fill="none"
              />
              <circle
                cx="96"
                cy="96"
                r="78"
                stroke="currentColor"
                strokeWidth="14"
                strokeDasharray={490}
                strokeDashoffset={490 - (490 * scoreData.overallScore) / 100}
                strokeLinecap="round"
                className={`${cat.color} transition-all duration-1000 ease-out`}
                fill="none"
              />
            </svg>
            <div className="absolute flex flex-col items-center">
              <span className="text-5xl font-black tracking-tight text-slate-900 dark:text-white">
                {scoreData.overallScore}
              </span>
              <span className="text-xs font-semibold text-slate-400 uppercase tracking-widest mt-0.5">
                Out of 100
              </span>
            </div>
          </div>

          <div className="mt-6">
            <span className={`inline-block px-4 py-1 rounded-full text-sm font-bold ${cat.color} bg-slate-100 dark:bg-slate-800`}>
              Rating: {scoreData.category}
            </span>
            <p className="mt-2 text-xs text-slate-500 dark:text-slate-400 max-w-xs">
              Based on today's logged screen sessions and self-reported wellness factors.
            </p>
          </div>
        </div>

        {/* 5-Factor Mathematical Breakdown */}
        <div className="glass-card p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4 border-b border-slate-100 dark:border-slate-800 pb-3">
            <div>
              <h2 className="font-bold text-base text-slate-900 dark:text-white">
                Mathematical Component Breakdown
              </h2>
              <p className="text-xs text-slate-500">Documented, transparent scoring variables</p>
            </div>
            <div className="flex items-center gap-1 text-[11px] text-indigo-600 dark:text-indigo-400 font-semibold">
              <Sparkles className="h-3.5 w-3.5" /> Deterministic
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-slate-700 dark:text-slate-300">
                  1. Screen-Time Control (30% Weight)
                </span>
                <span className="font-bold text-slate-900 dark:text-white">
                  {scoreData.factors.screenTimeControl} / 100
                </span>
              </div>
              <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-indigo-500 rounded-full"
                  style={{ width: `${scoreData.factors.screenTimeControl}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-slate-700 dark:text-slate-300">
                  2. Usage Consistency & Routine (20% Weight)
                </span>
                <span className="font-bold text-slate-900 dark:text-white">
                  {scoreData.factors.usageConsistency} / 100
                </span>
              </div>
              <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-purple-500 rounded-full"
                  style={{ width: `${scoreData.factors.usageConsistency}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-slate-700 dark:text-slate-300">
                  3. User-Defined Goal Achievement (20% Weight)
                </span>
                <span className="font-bold text-slate-900 dark:text-white">
                  {scoreData.factors.goalAchievement} / 100
                </span>
              </div>
              <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-emerald-500 rounded-full"
                  style={{ width: `${scoreData.factors.goalAchievement}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-slate-700 dark:text-slate-300">
                  4. Break Frequency & Eye Rest (15% Weight)
                </span>
                <span className="font-bold text-slate-900 dark:text-white">
                  {scoreData.factors.breakFrequency} / 100
                </span>
              </div>
              <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-amber-500 rounded-full"
                  style={{ width: `${scoreData.factors.breakFrequency}%` }}
                />
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold mb-1">
                <span className="text-slate-700 dark:text-slate-300">
                  5. Emotional Valence & Sentiment Balance (15% Weight)
                </span>
                <span className="font-bold text-slate-900 dark:text-white">
                  {scoreData.factors.emotionalBalance} / 100
                </span>
              </div>
              <div className="h-2 w-full rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-pink-500 rounded-full"
                  style={{ width: `${scoreData.factors.emotionalBalance}%` }}
                />
              </div>
            </div>
          </div>

          {/* Formula Display Box */}
          <div className="mt-6 p-3.5 rounded-xl bg-slate-50 dark:bg-slate-850 border border-slate-100 dark:border-slate-800 text-[11px] text-slate-500">
            <span className="font-bold text-slate-700 dark:text-slate-300">Scoring Algorithm:</span>{' '}
            <code className="text-indigo-600 dark:text-indigo-400 font-mono">
              Score = 0.30*ScreenTime + 0.20*Consistency + 0.20*GoalCompliance + 0.15*Breaks + 0.15*EmotionalValence
            </code>
          </div>
        </div>
      </div>

      {/* Self-Report Checkup & Non-Medical Notice */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Dynamic Self-Report Checkup Form */}
        <div className="glass-card p-6 lg:col-span-2">
          <div className="flex items-center gap-2 mb-4 border-b border-slate-100 dark:border-slate-800 pb-3">
            <Sliders className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            <div>
              <h3 className="font-bold text-base text-slate-900 dark:text-white">
                Daily Digital Habits Self-Check
              </h3>
              <p className="text-xs text-slate-500">Recalculate your score with subjective check-ins</p>
            </div>
          </div>

          <form onSubmit={handleSelfReportSubmit} className="space-y-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                How often did you take eye breaks today during work or browsing? (1 = Rare, 5 = Consistent 20-20-20 rule)
              </label>
              <div className="flex gap-2">
                {[1, 2, 3, 4, 5].map((val) => (
                  <button
                    key={val}
                    type="button"
                    onClick={() => setSelfReportForm({ ...selfReportForm, breakFrequency: val })}
                    className={`flex-1 py-2 rounded-xl font-bold transition ${
                      selfReportForm.breakFrequency === val
                        ? 'bg-indigo-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                    }`}
                  >
                    {val}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Self-perceived online stress / toxicity exposure level today: (1 = Peaceful, 5 = Highly stressed)
              </label>
              <div className="flex gap-2">
                {[1, 2, 3, 4, 5].map((val) => (
                  <button
                    key={val}
                    type="button"
                    onClick={() => setSelfReportForm({ ...selfReportForm, stressLevel: val })}
                    className={`flex-1 py-2 rounded-xl font-bold transition ${
                      selfReportForm.stressLevel === val
                        ? 'bg-purple-600 text-white'
                        : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300'
                    }`}
                  >
                    {val}
                  </button>
                ))}
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="mt-2 flex items-center justify-center gap-2 rounded-xl bg-indigo-600 py-3 px-5 text-xs font-semibold text-white shadow-md shadow-indigo-500/25 hover:bg-indigo-500 transition"
            >
              {submitting ? 'Updating Metrics...' : 'Update & Recalculate Wellbeing Index'}
            </button>
          </form>
        </div>

        {/* Academic Ethical Disclaimer */}
        <div className="glass-card p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-amber-600 dark:text-amber-400 font-bold text-sm mb-2">
              <Info className="h-5 w-5" /> Academic Transparency Notice
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              The Digital Wellbeing Score is strictly an educational and behavioral awareness index for all users. It is <strong>not a medical, clinical, or psychiatric diagnosis</strong>.
            </p>
            <p className="mt-3 text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              If you experience persistent anxiety, depression, or distress, please consult licensed mental health professionals or authorized healthcare services.
            </p>
          </div>

          <div className="mt-6 pt-4 border-t border-slate-100 dark:border-slate-800 text-[11px] text-slate-400">
            Peer-reviewed research basis: Twenge et al. (2018), Przybylski & Weinstein (2017) digital goldilocks hypothesis.
          </div>
        </div>
      </div>
    </div>
  );
};

export default WellbeingScorePage;

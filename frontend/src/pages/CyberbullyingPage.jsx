import React, { useState, useEffect } from 'react';
import {
  ShieldAlert,
  Sparkles,
  AlertCircle,
  Info,
  PhoneCall,
  Lock,
  History
} from 'lucide-react';
import api from '../services/api';

const CATEGORIES = [
  'Non-bullying',
  'Insulting language',
  'Harassment',
  'Threatening language',
  'Hate-related language'
];

const CyberbullyingPage = () => {
  const [text, setText] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [prediction, setPrediction] = useState(null);
  const [history, setHistory] = useState([]);
  const [consent, setConsent] = useState(true);

  const fetchHistory = async () => {
    try {
      const res = await api.get('/ai/cyberbullying/history');
      setHistory(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.warn('Could not load cyberbullying history:', err);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleClassify = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;

    setLoading(true);
    setError('');
    try {
      const res = await api.post('/ai/cyberbullying/analyze', {
        text,
        consent_to_store: consent
      });
      setPrediction(res.data);
      if (consent) {
        await fetchHistory();
      }
    } catch (err) {
      setPrediction(null);
      setError(
        err.response?.data?.detail ||
          'Cyberbullying classification model is currently unavailable. Please verify backend API connectivity.'
      );
    } finally {
      setLoading(false);
    }
  };

  const getRiskBadgeColor = (risk) => {
    switch (risk?.toLowerCase()) {
      case 'severe':
      case 'high':
        return 'bg-rose-100 text-rose-800 border-rose-300 dark:bg-rose-950 dark:text-rose-200 dark:border-rose-900';
      case 'medium':
        return 'bg-amber-100 text-amber-800 border-amber-300 dark:bg-amber-950 dark:text-amber-200 dark:border-amber-900';
      default:
        return 'bg-emerald-100 text-emerald-800 border-emerald-300 dark:bg-emerald-950 dark:text-emerald-200 dark:border-emerald-900';
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          AI Cyberbullying & Harmful Content Shield
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Screen suspicious incoming comments, direct messages, or threads using multi-class NLP machine learning models.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Main Detector Form */}
        <div className="glass-card p-6 lg:col-span-2">
          <form onSubmit={handleClassify} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                Paste Received Online Text
              </label>
              <textarea
                rows="5"
                required
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Paste the received comment or message to scan for abusive language, threats, insults, or harassment..."
                className="w-full rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-800 dark:bg-slate-900 dark:text-white"
              />
            </div>

            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pt-2">
              <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-600 dark:text-slate-400">
                <input
                  type="checkbox"
                  checked={consent}
                  onChange={(e) => setConsent(e.target.checked)}
                  className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
                <Lock className="h-4 w-4 text-indigo-500" />
                Store anonymized classification result for user safety records
              </label>

              <button
                type="submit"
                disabled={loading || !text.trim()}
                className="flex items-center justify-center gap-2 rounded-xl bg-rose-600 px-6 py-3 text-xs font-semibold text-white shadow-md shadow-rose-500/20 hover:bg-rose-500 disabled:opacity-50 transition"
              >
                {loading ? (
                  <>
                    <Sparkles className="h-4 w-4 animate-spin" /> Evaluating Toxic Semantics...
                  </>
                ) : (
                  <>
                    <ShieldAlert className="h-4 w-4" /> Run Cyberbullying Scan
                  </>
                )}
              </button>
            </div>
          </form>

          {error && (
            <div className="mt-5 flex items-center gap-3 rounded-xl bg-rose-50 p-4 text-xs text-rose-700 dark:bg-rose-950/40 dark:text-rose-300 border border-rose-200 dark:border-rose-900/40">
              <AlertCircle className="h-4 w-4 shrink-0" />
              <p>{error}</p>
            </div>
          )}

          {/* Classification Results */}
          {prediction && (
            <div className="mt-8 border-t border-slate-200 dark:border-slate-800 pt-6">
              <h3 className="font-bold text-sm uppercase tracking-wider text-slate-400 mb-4">
                Harm Evaluation Output
              </h3>

              <div className="p-6 rounded-2xl border border-slate-200 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-900/60">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    <div className="p-2.5 rounded-xl bg-rose-500/10 text-rose-600 dark:text-rose-400">
                      <ShieldAlert className="h-6 w-6" />
                    </div>
                    <div>
                      <h4 className="font-extrabold text-xl text-slate-900 dark:text-white">
                        {prediction.category}
                      </h4>
                      <p className="text-xs text-slate-500">
                        ML Confidence: {(prediction.confidence * 100).toFixed(1)}%
                      </p>
                    </div>
                  </div>
                  <span
                    className={`text-xs font-bold uppercase tracking-wider px-3 py-1 rounded-full border ${getRiskBadgeColor(
                      prediction.riskLevel
                    )}`}
                  >
                    Risk: {prediction.riskLevel}
                  </span>
                </div>

                {/* Safe Intervention Recommendation */}
                <div className="mt-5 rounded-xl border border-indigo-100 bg-indigo-50/60 p-4 text-xs dark:border-indigo-900/40 dark:bg-indigo-950/40">
                  <div className="flex items-center gap-2 font-bold text-indigo-900 dark:text-indigo-200 mb-1">
                    <Sparkles className="h-4 w-4" />
                    Recommended Resilient Response:
                  </div>
                  <p className="text-indigo-800/90 dark:text-indigo-300 leading-relaxed">
                    {prediction.safeResponse}
                  </p>
                </div>

                {/* Academic Ethical Disclaimer */}
                <div className="mt-4 flex items-start gap-2 text-[11px] text-slate-500 dark:text-slate-400">
                  <Info className="h-4 w-4 shrink-0 text-slate-400 mt-0.5" />
                  <p>
                    {prediction.limitations ||
                      'Classifier provides indicative probabilities based on linguistic patterns; it does not replace human contextual judgement or serve as an automatic accusation.'}
                  </p>
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Resources & Support Helpline */}
        <div className="space-y-6">
          <div className="glass-card p-6">
            <div className="flex items-center gap-2 mb-4 border-b border-slate-100 dark:border-slate-800 pb-3">
              <PhoneCall className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
              <h2 className="font-bold text-base text-slate-900 dark:text-white">User Support Resources</h2>
            </div>
            <div className="space-y-3 text-xs">
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800">
                <p className="font-bold text-slate-900 dark:text-slate-100">Confidential Counseling &amp; Support</p>
                <p className="text-slate-500 mt-0.5">Seek confidential guidance from trusted peers, HR/campus welfare teams, or licensed counselors.</p>
                <p className="mt-1 font-semibold text-indigo-600 dark:text-indigo-400">iCall Helpline: 9152987821</p>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800">
                <p className="font-bold text-slate-900 dark:text-slate-100">National Cybercrime Reporting Portal</p>
                <p className="text-slate-500 mt-0.5">For severe threats, stalking, or unauthorized media publication.</p>
                <p className="mt-1 font-semibold text-rose-600 dark:text-rose-400">Helpline: 1930 / cybercrime.gov.in</p>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800">
                <p className="font-bold text-slate-900 dark:text-slate-100">Tele-MANAS Mental Health Helpline</p>
                <p className="text-slate-500 mt-0.5">24/7 toll-free psychological mental resilience helpline.</p>
                <p className="mt-1 font-semibold text-emerald-600 dark:text-emerald-400">Dial: 14416</p>
              </div>
            </div>
          </div>

          <div className="glass-card p-6">
            <div className="flex items-center gap-2 mb-3 border-b border-slate-100 dark:border-slate-800 pb-2">
              <History className="h-4 w-4 text-indigo-600 dark:text-indigo-400" />
              <h3 className="font-bold text-sm text-slate-900 dark:text-white">Recent Consented Scans</h3>
            </div>
            {history.length === 0 ? (
              <p className="text-xs text-slate-400">No consented scans stored yet.</p>
            ) : (
              <div className="space-y-2.5 max-h-52 overflow-y-auto pr-1">
                {history.slice(0, 6).map((item) => (
                  <div key={item.id || item._id} className="p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-800 dark:text-slate-100">{item.category}</span>
                      <span className="text-[11px] text-slate-400">{(item.confidence * 100).toFixed(0)}%</span>
                    </div>
                    <p className="text-slate-500 line-clamp-1 mt-0.5">"{item.text}"</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default CyberbullyingPage;

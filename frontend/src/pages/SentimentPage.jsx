import React, { useState, useEffect } from 'react';
import {
  MessageSquareHeart,
  Sparkles,
  Smile,
  Meh,
  Frown,
  AlertCircle,
  Lightbulb,
  History,
  ShieldCheck
} from 'lucide-react';
import api from '../services/api';

const SentimentPage = () => {
  const [text, setText] = useState('');
  const [saveConsent, setSaveConsent] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const fetchHistory = async () => {
    try {
      const res = await api.get('/ai/sentiment/history');
      setHistory(Array.isArray(res.data) ? res.data : []);
    } catch (err) {
      console.warn('Could not load sentiment history:', err);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const handleAnalyze = async (e) => {
    e.preventDefault();
    if (!text.trim()) return;

    setLoading(true);
    setError('');
    try {
      const res = await api.post('/ai/sentiment/analyze', {
        text,
        consent_to_store: saveConsent
      });
      setResult(res.data);
      if (saveConsent) {
        await fetchHistory();
      }
    } catch (err) {
      setResult(null);
      setError(
        err.response?.data?.detail ||
          'Sentiment inference service is currently unavailable. Please ensure the backend NLP service is running.'
      );
    } finally {
      setLoading(false);
    }
  };

  const getSentimentIcon = (sentiment) => {
    switch (sentiment?.toLowerCase()) {
      case 'positive':
        return <Smile className="h-6 w-6 text-emerald-500" />;
      case 'negative':
        return <Frown className="h-6 w-6 text-rose-500" />;
      default:
        return <Meh className="h-6 w-6 text-amber-500" />;
    }
  };

  const getSentimentColor = (sentiment) => {
    switch (sentiment?.toLowerCase()) {
      case 'positive':
        return 'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800/40';
      case 'negative':
        return 'bg-rose-50 text-rose-700 border-rose-200 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800/40';
      default:
        return 'bg-amber-50 text-amber-700 border-amber-200 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800/40';
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          AI Sentiment Analysis
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Screen your drafted social media posts, group chat replies, or messages using Natural Language Processing models.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Analysis Form */}
        <div className="glass-card p-6 lg:col-span-2">
          <form onSubmit={handleAnalyze} className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                Input Text or Social Media Message
              </label>
              <textarea
                rows="5"
                required
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder="Type or paste the message you want to evaluate (e.g. 'I am feeling overwhelmed with group project deadlines today')..."
                className="w-full rounded-2xl border border-slate-200 bg-white p-4 text-sm text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-800 dark:bg-slate-900 dark:text-white"
              />
            </div>

            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pt-2">
              <label className="flex items-center gap-2 cursor-pointer text-xs text-slate-600 dark:text-slate-400">
                <input
                  type="checkbox"
                  checked={saveConsent}
                  onChange={(e) => setSaveConsent(e.target.checked)}
                  className="rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
                <ShieldCheck className="h-4 w-4 text-emerald-500" />
                Store voluntarily in my private resilience log
              </label>

              <button
                type="submit"
                disabled={loading || !text.trim()}
                className="flex items-center justify-center gap-2 rounded-xl bg-indigo-600 px-6 py-3 text-xs font-semibold text-white shadow-md shadow-indigo-500/20 hover:bg-indigo-500 disabled:opacity-50 transition"
              >
                {loading ? (
                  <>
                    <Sparkles className="h-4 w-4 animate-spin" /> Analyzing NLP Polarity...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" /> Run Sentiment Inference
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

          {/* Inference Output Card */}
          {result && (
            <div className="mt-8 border-t border-slate-200 dark:border-slate-800 pt-6">
              <h3 className="font-bold text-sm uppercase tracking-wider text-slate-400 mb-4">
                Model Classification Output
              </h3>

              <div className={`p-6 rounded-2xl border ${getSentimentColor(result.sentiment)}`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-3">
                    {getSentimentIcon(result.sentiment)}
                    <div>
                      <h4 className="font-black text-xl capitalize">
                        {result.sentiment} Sentiment
                      </h4>
                      <p className="text-xs opacity-80">
                        Confidence Score: {(result.confidence * 100).toFixed(1)}%
                      </p>
                    </div>
                  </div>
                  <span className="text-xs font-bold uppercase tracking-wider px-3 py-1 rounded-full bg-white/60 dark:bg-slate-900/60 shadow-sm">
                    Verified NLP
                  </span>
                </div>

                <p className="mt-4 text-sm font-medium leading-relaxed">
                  {result.summary}
                </p>

                {result.suggestion && (
                  <div className="mt-4 flex items-start gap-2.5 rounded-xl bg-white/70 dark:bg-slate-900/70 p-3.5 text-xs">
                    <Lightbulb className="h-4 w-4 text-amber-500 shrink-0 mt-0.5" />
                    <div>
                      <span className="font-bold">Resilience Suggestion:</span> {result.suggestion}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>

        {/* Previous Sentiment History */}
        <div className="glass-card p-6 h-fit">
          <div className="flex items-center gap-2 mb-4 border-b border-slate-100 dark:border-slate-800 pb-3">
            <History className="h-5 w-5 text-indigo-600 dark:text-indigo-400" />
            <h2 className="font-bold text-base text-slate-900 dark:text-white">Analysis History</h2>
          </div>

          <div className="space-y-3">
            {history.length === 0 ? (
              <p className="text-xs text-slate-400 py-4 text-center">
                No consented sentiment analyses recorded yet.
              </p>
            ) : (
              history.map((item) => (
                <div
                  key={item.id || item._id}
                  className="p-3.5 rounded-xl border border-slate-100 bg-slate-50/60 dark:border-slate-800 dark:bg-slate-850"
                >
                  <div className="flex items-center justify-between text-[11px] mb-1">
                    <span
                      className={`font-bold capitalize px-2 py-0.5 rounded-full ${
                        item.sentiment === 'positive'
                          ? 'bg-emerald-100 text-emerald-700 dark:bg-emerald-950 dark:text-emerald-300'
                          : item.sentiment === 'negative'
                          ? 'bg-rose-100 text-rose-700 dark:bg-rose-950 dark:text-rose-300'
                          : 'bg-amber-100 text-amber-700 dark:bg-amber-950 dark:text-amber-300'
                      }`}
                    >
                      {item.sentiment} ({(item.confidence * 100).toFixed(0)}%)
                    </span>
                    <span className="text-slate-400">
                      {item.createdAt ? new Date(item.createdAt).toLocaleString() : item.date || ''}
                    </span>
                  </div>
                  <p className="text-xs text-slate-700 dark:text-slate-300 line-clamp-2">
                    "{item.text}"
                  </p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
};

export default SentimentPage;

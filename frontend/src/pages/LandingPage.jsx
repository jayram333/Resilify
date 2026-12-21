import React from 'react';
import { Link } from 'react-router-dom';
import {
  Sparkles,
  ShieldAlert,
  Clock,
  HeartHandshake,
  Activity,
  ArrowRight,
  CheckCircle2,
  Lock,
  Smile,
  BarChart,
  Bot
} from 'lucide-react';

const LandingPage = () => {
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 text-slate-900 dark:text-slate-100 selection:bg-indigo-500 selection:text-white">
      {/* Navigation */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/80 dark:border-slate-800/80 dark:bg-slate-900/80 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center text-white shadow-md shadow-indigo-500/20">
              <Sparkles className="h-5 w-5" />
            </div>
            <div>
              <span className="font-extrabold text-xl tracking-tight text-slate-900 dark:text-white">Resilify</span>
              <span className="hidden sm:inline-block ml-2 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider rounded-md bg-indigo-50 text-indigo-700 dark:bg-indigo-950 dark:text-indigo-300">
                AI Resilience
              </span>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <Link
              to="/admin/login"
              className="text-xs sm:text-sm font-medium text-slate-500 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 transition"
            >
              Admin Login
            </Link>
            <Link
              to="/login"
              className="text-sm font-semibold text-slate-700 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400 transition"
            >
              Sign In
            </Link>
            <Link
              to="/register"
              className="rounded-xl bg-indigo-600 px-4 py-2 text-sm font-semibold text-white shadow-sm shadow-indigo-500/30 hover:bg-indigo-500 transition"
            >
              Get Started Free
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden pt-16 pb-24 lg:pt-24 lg:pb-32">
        <div className="mx-auto max-w-7xl px-6 lg:px-8 text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-indigo-200/80 bg-indigo-50/60 px-4 py-1.5 text-xs font-semibold text-indigo-700 dark:border-indigo-900/50 dark:bg-indigo-950/50 dark:text-indigo-300 mb-8 backdrop-blur-sm">
            <Sparkles className="h-4 w-4 text-indigo-500 animate-spin" />
            AI-Driven Digital Wellbeing &amp; Resilience Platform
          </div>

          <h1 className="mx-auto max-w-4xl text-4xl sm:text-6xl font-black tracking-tight text-slate-900 dark:text-white leading-[1.15]">
            Empowering Users Against <br className="hidden sm:inline" />
            <span className="gradient-text">Digital Burnout &amp; Toxic Media</span>
          </h1>

          <p className="mx-auto mt-6 max-w-2xl text-lg text-slate-600 dark:text-slate-300">
            A comprehensive, transparent AI assistant built to help everyday users, professionals, and students monitor screen habits, detect harmful online interactions with machine learning, and cultivate proactive mental resilience.
          </p>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Link
              to="/register"
              className="flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-3.5 text-base font-semibold text-white shadow-lg shadow-indigo-500/25 hover:bg-indigo-500 transition"
            >
              Start User Assessment <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to="/login"
              className="flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-6 py-3.5 text-base font-semibold text-slate-800 shadow-sm hover:bg-slate-50 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800 transition"
            >
              Explore Live Demo
            </Link>
          </div>

          {/* Quick Metrics Bar */}
          <div className="mt-16 grid grid-cols-2 gap-4 sm:grid-cols-4 max-w-4xl mx-auto">
            <div className="glass-card p-4 text-center">
              <p className="text-2xl font-black text-indigo-600 dark:text-indigo-400">94.8%</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Cyberbullying ML F1</p>
            </div>
            <div className="glass-card p-4 text-center">
              <p className="text-2xl font-black text-emerald-600 dark:text-emerald-400">100%</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Transparent Scoring</p>
            </div>
            <div className="glass-card p-4 text-center">
              <p className="text-2xl font-black text-purple-600 dark:text-purple-400">Zero</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Invasive Tracking</p>
            </div>
            <div className="glass-card p-4 text-center">
              <p className="text-2xl font-black text-pink-600 dark:text-pink-400">24/7</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">Wellness Guidance</p>
            </div>
          </div>
        </div>
      </section>

      {/* Feature Grid */}
      <section className="py-20 bg-slate-100/60 dark:bg-slate-900/40 border-y border-slate-200/80 dark:border-slate-800/80">
        <div className="mx-auto max-w-7xl px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-16">
            <h2 className="text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
              Scientific, Ethical AI for Digital Wellbeing
            </h2>
            <p className="mt-4 text-sm text-slate-600 dark:text-slate-400">
              Unlike invasive surveillance software, Resilify puts user privacy first with voluntary analytics, explainable AI, and actionable interventions.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="glass-card p-8 transition-transform hover:-translate-y-1">
              <div className="h-12 w-12 rounded-2xl bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center mb-6">
                <Clock className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Digital Usage Analytics</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Log screen-time, categorize application platforms, and receive algorithmic alerts when consumption crosses safe thresholds.
              </p>
            </div>

            <div className="glass-card p-8 transition-transform hover:-translate-y-1">
              <div className="h-12 w-12 rounded-2xl bg-rose-500/10 text-rose-600 dark:text-rose-400 flex items-center justify-center mb-6">
                <ShieldAlert className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Cyberbullying Shield</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Trained NLP classification models detect toxicity, harassment, insults, threats, and hate speech with confidence scores and safety recommendations.
              </p>
            </div>

            <div className="glass-card p-8 transition-transform hover:-translate-y-1">
              <div className="h-12 w-12 rounded-2xl bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 flex items-center justify-center mb-6">
                <Activity className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Wellbeing Score (0–100)</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                A transparent, non-diagnostic weighted index calculating habit balance, goal compliance, breaks, and self-reported emotional valence.
              </p>
            </div>

            <div className="glass-card p-8 transition-transform hover:-translate-y-1">
              <div className="h-12 w-12 rounded-2xl bg-amber-500/10 text-amber-600 dark:text-amber-400 flex items-center justify-center mb-6">
                <Smile className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Sentiment Intelligence</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Evaluate post drafts, group chats, or comments for positive, neutral, or negative affective polarity to encourage constructive online habits.
              </p>
            </div>

            <div className="glass-card p-8 transition-transform hover:-translate-y-1">
              <div className="h-12 w-12 rounded-2xl bg-purple-500/10 text-purple-600 dark:text-purple-400 flex items-center justify-center mb-6">
                <Bot className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Resilience Chat Assistant</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                An interactive conversational agent providing cognitive reframing, digital detox guidelines, conflict de-escalation tips, and healthy digital balance tactics.
              </p>
            </div>

            <div className="glass-card p-8 transition-transform hover:-translate-y-1">
              <div className="h-12 w-12 rounded-2xl bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 flex items-center justify-center mb-6">
                <BarChart className="h-6 w-6" />
              </div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Reports & PDF Export</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">
                Export rich weekly and monthly wellness summaries with Recharts visualizations, platform breakdowns, and trend trajectories.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200/80 dark:border-slate-800/80 py-12 text-center text-xs text-slate-500 dark:text-slate-400">
        <p className="font-semibold text-slate-700 dark:text-slate-300">
          AI-Powered Digital Wellbeing and Social Media Resilience Assistant
        </p>
        <p className="mt-1">
          Built with FastAPI, React, Vite, MongoDB &amp; Scikit-Learn
        </p>
      </footer>
    </div>
  );
};

export default LandingPage;

import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import {
  ShieldCheck,
  Lock,
  Trash2,
  AlertTriangle,
  CheckCircle2,
  EyeOff,
  Database,
  Key
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import api from '../services/api';

const PrivacyPage = () => {
  const { logout, isAdmin } = useAuth();
  const navigate = useNavigate();

  const [toggles, setToggles] = useState({
    storeUsageHistory: true,
    anonymousModelContribution: true,
    recommendationCaching: true,
  });

  const [deleting, setDeleting] = useState(false);
  const [deleteConfirm, setDeleteConfirm] = useState(false);
  const [deleteError, setDeleteError] = useState('');
  const [savedAlert, setSavedAlert] = useState(false);

  useEffect(() => {
    api
      .get('/auth/privacy')
      .then((res) => {
        if (res?.data) {
          setToggles({
            storeUsageHistory: !!res.data.storeUsageHistory,
            anonymousModelContribution: !!res.data.anonymousModelContribution,
            recommendationCaching: !!res.data.recommendationCaching,
          });
        }
      })
      .catch(() => {
        // Keep safe defaults
      });
  }, []);

  const handleToggle = async (key) => {
    const next = { ...toggles, [key]: !toggles[key] };
    setToggles(next);
    try {
      await api.put('/auth/privacy', next);
      setSavedAlert(true);
      setTimeout(() => setSavedAlert(false), 3000);
    } catch (err) {
      setToggles(toggles);
      setDeleteError(err.response?.data?.detail || 'Could not save privacy preferences.');
    }
  };

  const handleDeleteAllData = async () => {
    if (isAdmin) {
      setDeleteError('Fixed administrator account is permanently protected from deletion.');
      return;
    }
    if (!deleteConfirm) {
      setDeleteConfirm(true);
      return;
    }

    setDeleting(true);
    setDeleteError('');
    try {
      await api.delete('/auth/delete-account');
      logout();
      navigate('/login?deleted=true');
    } catch (err) {
      setDeleting(false);
      setDeleteConfirm(false);
      setDeleteError(err.response?.data?.detail || 'Could not delete account.');
    }
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          Privacy Architecture & User Consent Controls
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Complete transparency over how your data is handled. Resilify enforces zero invasive device surveillance.
        </p>
      </div>

      {savedAlert && (
        <div className="flex items-center gap-3 rounded-xl bg-emerald-50 p-4 text-xs text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-900/40">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>Privacy preferences updated and saved.</span>
        </div>
      )}

      {/* Core Privacy Guarantees */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="glass-card p-5">
          <div className="h-9 w-9 rounded-xl bg-indigo-50 dark:bg-indigo-950/50 text-indigo-600 dark:text-indigo-400 flex items-center justify-center mb-3">
            <EyeOff className="h-5 w-5" />
          </div>
          <h4 className="font-bold text-sm text-slate-900 dark:text-white">No Passive Tracking</h4>
          <p className="mt-1 text-xs text-slate-500 leading-relaxed">
            We never install device keyloggers, background screen recorders, or private account trackers.
          </p>
        </div>

        <div className="glass-card p-5">
          <div className="h-9 w-9 rounded-xl bg-purple-50 dark:bg-purple-950/50 text-purple-600 dark:text-purple-400 flex items-center justify-center mb-3">
            <Lock className="h-5 w-5" />
          </div>
          <h4 className="font-bold text-sm text-slate-900 dark:text-white">Data Isolation</h4>
          <p className="mt-1 text-xs text-slate-500 leading-relaxed">
            Your records are isolated via role-based access control. Administrators cannot read user message drafts.
          </p>
        </div>

        <div className="glass-card p-5">
          <div className="h-9 w-9 rounded-xl bg-emerald-50 dark:bg-emerald-950/50 text-emerald-600 dark:text-emerald-400 flex items-center justify-center mb-3">
            <Database className="h-5 w-5" />
          </div>
          <h4 className="font-bold text-sm text-slate-900 dark:text-white">Right to Erasure</h4>
          <p className="mt-1 text-xs text-slate-500 leading-relaxed">
            You maintain full ownership of your data and can permanently purge your entire profile with one click.
          </p>
        </div>
      </div>

      {/* Consent Toggles */}
      <div className="glass-card p-6">
        <h3 className="font-bold text-base text-slate-900 dark:text-white mb-4">
          Voluntary Data Participation Settings
        </h3>

        <div className="space-y-4 text-xs">
          <div className="flex items-center justify-between p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-850">
            <div>
              <p className="font-bold text-slate-800 dark:text-slate-200">
                Store Voluntarily Logged Screen-Time
              </p>
              <p className="text-slate-400 mt-0.5">
                Allows the system to calculate weekly and monthly wellbeing score progress.
              </p>
            </div>
            <button
              onClick={() => handleToggle('storeUsageHistory')}
              className={`h-6 w-11 rounded-full transition-colors relative ${
                toggles.storeUsageHistory ? 'bg-indigo-600' : 'bg-slate-300 dark:bg-slate-700'
              }`}
            >
              <span
                className={`h-4 w-4 rounded-full bg-white block transition-transform absolute top-1 ${
                  toggles.storeUsageHistory ? 'translate-x-6' : 'translate-x-1'
                }`}
              />
            </button>
          </div>

          <div className="flex items-center justify-between p-3.5 rounded-xl border border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-850">
            <div>
              <p className="font-bold text-slate-800 dark:text-slate-200">
                Personalized Recommendation Memory
              </p>
              <p className="text-slate-400 mt-0.5">
                Permits the recommendation engine to remember completed wellbeing focus steps.
              </p>
            </div>
            <button
              onClick={() => handleToggle('recommendationCaching')}
              className={`h-6 w-11 rounded-full transition-colors relative ${
                toggles.recommendationCaching ? 'bg-indigo-600' : 'bg-slate-300 dark:bg-slate-700'
              }`}
            >
              <span
                className={`h-4 w-4 rounded-full bg-white block transition-transform absolute top-1 ${
                  toggles.recommendationCaching ? 'translate-x-6' : 'translate-x-1'
                }`}
              />
            </button>
          </div>
        </div>
      </div>

      {/* Danger Zone: Account Deletion */}
      <div className="glass-card p-6 border-rose-200 dark:border-rose-900/50">
        <h3 className="font-bold text-base text-rose-600 dark:text-rose-400 flex items-center gap-2">
          <AlertTriangle className="h-5 w-5" /> Data Deletion & Account Purge
        </h3>
        <p className="mt-2 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
          Permanently delete your user profile, all logged screen-time sessions, sentiment analysis records, and wellbeing score history. This action cannot be reversed.
        </p>

        {deleteError && (
          <div className="mt-3 rounded-xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900/40 p-3 text-xs text-rose-700 dark:text-rose-300">
            {deleteError}
          </div>
        )}

        <div className="mt-4">
          <button
            onClick={handleDeleteAllData}
            disabled={deleting || isAdmin}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-xl text-xs font-semibold text-white transition disabled:opacity-50 ${
              deleteConfirm
                ? 'bg-rose-700 hover:bg-rose-800 shadow-md shadow-rose-600/30'
                : 'bg-rose-600 hover:bg-rose-500'
            }`}
          >
            <Trash2 className="h-4 w-4" />
            {isAdmin
              ? 'Protected Administrator Account (Cannot Be Deleted)'
              : deleting
              ? 'Purging Records...'
              : deleteConfirm
              ? 'Are you certain? Click again to permanently delete'
              : 'Delete My Account & All Associated Records'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default PrivacyPage;

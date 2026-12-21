import React, { useState, useEffect } from 'react';
import { useAuth } from '../context/AuthContext';
import { User, Mail, MapPin, Save, CheckCircle2, Target, AlertCircle } from 'lucide-react';
import api from '../services/api';
import PasswordInput from '../components/PasswordInput';

const ProfilePage = () => {
  const { user, updateUser, isAdmin } = useAuth();
  const [name, setName] = useState(user?.name || '');
  const [locationValue, setLocationValue] = useState(user?.location || '');
  const [dailyGoalHours, setDailyGoalHours] = useState(user?.dailyGoalHours || 4);

  useEffect(() => {
    setName(user?.name || '');
    setLocationValue(user?.location || '');
    setDailyGoalHours(user?.dailyGoalHours || 4);
  }, [user]);
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [saving, setSaving] = useState(false);
  const [success, setSuccess] = useState(false);
  const [error, setError] = useState('');

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSuccess(false);
    setError('');

    if (password.trim() && password !== confirmPassword) {
      setError('New password and confirm password do not match.');
      setSaving(false);
      return;
    }

    try {
      const payload = {
        name,
        location: locationValue,
        dailyGoalHours: Number(dailyGoalHours),
      };
      if (password.trim()) {
        payload.password = password;
      }
      const res = await api.put('/auth/profile', payload);
      updateUser(res.data);
      setSuccess(true);
      setPassword('');
      setConfirmPassword('');
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save profile changes.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-8 max-w-4xl mx-auto">
      <div>
        <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900 dark:text-white">
          User Profile &amp; Resilience Goals
        </h1>
        <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
          Manage your account details, location, and personalized daily screen-time targets.
        </p>
      </div>

      <div className="glass-card p-8">
        {isAdmin && (
          <div className="mb-6 flex items-center gap-3 rounded-xl bg-amber-50 p-4 text-sm text-amber-800 dark:bg-amber-950/40 dark:text-amber-300 border border-amber-200 dark:border-amber-900/40">
            <AlertCircle className="h-5 w-5 shrink-0" />
            <p>
              Administrator identity, name, email, role, and password are fixed via backend environment configuration and cannot be modified through web forms.
            </p>
          </div>
        )}

        {success && (
          <div className="mb-6 flex items-center gap-3 rounded-xl bg-emerald-50 p-4 text-sm text-emerald-800 dark:bg-emerald-950/40 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-900/40">
            <CheckCircle2 className="h-5 w-5 shrink-0" />
            <p>Profile information and screen-time targets updated successfully!</p>
          </div>
        )}

        {error && (
          <div className="mb-6 flex items-center gap-3 rounded-xl bg-rose-50 p-4 text-sm text-rose-700 dark:bg-rose-950/40 dark:text-rose-300 border border-rose-200 dark:border-rose-900/40">
            <AlertCircle className="h-5 w-5 shrink-0" />
            <p>{error}</p>
          </div>
        )}

        <form onSubmit={handleSave} className="space-y-6 text-sm">
          {/* Personal Info */}
          <div>
            <h3 className="font-bold text-base text-slate-900 dark:text-white mb-4">
              Account Identity
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Full Name
                </label>
                <div className="relative">
                  <User className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                  <input
                    type="text"
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-white"
                  />
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Email Address (Read-Only)
                </label>
                <div className="relative">
                  <Mail className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                  <input
                    type="email"
                    disabled
                    value={user?.email || ''}
                    className="w-full rounded-xl border border-slate-200 bg-slate-100 py-2.5 pl-10 pr-4 text-xs text-slate-500 dark:border-slate-800 dark:bg-slate-800 dark:text-slate-400 cursor-not-allowed"
                  />
                </div>
              </div>

              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Location
                </label>
                <div className="relative">
                  <MapPin className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                  <input
                    type="text"
                    value={locationValue}
                    onChange={(e) => setLocationValue(e.target.value)}
                    placeholder="Enter your city or location"
                    className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-white"
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Wellbeing Goals */}
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800">
            <h3 className="font-bold text-base text-slate-900 dark:text-white mb-4">
              Screen-Time &amp; Digital Wellbeing Goals
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="md:col-span-2">
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Daily Max Screen-Time Goal (Hours)
                </label>
                <div className="relative max-w-xs">
                  <Target className="absolute left-3 top-3 h-4 w-4 text-slate-400" />
                  <input
                    type="number"
                    min="1"
                    max="16"
                    step="0.5"
                    value={dailyGoalHours}
                    onChange={(e) => setDailyGoalHours(e.target.value)}
                    className="w-full rounded-xl border border-slate-200 bg-white py-2.5 pl-10 pr-4 text-xs text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-800 dark:bg-slate-900 dark:text-white"
                  />
                </div>
                <p className="mt-1 text-[11px] text-slate-400">
                  Used by the scoring formula to reward self-regulation.
                </p>
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  New Password (Leave blank to keep unchanged)
                </label>
                <PasswordInput
                  name="password"
                  compact
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  autoComplete="new-password"
                  placeholder="Min. 8 chars with symbol & digit"
                />
              </div>

              <div>
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1.5">
                  Confirm New Password
                </label>
                <PasswordInput
                  name="confirmPassword"
                  compact
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  autoComplete="new-password"
                  placeholder="Re-enter new password"
                />
              </div>
            </div>
          </div>

          {!isAdmin && (
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="flex items-center gap-2 rounded-xl bg-indigo-600 px-6 py-2.5 text-xs font-semibold text-white shadow-md shadow-indigo-500/25 hover:bg-indigo-500 transition disabled:opacity-50"
            >
              <Save className="h-4 w-4" />
              {saving ? 'Saving Changes...' : 'Save Profile Settings'}
            </button>
          </div>
          )}
        </form>
      </div>
    </div>
  );
};

export default ProfilePage;

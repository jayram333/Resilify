import React, { useState, useEffect } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Sparkles, Mail, AlertCircle, ArrowRight, ShieldCheck, GraduationCap } from 'lucide-react';
import PasswordInput from '../components/PasswordInput';

const LoginPage = ({ defaultMode = 'user' }) => {
  const location = useLocation();
  const resolveInitialMode = () => {
    const params = new URLSearchParams(location.search);
    if (location.pathname === '/admin/login' || params.get('role') === 'admin') {
      return 'admin';
    }
    if (params.get('role') === 'user' || params.get('role') === 'student') {
      return 'user';
    }
    return defaultMode === 'admin' ? 'admin' : 'user';
  };

  const [loginMode, setLoginMode] = useState(resolveInitialMode);
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const { login, logout } = useAuth();
  const navigate = useNavigate();
  const sessionExpired = new URLSearchParams(location.search).get('expired') === 'true';

  useEffect(() => {
    setLoginMode(resolveInitialMode());
    setError('');
  }, [defaultMode, location.pathname, location.search]);

  const switchMode = (mode) => {
    setLoginMode(mode);
    setError('');
    setEmail('');
    setPassword('');
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);

    try {
      const user = await login(email, password);
      if (loginMode === 'admin' && user.role !== 'admin') {
        logout();
        setError('This account does not have administrator privileges. Please switch to User Login.');
        return;
      }
      if (user.role === 'admin') {
        navigate('/admin');
      } else {
        navigate('/dashboard');
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Invalid email or password. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const isAdminMode = loginMode === 'admin';

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 px-4 py-12 transition-colors">
      <div className="w-full max-w-md">
        {/* Brand Header */}
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex items-center gap-2.5">
            <div className="h-11 w-11 rounded-2xl bg-indigo-600 flex items-center justify-center text-white shadow-lg shadow-indigo-500/25">
              <Sparkles className="h-6 w-6" />
            </div>
            <span className="font-extrabold text-2xl tracking-tight text-slate-900 dark:text-white">
              Resilify
            </span>
          </Link>
          <h2 className="mt-4 text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            {isAdminMode ? 'Administrator Portal' : 'Welcome back'}
          </h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            {isAdminMode
              ? 'Sign in with the authorized administrator account'
              : 'Sign in to track your wellbeing and resilience metrics'}
          </p>
        </div>

        {/* Login Card */}
        <div className="glass-card p-8">
          {/* Role Mode Selector */}
          <div
            role="tablist"
            aria-label="Login Portal Mode"
            className="grid grid-cols-2 gap-1.5 rounded-xl bg-slate-100 p-1 mb-6 dark:bg-slate-800/80"
          >
            <button
              type="button"
              role="tab"
              aria-selected={!isAdminMode}
              onClick={() => switchMode('user')}
              className={`flex items-center justify-center gap-1.5 rounded-lg py-2 px-3 text-xs font-semibold transition ${
                !isAdminMode
                  ? 'bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-400'
                  : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
              }`}
            >
              <GraduationCap className="h-4 w-4" />
              User Login
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={isAdminMode}
              onClick={() => switchMode('admin')}
              className={`flex items-center justify-center gap-1.5 rounded-lg py-2 px-3 text-xs font-semibold transition ${
                isAdminMode
                  ? 'bg-white text-indigo-600 shadow-sm dark:bg-slate-900 dark:text-indigo-400'
                  : 'text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-slate-200'
              }`}
            >
              <ShieldCheck className="h-4 w-4" />
              Admin Login
            </button>
          </div>

          {isAdminMode && (
            <div className="mb-5 flex items-start gap-2.5 rounded-xl bg-indigo-50/80 p-3.5 text-xs text-indigo-800 dark:bg-indigo-950/40 dark:text-indigo-300 border border-indigo-200/80 dark:border-indigo-900/40">
              <ShieldCheck className="h-4 w-4 shrink-0 mt-0.5" />
              <p>
                Access is restricted to the single server-configured administrator verified by the backend.
              </p>
            </div>
          )}

          {sessionExpired && !error && (
            <div className="mb-6 flex items-center gap-3 rounded-xl bg-amber-50 p-4 text-sm text-amber-800 dark:bg-amber-950/40 dark:text-amber-300 border border-amber-200 dark:border-amber-900/40">
              <AlertCircle className="h-5 w-5 shrink-0" />
              <p>Your session has expired. Please sign in again.</p>
            </div>
          )}

          {error && (
            <div className="mb-6 flex items-center gap-3 rounded-xl bg-rose-50 p-4 text-sm text-rose-700 dark:bg-rose-950/40 dark:text-rose-300 border border-rose-200 dark:border-rose-900/40">
              <AlertCircle className="h-5 w-5 shrink-0" />
              <p>{error}</p>
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-5">
            <div>
              <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                {isAdminMode ? 'Administrator Email Address' : 'Email Address'}
              </label>
              <div className="relative">
                <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3 text-slate-400">
                  <Mail className="h-5 w-5" />
                </div>
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder={isAdminMode ? 'admin@example.com' : 'name@example.com'}
                  autoComplete="email"
                  className="block w-full rounded-xl border border-slate-200 bg-white py-3 pl-10 pr-4 text-sm text-slate-900 placeholder-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20 dark:border-slate-800 dark:bg-slate-900 dark:text-white"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-2">
                <label className="block text-xs font-semibold text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                  Password
                </label>
                {!isAdminMode && (
                  <Link
                    to="/forgot-password"
                    className="text-xs font-medium text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
                  >
                    Forgot password?
                  </Link>
                )}
              </div>
              <PasswordInput
                name="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
                placeholder="••••••••••••"
              />
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-indigo-600 py-3.5 px-4 text-sm font-semibold text-white shadow-md shadow-indigo-500/25 hover:bg-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:ring-offset-2 disabled:opacity-50 transition"
            >
              {loading ? (
                <div className="h-5 w-5 animate-spin rounded-full border-2 border-white border-t-transparent" />
              ) : (
                <>
                  {isAdminMode ? 'Sign In as Administrator' : 'Sign In'} <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>
        </div>

        <p className="mt-8 text-center text-sm text-slate-500 dark:text-slate-400">
          {isAdminMode ? (
            <>
              Need user access?{' '}
              <button
                type="button"
                onClick={() => switchMode('user')}
                className="font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
              >
                Switch to User Login
              </button>
            </>
          ) : (
            <>
              Don't have an account yet?{' '}
              <Link
                to="/register"
                className="font-semibold text-indigo-600 hover:text-indigo-500 dark:text-indigo-400"
              >
                Create user profile
              </Link>
            </>
          )}
        </p>
      </div>
    </div>
  );
};

export default LoginPage;

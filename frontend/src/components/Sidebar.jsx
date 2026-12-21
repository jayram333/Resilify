import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  LayoutDashboard,
  Clock,
  MessageSquareHeart,
  ShieldAlert,
  Award,
  Lightbulb,
  BarChart3,
  Bot,
  User,
  ShieldCheck,
  Sparkles,
  LogOut,
  SlidersHorizontal,
} from 'lucide-react';

const Sidebar = () => {
  const { user, isAdmin, logout } = useAuth();

  const userNav = [
    { name: 'Dashboard', path: '/dashboard', icon: LayoutDashboard },
    { name: 'Usage Tracker', path: '/usage', icon: Clock },
    { name: 'Sentiment Analysis', path: '/sentiment', icon: MessageSquareHeart },
    { name: 'Cyberbullying Shield', path: '/cyberbullying', icon: ShieldAlert },
    { name: 'Wellbeing Score', path: '/wellbeing', icon: Award },
    { name: 'AI Recommendations', path: '/recommendations', icon: Lightbulb },
    { name: 'Analytics & Reports', path: '/analytics', icon: BarChart3 },
    { name: 'Wellness Assistant', path: '/assistant', icon: Bot },
  ];

  const secondaryNav = [
    { name: 'Profile', path: '/profile', icon: User },
    { name: 'Privacy Settings', path: '/privacy', icon: ShieldCheck },
  ];

  const adminNav = [
    { name: 'Admin Dashboard', path: '/admin', icon: SlidersHorizontal },
  ];

  return (
    <aside className="hidden md:flex flex-col w-64 border-r border-slate-200/80 bg-white/80 dark:border-slate-800/80 dark:bg-slate-900/90 backdrop-blur-md transition-colors min-h-screen">
      {/* Brand Header */}
      <div className="flex items-center gap-3 h-16 px-6 border-b border-slate-200/80 dark:border-slate-800/80">
        <div className="h-10 w-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-indigo-700 to-purple-600 flex items-center justify-center text-white shadow-md shadow-indigo-500/25">
          <Sparkles className="h-5 w-5" />
        </div>
        <div>
          <h1 className="font-extrabold text-lg tracking-tight text-slate-900 dark:text-white">Resilify AI</h1>
          <p className="text-[10px] uppercase font-bold tracking-wider text-indigo-600 dark:text-indigo-400">Digital Wellbeing</p>
        </div>
      </div>

      {/* Navigation Links */}
      <div className="flex-1 overflow-y-auto px-4 py-5 space-y-6">
        <div>
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
            User Resilience
          </p>
          <nav className="mt-2 space-y-1">
            {userNav.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-indigo-600 text-white shadow-sm shadow-indigo-500/30 font-semibold'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/60 dark:hover:text-slate-200'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.name}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>

        {isAdmin && (
          <div>
            <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-purple-500 dark:text-purple-400">
              Administration
            </p>
            <nav className="mt-2 space-y-1">
              {adminNav.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    className={({ isActive }) =>
                      `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                        isActive
                          ? 'bg-purple-600 text-white shadow-sm shadow-purple-500/30 font-semibold'
                          : 'text-purple-700 dark:text-purple-300 hover:bg-purple-50 dark:hover:bg-purple-950/40'
                      }`
                    }
                  >
                    <Icon className="h-4 w-4 shrink-0" />
                    <span>{item.name}</span>
                  </NavLink>
                );
              })}
            </nav>
          </div>
        )}

        <div>
          <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
            Account & Security
          </p>
          <nav className="mt-2 space-y-1">
            {secondaryNav.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.path}
                  to={item.path}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                      isActive
                        ? 'bg-indigo-600 text-white shadow-sm font-semibold'
                        : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800/60 dark:hover:text-slate-200'
                    }`
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{item.name}</span>
                </NavLink>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Footer Profile Mini-card */}
      <div className="p-4 border-t border-slate-200/80 dark:border-slate-800/80">
        <div className="p-3 rounded-2xl bg-slate-50 dark:bg-slate-800/50 border border-slate-100 dark:border-slate-800">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <div className="h-8 w-8 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 flex items-center justify-center font-bold text-xs">
                {user?.name?.[0]?.toUpperCase() || 'U'}
              </div>
              <div className="overflow-hidden">
                <p className="text-xs font-semibold text-slate-800 dark:text-slate-200 truncate">{user?.name || 'User'}</p>
                <p className="text-[10px] text-slate-400 capitalize">{user?.role === 'admin' ? 'admin' : 'user'}</p>
              </div>
            </div>
            <button
              onClick={logout}
              title="Logout"
              className="text-slate-400 hover:text-rose-600 dark:hover:text-rose-400 p-1 rounded-lg"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>
    </aside>
  );
};

export default Sidebar;

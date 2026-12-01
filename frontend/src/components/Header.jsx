import React from 'react';
import { Sparkles, Bot } from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export default function Header({ onOpenChat, currentTitle, currentSubtitle, currentStatus }) {
  const { profile, user, logout } = useAuth();
  const userName = profile?.full_name || user?.full_name || (user?.email ? user.email.split('@')[0] : 'Student');

  return (
    <header className="h-20 bg-white/80 backdrop-blur-md border-b border-slate-100 px-8 flex items-center justify-between sticky top-0 z-20 select-none">
      {/* Left Title Area with Module Header & Live badge */}
      <div>
        <div className="flex items-center gap-2.5">
          <h2 className="text-base font-extrabold text-slate-900 tracking-tight">
            {currentTitle || '1. Student Profile & Resume Management'}
          </h2>
          <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-600 border border-emerald-200">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
            {currentStatus || 'Live'}
          </span>
        </div>
        <p className="text-xs text-slate-400 mt-0.5">
          {currentSubtitle || 'Configure your academic background, target role, and manage resume versions'}
        </p>
      </div>

      {/* Right Actions: AI Engine Ready pill, Ask AI Mentor button, User info & Sign Out */}
      <div className="flex items-center gap-3">
        {/* AI Engine Ready status indicator */}
        <div className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold text-slate-700 bg-slate-50 border border-slate-200">
          <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
          <span>AI Engine Ready</span>
        </div>

        {/* Ask AI Mentor button */}
        <button
          onClick={onOpenChat}
          className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-700 text-white shadow-md shadow-indigo-100 transition transform hover:-translate-y-0.5"
        >
          <Bot className="w-4 h-4" />
          <span>Ask AI Mentor</span>
        </button>

        {/* User Info Avatar & Sign Out */}
        <div className="flex items-center gap-3 pl-2 border-l border-slate-200">
          <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-indigo-500 to-purple-600 text-white font-bold text-xs flex items-center justify-center shadow-xs">
            {userName.charAt(0).toUpperCase()}
          </div>
          <div className="text-left hidden md:block">
            <p className="text-xs font-bold text-slate-900 leading-tight">{userName}</p>
            <p className="text-[10px] text-slate-400">Intern</p>
          </div>
          <button
            onClick={logout}
            className="text-xs font-semibold text-slate-400 hover:text-rose-600 transition ml-1"
          >
            Sign Out
          </button>
        </div>
      </div>
    </header>
  );
}

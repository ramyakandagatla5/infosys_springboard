import React from 'react';
import { 
  LayoutDashboard, 
  UserCheck, 
  FileText, 
  Briefcase, 
  Target, 
  TrendingUp, 
  FileEdit, 
  Mic, 
  Bot,
  Zap
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

export const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, tag: 'MOD - 00', color: 'text-indigo-600' },
  { id: 'profile', label: 'Profile & Resumes', icon: UserCheck, tag: 'MOD - 01', color: 'text-blue-600' },
  { id: 'parser', label: 'Resume Parser', icon: FileText, tag: 'MOD - 02', color: 'text-purple-600' },
  { id: 'internships', label: 'Internship Opportunities', icon: Briefcase, tag: 'MOD - 03', color: 'text-sky-600' },
  { id: 'matching', label: 'Job Matching', icon: Target, tag: 'MOD - 04', color: 'text-rose-600' },
  { id: 'skillgap', label: 'Skill Gap Analysis', icon: TrendingUp, tag: 'MOD - 05', color: 'text-amber-600' },
  { id: 'resumebuilder', label: 'Resume & CV Builder', icon: FileEdit, tag: 'MOD - 06', color: 'text-pink-600' },
  { id: 'interview', label: 'Interview Prep', icon: Mic, tag: 'MOD - 07', color: 'text-emerald-600' },
  { id: 'companion', label: 'AI Career Companion', icon: Bot, tag: 'MOD - 08', color: 'text-violet-600' },
];

export default function Sidebar({ activeTab, setActiveTab }) {
  const { profile, user } = useAuth();
  const userName = profile?.full_name || user?.full_name || user?.email?.split('@')[0] || 'Student';

  return (
    <aside className="w-64 bg-white border-r border-slate-100 flex flex-col h-screen sticky top-0 z-30 select-none shadow-[2px_0_12px_rgba(0,0,0,0.02)]">
      {/* Brand Header */}
      <div className="p-5 pb-4">
        <div className="flex items-center gap-2.5 mb-2">
          <div className="w-8 h-8 rounded-xl bg-gradient-to-tr from-indigo-500 via-indigo-600 to-purple-600 flex items-center justify-center text-white shadow-md shadow-indigo-200">
            <Zap className="w-4 h-4 fill-white" />
          </div>
          <div className="flex items-center gap-1.5">
            <h1 className="font-extrabold text-sm tracking-tight text-slate-900">Career Companion</h1>
            <span className="w-6 h-4 rounded-full bg-indigo-600 inline-block opacity-90"></span>
          </div>
        </div>

        {/* Subtitle pill */}
        <div className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-600 border border-emerald-100 mt-0.5">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500"></span>
          <span>Internship Matching & Interview Prep</span>
        </div>
      </div>

      {/* Navigation Links (Module 0 to Module 8) */}
      <nav className="flex-1 overflow-y-auto px-3 py-2 space-y-1.5 custom-scrollbar">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => setActiveTab(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-xl text-xs font-semibold transition-all group ${
                isActive
                  ? 'bg-indigo-50/90 text-indigo-700 shadow-xs border border-indigo-200/70'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50 border border-transparent'
              }`}
            >
              <div className="flex items-center gap-2.5 min-w-0">
                <div className={`w-6 h-6 rounded-lg flex items-center justify-center transition-colors ${
                  isActive ? 'bg-indigo-600 text-white shadow-xs' : 'bg-slate-100 text-slate-500 group-hover:bg-slate-200'
                }`}>
                  <Icon className="w-3.5 h-3.5" />
                </div>
                <span className="truncate">{item.label}</span>
              </div>

              {/* Module Tag pill on the right (MOD - 00 to MOD - 08) */}
              <span className={`text-[9px] font-mono font-bold px-2 py-0.5 rounded-md flex-shrink-0 transition-colors ${
                isActive 
                  ? 'bg-indigo-600 text-white' 
                  : 'bg-slate-100 text-slate-500 group-hover:bg-slate-200'
              }`}>
                {item.tag}
              </span>
            </button>
          );
        })}
      </nav>

      {/* User Footer Profile */}
      <div className="p-3 border-t border-slate-100 bg-slate-50/40">
        <div className="flex items-center justify-between p-2 rounded-xl bg-white border border-slate-100 shadow-xs">
          <div className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-indigo-500 to-purple-600 text-white font-bold text-xs flex items-center justify-center flex-shrink-0 shadow-xs">
              {userName.charAt(0).toUpperCase()}
            </div>
            <div className="truncate">
              <p className="text-xs font-bold text-slate-900 truncate leading-tight">{userName}</p>
              <p className="text-[10px] text-slate-400 capitalize">Intern</p>
            </div>
          </div>
          <span className="w-2 h-2 rounded-full bg-emerald-500"></span>
        </div>
      </div>
    </aside>
  );
}

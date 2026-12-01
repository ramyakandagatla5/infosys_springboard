import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  Target,
  TrendingUp,
  CheckCircle,
  Mic,
  UserCheck,
  FileText,
  Briefcase,
  FileEdit,
  Bot,
  Trash2,
  Calendar
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

const APP_STATUSES = ['saved', 'applied', 'interviewing', 'offered', 'rejected'];

export default function Dashboard({ setActiveTab, onOpenChat }) {
  const { profile, user } = useAuth();
  const userName = profile?.full_name || user?.full_name || user?.email?.split('@')[0] || 'Student';
  const targetRole = profile?.target_job_role || profile?.preferred_role || 'Configure target role in Profile';
  const university = profile?.university || profile?.college_name || 'Complete university in Profile';

  const [resumes, setResumes] = useState([]);
  const [recommendations, setRecommendations] = useState([]);
  const [applications, setApplications] = useState([]);
  const [interviewSessions, setInterviewSessions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboard();
  }, []);

  const loadDashboard = async () => {
    setLoading(true);
    const [resList, recList, appList, sessList] = await Promise.all([
      api.listResumes().catch(() => []),
      api.getRecommendations().catch(() => []),
      api.listApplications().catch(() => []),
      api.listInterviewSessions().catch(() => [])
    ]);
    setResumes(resList || []);
    setRecommendations(recList || []);
    setApplications(appList || []);
    setInterviewSessions(sessList || []);
    setLoading(false);
  };

  const handleStatusChange = async (appId, newStatus) => {
    try {
      const updated = await api.updateApplication(appId, { status: newStatus });
      setApplications((prev) => prev.map((a) => (a.id === appId ? updated : a)));
    } catch {}
  };

  const handleDeleteApp = async (appId) => {
    try {
      await api.deleteApplication(appId);
      setApplications((prev) => prev.filter((a) => a.id !== appId));
    } catch {}
  };

  const latestResume = resumes[0];
  const extractedSkills =
    latestResume?.extracted_data?.skills ||
    latestResume?.extracted_data?.technical_skills ||
    profile?.technical_skills ||
    [];
  const topMatch = recommendations[0];
  const topMatchScore = topMatch ? `${Math.round(topMatch.match_score)}%` : '0%';
  const topMatchRole =
    topMatch?.internship?.role || (resumes.length === 0 ? 'Upload resume to match' : targetRole);

  const modules = [
    {
      num: '1',
      title: 'Profile & Resumes',
      status: resumes.length > 0 ? `${resumes.length} Version${resumes.length > 1 ? 's' : ''} Stored` : 'No Resume Uploaded',
      statusColor: resumes.length > 0 ? 'bg-emerald-50 text-emerald-600 border-emerald-200' : 'bg-amber-50 text-amber-600 border-amber-200',
      desc: 'Manage personal contact details, verified education, and multi-version resumes.',
      action: 'Edit Profile →',
      tab: 'profile',
      icon: UserCheck
    },
    {
      num: '2',
      title: 'Resume Parser',
      status: `${extractedSkills.length} Skills Verified`,
      statusColor: 'bg-indigo-50 text-indigo-600 border-indigo-200',
      desc: 'Deep extract skills, experience, projects, and verify details against ATS standards.',
      action: 'View Extraction →',
      tab: 'parser',
      icon: FileText
    },
    {
      num: '3',
      title: 'Internship Opportunities',
      status: `${applications.length} Applied`,
      statusColor: 'bg-sky-50 text-sky-600 border-sky-200',
      desc: 'Explore verified tech internship roles, stipends, and apply directly.',
      action: 'Explore Opportunities →',
      tab: 'internships',
      icon: Briefcase
    },
    {
      num: '4',
      title: 'Job Matching',
      status: 'RAG Compatibility',
      statusColor: 'bg-purple-50 text-purple-600 border-purple-200',
      desc: 'Calculate exact match scores, matching skills, and missing prerequisite skills.',
      action: 'Check Matches →',
      tab: 'matching',
      icon: Target
    },
    {
      num: '5',
      title: 'Skill Gap Analysis',
      status: 'Active Benchmarking',
      statusColor: 'bg-amber-50 text-amber-600 border-amber-200',
      desc: 'Identify critical missing skills and follow structured step-by-step roadmaps.',
      action: 'Analyze Gaps →',
      tab: 'skillgap',
      icon: TrendingUp
    },
    {
      num: '6',
      title: 'Resume & CV Builder',
      status: 'PDF & Cover Letter',
      statusColor: 'bg-rose-50 text-rose-600 border-rose-200',
      desc: 'Generate tailored resumes, custom cover letters, and downloadable PDF CVs.',
      action: 'Generate Documents →',
      tab: 'resumebuilder',
      icon: FileEdit
    },
    {
      num: '7',
      title: 'Interview Preparation',
      status: `${interviewSessions.length} Session${interviewSessions.length === 1 ? '' : 's'}`,
      statusColor: 'bg-emerald-50 text-emerald-600 border-emerald-200',
      desc: 'Practice customized technical & HR questions with instant scoring and critique.',
      action: 'Start Mock Interview →',
      tab: 'interview',
      icon: Mic
    },
    {
      num: '8',
      title: 'AI Career Companion',
      status: 'LangChain + RAG',
      statusColor: 'bg-indigo-50 text-indigo-600 border-indigo-200',
      desc: 'Intelligent career assistant grounded in your uploaded CV and career knowledge.',
      action: 'Chat with AI Mentor →',
      tab: 'companion',
      icon: Bot
    }
  ];

  return (
    <div className="space-y-6">
      {/* Welcome Hero Banner */}
      <div className="bg-gradient-to-r from-indigo-700 via-indigo-600 to-purple-700 rounded-2xl p-6 sm:p-8 text-white shadow-xl shadow-indigo-100 flex flex-col md:flex-row md:items-center justify-between gap-6 relative overflow-hidden">
        <div className="space-y-2 relative z-10 max-w-xl">
          <div className="flex items-center gap-2">
            <h1 className="text-2xl sm:text-3xl font-extrabold tracking-tight">
              Welcome back, {userName}!
            </h1>
          </div>
          <p className="text-xs sm:text-sm text-indigo-100 font-medium leading-relaxed">
            Target Role: <span className="font-bold text-white">{targetRole}</span> • University: <span className="text-indigo-200">{university}</span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3 relative z-10">
          <button
            onClick={() => setActiveTab('internships')}
            className="px-4 py-2 rounded-xl text-xs font-semibold bg-white text-indigo-700 hover:bg-indigo-50 shadow-md transition"
          >
            Browse Opportunities
          </button>
          <button
            onClick={onOpenChat}
            className="px-4 py-2 rounded-xl text-xs font-semibold bg-white/20 hover:bg-white/30 text-white backdrop-blur-sm border border-white/20 transition flex items-center gap-1.5"
          >
            <Sparkles className="w-3.5 h-3.5 text-amber-300" />
            AI Career Companion
          </button>
        </div>
      </div>

      {/* 4 Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">HIGHEST MATCH</span>
            <div className="w-7 h-7 rounded-lg bg-rose-50 text-rose-500 flex items-center justify-center">
              <Target className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-extrabold text-slate-900">{loading ? '...' : topMatchScore}</div>
          <p className="text-xs text-slate-500 font-medium truncate mt-1">{topMatchRole}</p>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">APPLICATIONS</span>
            <div className="w-7 h-7 rounded-lg bg-sky-50 text-sky-600 flex items-center justify-center">
              <Briefcase className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-extrabold text-slate-900">{loading ? '...' : applications.length}</div>
          <p className="text-xs text-slate-500 font-medium mt-1">Tracked in PostgreSQL</p>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">VERIFIED SKILLS</span>
            <div className="w-7 h-7 rounded-lg bg-indigo-50 text-indigo-500 flex items-center justify-center">
              <CheckCircle className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-extrabold text-slate-900">{extractedSkills.length}</div>
          <p className="text-xs text-slate-500 font-medium mt-1">Extracted from Resume</p>
        </div>

        <div className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm hover:shadow-md transition">
          <div className="flex items-center justify-between text-slate-400 mb-2">
            <span className="text-[11px] font-bold tracking-wider text-slate-400 uppercase">INTERVIEW SESSIONS</span>
            <div className="w-7 h-7 rounded-lg bg-emerald-50 text-emerald-500 flex items-center justify-center">
              <Mic className="w-4 h-4" />
            </div>
          </div>
          <div className="text-2xl font-extrabold text-slate-900">{loading ? '...' : interviewSessions.length}</div>
          <p className="text-xs text-slate-500 font-medium mt-1">
            {interviewSessions[0]?.job_role || 'Start a mock session'}
          </p>
        </div>
      </div>

      {/* Tracked Internship Applications & Status Section */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
        <div className="lg:col-span-8 bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900">Internship Application Tracker</h2>
              <p className="text-xs text-slate-500">Manage statuses from saved and applied through interview and offer</p>
            </div>
            <button
              onClick={() => setActiveTab('internships')}
              className="text-xs font-semibold text-indigo-600 hover:underline"
            >
              Browse Roles →
            </button>
          </div>

          {applications.length === 0 ? (
            <div className="p-8 rounded-xl bg-slate-50 border border-dashed border-slate-200 text-center text-xs text-slate-500">
              No internship applications tracked yet. Visit <strong>Internship Opportunities</strong> or <strong>Job Matching</strong> to apply!
            </div>
          ) : (
            <div className="space-y-2.5">
              {applications.map((app) => (
                <div
                  key={app.id}
                  className="p-3.5 rounded-xl bg-slate-50/80 border border-slate-200/70 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs"
                >
                  <div>
                    <div className="font-bold text-slate-900">
                      {app.internship?.role || `Internship #${app.internship_id}`}
                    </div>
                    <div className="text-slate-500 text-[11px] flex items-center gap-2 mt-0.5">
                      <span>{app.internship?.company_name || 'Company'}</span>
                      <span>•</span>
                      <span className="flex items-center gap-1">
                        <Calendar className="w-3 h-3" />
                        {new Date(app.applied_at).toLocaleDateString()}
                      </span>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <select
                      value={app.status}
                      onChange={(e) => handleStatusChange(app.id, e.target.value)}
                      className="px-2.5 py-1.5 rounded-lg border border-slate-200 bg-white text-xs font-semibold text-slate-700 capitalize focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
                    >
                      {APP_STATUSES.map((st) => (
                        <option key={st} value={st}>
                          {st.charAt(0).toUpperCase() + st.slice(1)}
                        </option>
                      ))}
                    </select>
                    <button
                      onClick={() => handleDeleteApp(app.id)}
                      title="Remove Application"
                      className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 transition"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Recent Interview History */}
        <div className="lg:col-span-4 bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900">Recent Interview Sessions</h2>
            <button
              onClick={() => setActiveTab('interview')}
              className="text-xs font-semibold text-indigo-600 hover:underline"
            >
              Open →
            </button>
          </div>
          {interviewSessions.length === 0 ? (
            <div className="p-6 rounded-xl bg-slate-50 border border-dashed border-slate-200 text-center text-xs text-slate-500">
              No mock interviews recorded yet.
            </div>
          ) : (
            <div className="space-y-2.5">
              {interviewSessions.slice(0, 4).map((sess) => (
                <button
                  key={sess.id}
                  onClick={() => setActiveTab('interview')}
                  className="w-full text-left p-3 rounded-xl bg-slate-50 hover:bg-indigo-50/50 border border-slate-200/70 transition text-xs"
                >
                  <div className="font-bold text-slate-900 truncate">{sess.job_role}</div>
                  <div className="text-[11px] text-slate-500 mt-0.5 flex justify-between">
                    <span>{sess.difficulty} • {sess.questions?.length || 0} Qs</span>
                    <span>{new Date(sess.created_at).toLocaleDateString()}</span>
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* The 8 Core Career Modules Section */}
      <div className="space-y-4">
        <div>
          <h2 className="text-base font-bold text-slate-900">The 8 Core Career Modules</h2>
          <p className="text-xs text-slate-500">Access every required module with synchronized profile data and AI intelligence</p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((m) => (
            <div
              key={m.num}
              className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm hover:shadow-md hover:border-indigo-200 transition flex flex-col justify-between"
            >
              <div>
                <div className="flex items-center justify-between mb-3">
                  <span className="text-xs font-bold text-slate-800">{m.num}. {m.title}</span>
                  <span className={`text-[10px] font-semibold px-2 py-0.5 rounded-full border ${m.statusColor}`}>
                    {m.status}
                  </span>
                </div>
                <p className="text-xs text-slate-500 leading-relaxed mb-4">{m.desc}</p>
              </div>
              <button
                onClick={() => setActiveTab(m.tab)}
                className="text-xs font-semibold text-indigo-600 hover:text-indigo-700 flex items-center gap-1 transition"
              >
                <span>{m.action}</span>
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

import React, { useState, useEffect } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  BookOpen,
  Search,
  RefreshCw,
  Zap,
  Monitor,
  Lightbulb,
  Target,
  Bot
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

const TABS = [
  { id: 'overview', label: '📌 Executive Overview' },
  { id: 'matrix', label: '📊 Competency Matrix' },
  { id: 'roadmap', label: '🗺️ Interactive Roadmap' },
  { id: 'courses', label: '📚 Curated Courses' },
  { id: 'capstone', label: '🚀 Capstone Projects' },
  { id: 'diagnostic', label: '🔍 Full Diagnostic' },
];

export default function SkillGapAnalysis({ setActiveTab, initialRole }) {
  const { profile } = useAuth();
  const defaultRole =
    (initialRole && initialRole.trim()) ||
    (profile?.target_job_role && profile.target_job_role.trim()) ||
    (profile?.preferred_role && profile.preferred_role.trim()) ||
    'Backend Developer';

  const [activeSubTab, setActiveSubTab] = useState('overview');
  const [data, setData] = useState(null);
  const [targetRole, setTargetRole] = useState(defaultRole);
  const [customRoleInput, setCustomRoleInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    const startRole =
      (initialRole && initialRole.trim()) ||
      (profile?.target_job_role && profile.target_job_role.trim()) ||
      'Backend Developer';
    setTargetRole(startRole);
    runAnalysis(startRole);
  }, [initialRole, profile?.target_job_role]);

  const runAnalysis = async (roleOverride) => {
    const roleToAnalyze = (roleOverride ?? targetRole).trim() || 'Backend Developer';
    setAnalyzing(true);
    setError('');
    try {
      const res = await api.analyzeSkillGap({ target_role: roleToAnalyze });
      setData(res);
      setTargetRole(res.target_role || roleToAnalyze);
    } catch (err) {
      setError(err.message || 'Please upload a resume first to run skill gap diagnostics.');
    }
    setAnalyzing(false);
    setLoading(false);
  };

  const handleAnalyzeCustom = (e) => {
    e.preventDefault();
    const nextRole = customRoleInput.trim() || targetRole;
    runAnalysis(nextRole);
  };

  const existingSkills = data?.existing_skills || [];
  const missingSkills = data?.missing_skills || [];
  const partialSkills = data?.partially_matching_skills || [];
  const secondarySkills = data?.secondary_skills || [];
  const gapDetails = data?.skill_gap_details || [];
  const readiness = Math.round(data?.overall_readiness_percentage || 0);
  const totalCompetencies = existingSkills.length + missingSkills.length + partialSkills.length;
  const masteredCount = existingSkills.length + partialSkills.length;

  const statusBadge =
    readiness >= 70
      ? { label: 'Job-Ready Candidate', cls: 'bg-emerald-50 text-emerald-700 border-emerald-200' }
      : readiness >= 45
      ? { label: 'Competitive Foundation', cls: 'bg-sky-50 text-sky-700 border-sky-200' }
      : { label: 'Skill Building Phase', cls: 'bg-amber-50 text-amber-700 border-amber-200' };

  const matrixLabel = `📊 Competency Matrix (${masteredCount} / ${totalCompetencies || 0})`;
  const coursesCount = Math.max(1, missingSkills.length > 0 ? Math.min(6, missingSkills.length) : 1);
  const capstoneCount = Math.min(3, missingSkills.length);

  return (
    <div className="space-y-6">
      {/* Top Role Search Bar matching screenshot */}
      <form
        onSubmit={handleAnalyzeCustom}
        className="bg-white rounded-2xl p-2.5 border border-slate-200/80 shadow-xs flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5"
      >
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
          <input
            type="text"
            value={customRoleInput}
            onChange={(e) => setCustomRoleInput(e.target.value)}
            placeholder="Type any specific role (e.g. AI Research Intern, Site Reliability Engineer, Backend Developer, Full Stack)..."
            className="w-full pl-10 pr-4 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-xs text-slate-800 font-medium"
          />
        </div>
        <button
          type="submit"
          disabled={analyzing}
          className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white font-bold text-xs shadow-sm transition flex items-center justify-center gap-2 whitespace-nowrap"
        >
          {analyzing ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : null}
          <span>{analyzing ? 'Analyzing...' : 'Analyze Custom Role →'}</span>
        </button>
      </form>

      {error && (
        <div className="p-4 rounded-2xl bg-amber-50 border border-amber-200 text-amber-800 text-xs font-medium flex items-center justify-between">
          <span>{error}</span>
          <button
            onClick={() => setActiveTab && setActiveTab('profile')}
            className="font-bold underline ml-2 whitespace-nowrap"
          >
            Upload Resume →
          </button>
        </div>
      )}

      {/* BENCHMARK EVALUATION Hero Card matching media_1796034674079_c011f5ee.jpg */}
      <div className="bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-6">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-2xl bg-sky-50 border border-sky-100 text-sky-600 flex items-center justify-center flex-shrink-0">
              <Monitor className="w-6 h-6" />
            </div>
            <div>
              <span className="text-[10px] font-extrabold uppercase tracking-wider text-indigo-600">
                BENCHMARK EVALUATION
              </span>
              <h3 className="text-2xl font-extrabold text-slate-900 tracking-tight capitalize mt-0.5">
                {data?.target_role || targetRole}
              </h3>
              <div className="flex flex-wrap items-center gap-2.5 mt-2">
                <span className={`px-3 py-0.5 rounded-full text-[11px] font-bold border inline-flex items-center gap-1.5 ${statusBadge.cls}`}>
                  <span className="w-1.5 h-1.5 rounded-full bg-current"></span>
                  {statusBadge.label}
                </span>
                <span className="text-xs text-slate-400 font-medium">
                  Evaluated against industry employer requirements & ATS filters
                  {data?.resume_filename ? ` • Resume: ${data.resume_filename}` : ''}
                </span>
              </div>
            </div>
          </div>

          {/* Right Role Compatibility Card */}
          <div className="bg-slate-50/80 border border-slate-200/80 rounded-2xl px-6 py-4 min-w-[190px] text-center">
            <div className="text-3xl font-extrabold text-slate-900 leading-none">{readiness}%</div>
            <div className="text-[10px] font-extrabold tracking-wider text-slate-500 uppercase mt-1.5">
              ROLE COMPATIBILITY
            </div>
            <div className="w-full bg-slate-200 rounded-full h-1.5 mt-2.5 overflow-hidden">
              <div
                className="bg-emerald-500 h-1.5 rounded-full transition-all duration-500"
                style={{ width: `${readiness}%` }}
              ></div>
            </div>
          </div>
        </div>

        {/* 4 Stat KPI Cards matching screenshot */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="p-4 rounded-2xl bg-slate-50/70 border border-slate-200/70 flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-emerald-50 border border-emerald-200/70 text-emerald-600 flex items-center justify-center flex-shrink-0">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xl font-extrabold text-slate-900 leading-none">
                {data?.total_candidate_skills || masteredCount}
              </div>
              <div className="text-[11px] font-semibold text-slate-500 mt-1">Skills Mastered</div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-50/70 border border-slate-200/70 flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-rose-50 border border-rose-200/70 text-rose-600 flex items-center justify-center flex-shrink-0">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xl font-extrabold text-slate-900 leading-none">
                {missingSkills.length}
              </div>
              <div className="text-[11px] font-semibold text-slate-500 mt-1">Critical Gaps</div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-50/70 border border-slate-200/70 flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-amber-50 border border-amber-200/70 text-amber-500 flex items-center justify-center flex-shrink-0">
              <Lightbulb className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xl font-extrabold text-slate-900 leading-none">
                {secondarySkills.length}
              </div>
              <div className="text-[11px] font-semibold text-slate-500 mt-1">Secondary Skills</div>
            </div>
          </div>

          <div className="p-4 rounded-2xl bg-slate-50/70 border border-slate-200/70 flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-sky-50 border border-sky-200/70 text-sky-600 flex items-center justify-center flex-shrink-0">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <div className="text-xl font-extrabold text-slate-900 leading-none">3 Phases</div>
              <div className="text-[11px] font-semibold text-slate-500 mt-1">Learning Milestones</div>
            </div>
          </div>
        </div>
      </div>

      {/* Horizontal Sub-tabs Bar */}
      <div className="bg-white rounded-2xl p-1.5 border border-slate-200 shadow-2xs flex items-center gap-1.5 overflow-x-auto custom-scrollbar">
        {TABS.map((t) => {
          let label = t.label;
          if (t.id === 'matrix') label = matrixLabel;
          if (t.id === 'courses') label = `📚 Curated Courses (${coursesCount})`;
          if (t.id === 'capstone') label = `🚀 Capstone Projects (${capstoneCount})`;

          const isActive = activeSubTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveSubTab(t.id)}
              className={`px-4 py-2 rounded-xl text-xs font-bold whitespace-nowrap transition-all ${
                isActive
                  ? 'bg-indigo-50/90 text-indigo-700 shadow-xs border border-indigo-200/80'
                  : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50 border border-transparent'
              }`}
            >
              {label}
            </button>
          );
        })}
      </div>

      {/* Main Tab Content Card */}
      <div className="bg-white rounded-3xl p-8 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] min-h-[280px] space-y-6">
        {loading ? (
          <div className="p-12 text-center text-xs text-slate-400">
            <RefreshCw className="w-6 h-6 animate-spin text-indigo-600 mx-auto mb-2" />
            Benchmarking your resume skills against industry requirements...
          </div>
        ) : (
          <>
            {/* TAB 1: Executive Overview matching media_1796034674079_c011f5ee.jpg */}
            {activeSubTab === 'overview' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                  <div>
                    <h3 className="font-extrabold text-sm text-slate-900 tracking-tight flex items-center gap-2">
                      <span>📌</span> Executive Benchmark Summary
                    </h3>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Strategic evaluation of your candidacy for{' '}
                      <span className="capitalize font-semibold text-slate-600">{data?.target_role || targetRole}</span>
                    </p>
                  </div>
                  <span className="px-3 py-1 rounded-full text-[10px] font-bold bg-indigo-50 text-indigo-700 border border-indigo-100">
                    Strategic Analysis
                  </span>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                  {/* Left: Top Upskilling Priority */}
                  <div className="p-6 rounded-2xl bg-emerald-50/50 border border-emerald-200/70 space-y-2.5">
                    <h4 className="font-extrabold text-xs text-slate-900 flex items-center gap-2">
                      <Target className="w-4 h-4 text-rose-500" />
                      Top Upskilling Priority
                    </h4>
                    <p className="text-xs text-slate-700 leading-relaxed">
                      {missingSkills.length > 0 ? (
                        <>
                          Recruiters for <strong className="text-slate-900 capitalize">{data?.target_role || targetRole}</strong>{' '}
                          prioritize hands-on competency in:{' '}
                          <strong className="text-slate-900">{missingSkills.slice(0, 4).join(', ')}</strong>.
                          {secondarySkills.length > 0
                            ? ` Secondary accelerators include ${secondarySkills.slice(0, 3).join(', ')}.`
                            : ''}
                        </>
                      ) : (
                        <>
                          Your resume already covers the primary core technical requirements for{' '}
                          <strong className="text-slate-900 capitalize">{data?.target_role || targetRole}</strong>! Focus on deep architecture projects and production deployment metrics.
                        </>
                      )}
                    </p>
                  </div>

                  {/* Right: ATS Parser Screening Status */}
                  <div className="p-6 rounded-2xl bg-indigo-50/40 border border-indigo-200/70 space-y-2.5">
                    <h4 className="font-extrabold text-xs text-slate-900 flex items-center gap-2">
                      <Bot className="w-4 h-4 text-indigo-600" />
                      ATS Parser Screening Status
                    </h4>
                    <p className="text-xs text-slate-700 leading-relaxed">
                      Automated Applicant Tracking Systems (ATS) scan for exact technical keywords before human review.
                      Your resume currently matches{' '}
                      <strong className="text-emerald-700">{existingSkills.length} role keywords</strong>
                      {missingSkills.length > 0 ? (
                        <>
                          , and would benefit from adding{' '}
                          <strong className="text-rose-700">{missingSkills.length} core terms</strong> (
                          {missingSkills.slice(0, 3).join(', ')}).
                        </>
                      ) : (
                        <> with strong keyword coverage across core requirements!</>
                      )}
                    </p>
                  </div>
                </div>

                {data?.learning_roadmap_summary && (
                  <div className="p-4 rounded-2xl bg-slate-50 border border-slate-200 text-xs text-slate-700 leading-relaxed">
                    <strong className="text-slate-900">AI Diagnostic Insight: </strong>
                    {data.learning_roadmap_summary}
                  </div>
                )}
              </div>
            )}

            {/* TAB 2: Competency Matrix */}
            {activeSubTab === 'matrix' && (
              <div className="space-y-6">
                <h3 className="font-extrabold text-sm text-slate-900 pb-3 border-b border-slate-100">
                  📊 Competency Matrix: Verified Resume Skills vs Role Requirements
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div className="space-y-2.5">
                    <h4 className="text-xs font-bold text-emerald-800">
                      Matched Role Competencies ({existingSkills.length})
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {existingSkills.length === 0 ? (
                        <span className="text-xs text-slate-400">No direct overlap matched yet</span>
                      ) : (
                        existingSkills.map((s, i) => (
                          <span key={i} className="px-3 py-1 rounded-lg text-xs font-bold bg-emerald-50 text-emerald-800 border border-emerald-200">
                            ✓ {s}
                          </span>
                        ))
                      )}
                    </div>
                    {partialSkills.length > 0 && (
                      <div className="pt-2">
                        <h5 className="text-[11px] font-bold text-sky-700 mb-1.5">Partial Matches ({partialSkills.length})</h5>
                        <div className="flex flex-wrap gap-1.5">
                          {partialSkills.map((s, i) => (
                            <span key={i} className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-sky-50 text-sky-700 border border-sky-200">
                              ~ {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>

                  <div className="space-y-2.5">
                    <h4 className="text-xs font-bold text-rose-800">
                      Critical Skills to Bridge ({missingSkills.length})
                    </h4>
                    <div className="flex flex-wrap gap-1.5">
                      {missingSkills.length === 0 ? (
                        <span className="text-xs text-emerald-700 font-semibold">All core required skills present!</span>
                      ) : (
                        missingSkills.map((s, i) => (
                          <span key={i} className="px-3 py-1 rounded-lg text-xs font-bold bg-rose-50 text-rose-800 border border-rose-200">
                            + {s}
                          </span>
                        ))
                      )}
                    </div>
                    {secondarySkills.length > 0 && (
                      <div className="pt-2">
                        <h5 className="text-[11px] font-bold text-amber-700 mb-1.5">Preferred / Secondary Skills ({secondarySkills.length})</h5>
                        <div className="flex flex-wrap gap-1.5">
                          {secondarySkills.map((s, i) => (
                            <span key={i} className="px-2.5 py-1 rounded-lg text-xs font-semibold bg-amber-50 text-amber-800 border border-amber-200">
                              ★ {s}
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* TAB 3: Interactive Roadmap */}
            {activeSubTab === 'roadmap' && (
              <div className="space-y-4">
                <h3 className="font-extrabold text-sm text-slate-900 pb-3 border-b border-slate-100">
                  🗺️ 3-Phase Upskilling Roadmap for {data?.target_role || targetRole}
                </h3>
                <div className="space-y-3">
                  {[
                    {
                      phase: 'Phase 1: Core Missing Foundations',
                      focus: missingSkills.slice(0, 2).join(', ') || 'Architecture & Clean Code Standards',
                      duration: 'Weeks 1–2',
                    },
                    {
                      phase: 'Phase 2: Applied Integration & Tooling',
                      focus: missingSkills.slice(2, 4).join(', ') || secondarySkills.slice(0, 2).join(', ') || 'Testing & Production Workflows',
                      duration: 'Weeks 3–4',
                    },
                    {
                      phase: 'Phase 3: Capstone Delivery & ATS Portfolio Alignment',
                      focus: `End-to-end project deployment & mock interviews for ${data?.target_role || targetRole}`,
                      duration: 'Weeks 5–6',
                    },
                  ].map((stage, idx) => (
                    <div key={idx} className="p-4 rounded-2xl bg-slate-50 border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                      <div>
                        <div className="font-bold text-slate-900">{stage.phase}</div>
                        <div className="text-slate-500 mt-0.5">Focus: <span className="font-semibold text-indigo-700">{stage.focus}</span></div>
                      </div>
                      <span className="text-[10px] font-bold text-indigo-600 bg-indigo-50 px-2.5 py-1 rounded-lg border border-indigo-100 self-start sm:self-center">
                        {stage.duration}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB 4: Curated Courses */}
            {activeSubTab === 'courses' && (
              <div className="space-y-4">
                <h3 className="font-extrabold text-sm text-slate-900 pb-3 border-b border-slate-100">
                  📚 Curated Learning Modules for Your Skill Gaps
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  {(gapDetails.length > 0 ? gapDetails : missingSkills.map((s) => ({ skill_name: s }))).slice(0, 6).map((item, idx) => (
                    <div key={idx} className="p-5 rounded-2xl bg-slate-50 border border-slate-200 space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-bold text-indigo-700 uppercase text-[10px]">
                          {item.priority || 'High'} Priority
                        </span>
                        <span className="text-[10px] font-semibold text-slate-400">Official Docs & Labs</span>
                      </div>
                      <h4 className="font-bold text-slate-900 text-sm">Mastering {item.skill_name}</h4>
                      <p className="text-[11px] text-slate-600 leading-relaxed">
                        {item.learning_recommendation || `Build practical mastery in ${item.skill_name} with hands-on implementation exercises.`}
                      </p>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* TAB 5: Capstone Projects */}
            {activeSubTab === 'capstone' && (
              <div className="space-y-6">
                <div className="flex items-center justify-between pb-3 border-b border-slate-100">
                  <div>
                    <h3 className="font-extrabold text-sm text-slate-900 tracking-tight flex items-center gap-2">
                      <span>🚀</span> Hands-on Capstone Projects
                    </h3>
                    <p className="text-xs text-slate-400 mt-0.5">
                      Build these portfolio projects to tangibly prove competency in your gap areas
                    </p>
                  </div>
                  <span className="px-3 py-1 rounded-full text-[10px] font-bold bg-indigo-50 text-indigo-700 border border-indigo-100">
                    Portfolio Ready
                  </span>
                </div>

                {capstoneCount === 0 ? (
                  <div className="p-12 text-center text-xs text-slate-400 font-medium">
                    No gap projects required — your resume already covers core technical requirements!
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
                    {missingSkills.slice(0, 3).map((skill, idx) => {
                      const detail = gapDetails.find((g) => g.skill_name === skill);
                      const projDesc = detail?.suggested_projects?.[0] || `Implement a real-world ${data?.target_role || targetRole} system utilizing ${skill}.`;
                      return (
                        <div key={idx} className="p-5 rounded-2xl bg-slate-50/70 border border-slate-200/80 space-y-3">
                          <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-indigo-100 text-indigo-700">
                            Project #{idx + 1}
                          </span>
                          <h4 className="font-bold text-xs text-slate-900">
                            {skill} Production Integration
                          </h4>
                          <p className="text-[11px] text-slate-600 leading-relaxed">{projDesc}</p>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}

            {/* TAB 6: Full Diagnostic */}
            {activeSubTab === 'diagnostic' && (
              <div className="space-y-4">
                <h3 className="font-extrabold text-sm text-slate-900 pb-3 border-b border-slate-100">
                  🔍 Full Diagnostic Breakdown
                </h3>
                <div className="space-y-3 text-xs">
                  {gapDetails.length === 0 ? (
                    <p className="text-slate-600">{data?.learning_roadmap_summary}</p>
                  ) : (
                    gapDetails.map((item, idx) => (
                      <div key={idx} className="p-4 rounded-2xl bg-slate-50 border border-slate-200 space-y-1.5">
                        <div className="flex items-center justify-between">
                          <span className="font-extrabold text-slate-900">{item.skill_name}</span>
                          <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-50 text-rose-700 border border-rose-200">
                            {item.priority} Priority
                          </span>
                        </div>
                        <p className="text-slate-600">{item.importance}</p>
                        <p className="text-indigo-700 font-medium">{item.learning_recommendation}</p>
                      </div>
                    ))
                  )}
                </div>
              </div>
            )}
          </>
        )}
      </div>

      {/* Dark Bottom Hero Action Banner matching screenshot */}
      <div className="rounded-3xl bg-[#131b3e] text-white p-7 shadow-xl flex flex-col lg:flex-row lg:items-center justify-between gap-6">
        <div className="flex items-start gap-3.5 max-w-xl">
          <div className="w-10 h-10 rounded-2xl bg-indigo-500/20 text-indigo-400 flex items-center justify-center flex-shrink-0 mt-0.5">
            <Zap className="w-5 h-5 fill-indigo-400" />
          </div>
          <div>
            <h4 className="font-extrabold text-sm text-white tracking-tight">Accelerate Your Hiring Readiness</h4>
            <p className="text-xs text-slate-300 mt-1 leading-relaxed">
              Put your new skills to work: tailor your resume for{' '}
              <strong className="text-white capitalize">{data?.target_role || targetRole}</strong>, practice mock technical interview questions, or consult your AI Mentor.
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={() => setActiveTab && setActiveTab('resumebuilder')}
            className="px-4 py-2.5 rounded-xl bg-white text-slate-900 font-bold text-xs hover:bg-slate-100 transition shadow-xs flex items-center gap-1.5"
          >
            <span>👉 Tailor CV for Gaps</span>
          </button>

          <button
            onClick={() => setActiveTab && setActiveTab('interview')}
            className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white font-bold text-xs border border-white/10 transition flex items-center gap-1.5"
          >
            <span>🤖 Practice Role Interview</span>
          </button>

          <button
            onClick={() => setActiveTab && setActiveTab('companion')}
            className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs shadow-md shadow-indigo-900/50 transition flex items-center gap-1.5"
          >
            <span>💬 Ask AI Mentor</span>
          </button>

          <button
            onClick={() => window.print()}
            className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 text-white font-bold text-xs border border-white/10 transition flex items-center gap-1.5"
          >
            <span>📑 Export PDF Report</span>
          </button>
        </div>
      </div>
    </div>
  );
}

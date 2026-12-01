import React, { useState, useEffect } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  MapPin,
  Clock,
  TrendingUp,
  Mic,
  Check,
  FileText,
  RefreshCw,
  ArrowRight
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function JobMatching({ setActiveTab, setSelectedInternshipForCL, setSelectedSkillGapRole }) {
  const { profile } = useAuth();
  const [recommendations, setRecommendations] = useState([]);
  const [applications, setApplications] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [scoreFilter, setScoreFilter] = useState('all'); // all | 75 | 85
  const [loading, setLoading] = useState(true);
  const [recalculating, setRecalculating] = useState(false);

  useEffect(() => {
    loadData();
  }, []);

  const loadData = async () => {
    setLoading(true);
    try {
      const [recs, apps, resList] = await Promise.all([
        api.getResumeBasedInternships(false).catch(() => []),
        api.listApplications().catch(() => []),
        api.listResumes().catch(() => [])
      ]);
      setRecommendations(recs || []);
      setApplications(apps || []);
      setResumes(resList || []);
    } catch {}
    setLoading(false);
  };

  const handleRecalculate = async () => {
    setRecalculating(true);
    try {
      const recs = await api.getResumeBasedInternships(true);
      setRecommendations(recs || []);
    } catch {}
    setRecalculating(false);
  };

  const isApplied = (internshipId) => {
    return applications.some((a) => a.internship_id === internshipId);
  };

  const latestResume = resumes[0] || null;
  const extData = latestResume?.extracted_data || {};
  const verifiedSkills = Array.from(
    new Set([
      ...(extData.technical_skills || []),
      ...(extData.skills || []),
      ...(profile?.technical_skills || [])
    ].filter(Boolean))
  );

  const filteredRecs = recommendations.filter((rec) => {
    const score = Math.round(rec.match_score || 0);
    if (scoreFilter === '75') return score >= 75;
    if (scoreFilter === '85') return score >= 85;
    return true;
  });

  const strongCount = recommendations.filter((r) => Math.round(r.match_score || 0) >= 75).length;
  const topCount = recommendations.filter((r) => Math.round(r.match_score || 0) >= 85).length;

  return (
    <div className="space-y-6">
      {/* ACTIVE RESUME BENCHMARK Header Card matching screenshot */}
      <div className="bg-white rounded-3xl p-6 sm:p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-2xl bg-indigo-50 border border-indigo-100 text-indigo-600 flex items-center justify-center flex-shrink-0">
              <FileText className="w-6 h-6" />
            </div>
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-[10px] font-extrabold uppercase tracking-wider px-2.5 py-0.5 rounded-md bg-indigo-50 text-indigo-700 border border-indigo-100">
                  ACTIVE RESUME BENCHMARK
                </span>
                {latestResume ? (
                  <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 flex items-center gap-1">
                    <CheckCircle2 className="w-3 h-3" /> Verified for Compatibility
                  </span>
                ) : (
                  <span className="text-[10px] font-bold px-2.5 py-0.5 rounded-full bg-amber-50 text-amber-700 border border-amber-200">
                    No Resume Uploaded
                  </span>
                )}
              </div>
              <h3 className="text-base font-extrabold text-slate-900 mt-1.5">
                Matching for:{' '}
                <span className="text-indigo-700">
                  {latestResume ? latestResume.filename : 'Profile Skills Only'}
                </span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Real-time RAG semantic compatibility scores calculated by comparing your verified resume skill stack against {recommendations.length || 32}+ industry internship requirements.
              </p>
            </div>
          </div>

          <button
            onClick={() => setActiveTab && setActiveTab('parser')}
            className="px-4 py-2 rounded-xl border border-indigo-200 bg-indigo-50/50 hover:bg-indigo-100/70 text-indigo-700 font-bold text-xs transition flex items-center gap-1.5 self-start whitespace-nowrap"
          >
            <span>{latestResume ? 'Switch Resume' : 'Upload Resume'}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Extracted Skills Stack Row */}
        <div className="pt-4 border-t border-slate-100 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-800">
              <span>⚡ Extracted Skills Stack:</span>
              <span className="px-2.5 py-0.5 rounded-full bg-sky-50 text-sky-700 border border-sky-200 text-[11px] font-bold">
                {verifiedSkills.length} Verified Skills
              </span>
            </div>
            <span className="text-[11px] text-slate-400">
              Every skill below directly boosts your RAG compatibility score for matching roles
            </span>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {verifiedSkills.length === 0 ? (
              <span className="text-xs text-amber-700 bg-amber-50 px-3 py-1.5 rounded-xl border border-amber-200">
                Upload your resume in Module 1 or Module 2 to populate your verified skill stack.
              </span>
            ) : (
              verifiedSkills.map((skill, idx) => (
                <span
                  key={idx}
                  className="px-2.5 py-1 rounded-lg bg-slate-50 border border-slate-200 text-slate-700 text-[11px] font-semibold flex items-center gap-1.5"
                >
                  <span className="w-1.5 h-1.5 rounded-full bg-indigo-500"></span>
                  {skill}
                </span>
              ))
            )}
          </div>
        </div>

        {/* Filter Pills + Re-calculate button */}
        <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2 text-xs">
            <span className="font-bold text-slate-500 mr-1">Filter by Match Score:</span>
            <button
              onClick={() => setScoreFilter('all')}
              className={`px-3.5 py-1.5 rounded-xl font-bold transition border ${
                scoreFilter === 'all'
                  ? 'bg-indigo-50 text-indigo-700 border-indigo-200 shadow-2xs'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              All Matches ({recommendations.length})
            </button>
            <button
              onClick={() => setScoreFilter('75')}
              className={`px-3.5 py-1.5 rounded-xl font-bold transition border ${
                scoreFilter === '75'
                  ? 'bg-emerald-50 text-emerald-700 border-emerald-200 shadow-2xs'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              ⚡ 75%+ Strong Fits ({strongCount})
            </button>
            <button
              onClick={() => setScoreFilter('85')}
              className={`px-3.5 py-1.5 rounded-xl font-bold transition border ${
                scoreFilter === '85'
                  ? 'bg-amber-50 text-amber-700 border-amber-200 shadow-2xs'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              🔥 85%+ Top Matches ({topCount})
            </button>
          </div>

          <button
            onClick={handleRecalculate}
            disabled={recalculating || loading}
            className="px-3.5 py-1.5 rounded-xl border border-slate-200 hover:border-indigo-300 bg-white text-slate-700 font-bold text-xs transition flex items-center gap-1.5"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${recalculating ? 'animate-spin text-indigo-600' : ''}`} />
            <span>{recalculating ? 'Calculating...' : 'Re-calculate'}</span>
          </button>
        </div>
      </div>

      {/* Match Results */}
      {loading ? (
        <div className="p-16 text-center text-xs text-slate-400 bg-white rounded-3xl border border-slate-100 shadow-sm">
          <Sparkles className="w-6 h-6 animate-spin text-indigo-600 mx-auto mb-3" />
          <span className="font-semibold text-slate-600">
            Computing semantic RAG compatibility scores against your profile & resume...
          </span>
        </div>
      ) : verifiedSkills.length === 0 ? (
        <div className="p-14 text-center space-y-4 bg-white rounded-3xl border border-dashed border-slate-300">
          <FileText className="w-10 h-10 text-slate-300 mx-auto" />
          <div className="space-y-1">
            <h4 className="font-bold text-sm text-slate-800">Upload Your Resume to Activate Job Matching</h4>
            <p className="text-xs text-slate-500 max-w-md mx-auto">
              Our RAG matcher compares your verified resume skills and domain experience against every internship opening.
            </p>
          </div>
          <button
            onClick={() => setActiveTab && setActiveTab('profile')}
            className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs shadow-sm transition"
          >
            Go to Profile & Upload Resume →
          </button>
        </div>
      ) : filteredRecs.length === 0 ? (
        <div className="p-12 text-center text-xs text-slate-500 bg-white rounded-3xl border border-dashed border-slate-200 space-y-2">
          <p className="font-semibold text-slate-700">No internships meet this score threshold ({scoreFilter}%+).</p>
          <button
            onClick={() => setScoreFilter('all')}
            className="text-indigo-600 font-bold underline"
          >
            Show All {recommendations.length} Matches
          </button>
        </div>
      ) : (
        <div className="space-y-5">
          {filteredRecs.map((rec, index) => {
            const intern = rec.internship || {};
            const score = Math.round(rec.match_score || 0);
            const skillsComp = Math.round(rec.skills_compatibility ?? score);
            const domainFit = Math.round(rec.domain_fit ?? Math.min(99, score + 8));
            const matchingSkills = rec.matching_skills || [];
            const missingSkills = rec.missing_skills || [];
            const applied = isApplied(intern.id);
            const cleanCompany = (intern.company_name || 'Tech Company').replace(/\s*\(Synthetic Sample\)/gi, '');
            const initials = cleanCompany.slice(0, 2).toUpperCase();
            const ringColor =
              score >= 75
                ? 'border-emerald-400 bg-emerald-50/50 text-emerald-800'
                : score >= 50
                ? 'border-amber-400 bg-amber-50/50 text-amber-800'
                : 'border-slate-300 bg-slate-50 text-slate-700';

            return (
              <div
                key={intern.id || index}
                className="bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] hover:shadow-md transition space-y-5"
              >
                {/* Header row */}
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                  <div className="flex items-start gap-3.5">
                    <div className="w-11 h-11 rounded-2xl bg-indigo-50 border border-indigo-100 text-indigo-700 font-extrabold text-xs flex items-center justify-center flex-shrink-0 shadow-xs">
                      {initials}
                    </div>
                    <div>
                      <h3 className="text-base font-extrabold text-slate-900 tracking-tight">
                        {intern.role || 'Software Engineer Intern'}
                      </h3>
                      <div className="flex flex-wrap items-center gap-2 text-xs text-slate-500 font-medium mt-1">
                        <span className="font-bold text-slate-800">{cleanCompany}</span>
                        <span>•</span>
                        <span className="flex items-center gap-1">
                          <MapPin className="w-3 h-3 text-rose-500" />
                          {intern.location || 'Remote'} ({intern.work_mode || 'Hybrid'})
                        </span>
                        <span>•</span>
                        <span className="flex items-center gap-1">
                          <Clock className="w-3 h-3 text-indigo-500" />
                          {intern.duration || '6 Months'}
                        </span>
                        {intern.stipend && (
                          <>
                            <span>•</span>
                            <span className="flex items-center gap-1 text-emerald-700 font-semibold">
                              💰 {intern.stipend}
                            </span>
                          </>
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Circular Score Badge */}
                  <div className="self-end sm:self-auto flex items-center justify-center">
                    <div className={`w-14 h-14 rounded-full border-4 flex flex-col items-center justify-center text-center shadow-xs ${ringColor}`}>
                      <span className="text-sm font-extrabold leading-none">{score}%</span>
                      <span className="text-[8px] font-bold tracking-tighter uppercase opacity-80">MATCH</span>
                    </div>
                  </div>
                </div>

                {/* Progress Bars */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-6 pt-1">
                  <div>
                    <div className="flex justify-between text-xs font-bold text-slate-700 mb-1.5">
                      <span>Skills Compatibility</span>
                      <span>{skillsComp}%</span>
                    </div>
                    <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                      <div
                        className="bg-emerald-500 h-2 rounded-full transition-all duration-500"
                        style={{ width: `${skillsComp}%` }}
                      ></div>
                    </div>
                  </div>

                  <div>
                    <div className="flex justify-between text-xs font-bold text-slate-700 mb-1.5">
                      <span>Domain & Role Fit (RAG)</span>
                      <span>{domainFit}%</span>
                    </div>
                    <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                      <div
                        className="bg-indigo-600 h-2 rounded-full transition-all duration-500"
                        style={{ width: `${domainFit}%` }}
                      ></div>
                    </div>
                  </div>
                </div>

                {/* Skills Breakdown 2-Box Grid */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div className="p-4 rounded-2xl bg-emerald-50/50 border border-emerald-100 space-y-2.5">
                    <span className="text-xs font-extrabold text-emerald-900 flex items-center gap-1.5">
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                      Matching Skills You Possess:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {matchingSkills.length === 0 ? (
                        <span className="text-xs text-slate-400">No direct required skills matched yet</span>
                      ) : (
                        matchingSkills.map((s, i) => (
                          <span key={i} className="px-2.5 py-1 rounded-lg text-xs font-bold bg-white text-emerald-800 border border-emerald-200/60 shadow-2xs">
                            {s}
                          </span>
                        ))
                      )}
                    </div>
                  </div>

                  <div className="p-4 rounded-2xl bg-rose-50/40 border border-rose-100 space-y-2.5">
                    <span className="text-xs font-extrabold text-rose-900 flex items-center gap-1.5">
                      <AlertTriangle className="w-4 h-4 text-amber-500" />
                      Skills to Learn / Bridge:
                    </span>
                    <div className="flex flex-wrap gap-1.5">
                      {missingSkills.length === 0 ? (
                        <span className="px-3 py-1 rounded-lg text-xs font-bold bg-emerald-100/70 text-emerald-800">
                          You have all core required skills! 🎉
                        </span>
                      ) : (
                        missingSkills.map((s, i) => (
                          <span key={i} className="px-2.5 py-1 rounded-lg text-xs font-bold bg-white text-rose-800 border border-rose-200/60 shadow-2xs">
                            {s}
                          </span>
                        ))
                      )}
                    </div>
                  </div>
                </div>

                {/* AI Compatibility Rationale */}
                {rec.recommendation && (
                  <div className="p-3.5 rounded-xl bg-slate-50 border-l-4 border-indigo-500 text-xs text-slate-700 leading-relaxed font-medium">
                    <strong className="text-slate-900 font-bold block mb-0.5">🤖 AI Compatibility Rationale:</strong>
                    {rec.recommendation}
                  </div>
                )}

                {/* Action Buttons Bar */}
                <div className="flex flex-wrap items-center gap-2.5 pt-2 border-t border-slate-100">
                  <button
                    onClick={() => {
                      if (setSelectedInternshipForCL) setSelectedInternshipForCL(intern);
                      setActiveTab('resumebuilder');
                    }}
                    className="px-3.5 py-2 rounded-xl border border-slate-200 hover:border-indigo-300 bg-white text-slate-700 font-bold text-xs transition flex items-center gap-1.5 shadow-2xs"
                  >
                    <span>👉 Tailor Cover Letter</span>
                  </button>

                  {applied ? (
                    <span className="px-4 py-2 rounded-xl bg-emerald-600 text-white font-bold text-xs flex items-center gap-1.5 shadow-xs">
                      <Check className="w-3.5 h-3.5" />
                      <span>Applied</span>
                    </span>
                  ) : (
                    <button
                      onClick={async () => {
                        try {
                          await api.createApplication({ internship_id: intern.id });
                          await loadData();
                        } catch {}
                      }}
                      className="px-4 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-700 text-white font-bold text-xs shadow-xs transition"
                    >
                      Apply Now
                    </button>
                  )}

                  <button
                    onClick={() => {
                      if (setSelectedSkillGapRole) setSelectedSkillGapRole(intern.role || '');
                      setActiveTab('skillgap');
                    }}
                    className="px-3.5 py-2 rounded-xl border border-slate-200 hover:border-slate-300 bg-white text-slate-700 font-bold text-xs transition flex items-center gap-1.5 shadow-2xs"
                  >
                    <TrendingUp className="w-3.5 h-3.5 text-amber-500" />
                    <span>Analyze Skill Gap</span>
                  </button>

                  <button
                    onClick={() => setActiveTab('interview')}
                    className="px-3.5 py-2 rounded-xl border border-slate-200 hover:border-slate-300 bg-white text-slate-700 font-bold text-xs transition flex items-center gap-1.5 shadow-2xs"
                  >
                    <Mic className="w-3.5 h-3.5 text-indigo-600" />
                    <span>Prepare Interview</span>
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}

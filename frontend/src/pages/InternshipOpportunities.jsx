import React, { useState, useEffect } from 'react';
import {
  Sparkles,
  Search,
  MapPin,
  ExternalLink,
  CheckCircle2,
  AlertTriangle,
  Bot,
  DollarSign,
  Users,
  RefreshCw,
  FileText
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

const STATUS_COLORS = {
  applied: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  saved: 'bg-slate-50 text-slate-700 border-slate-200',
  interviewing: 'bg-sky-50 text-sky-700 border-sky-200',
  offered: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  rejected: 'bg-rose-50 text-rose-700 border-rose-200',
};

export default function InternshipOpportunities({ setActiveTab }) {
  const { profile } = useAuth();
  const [recs, setRecs] = useState([]);
  const [resumes, setResumes] = useState([]);
  const [applications, setApplications] = useState({});
  const [selectedMode, setSelectedMode] = useState('All Modes');
  const [searchQuery, setSearchQuery] = useState('');
  const [aiQuery, setAiQuery] = useState('');
  const [aiQueryResult, setAiQueryResult] = useState('');
  const [aiLoading, setAiLoading] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [applying, setApplying] = useState({});
  const [applySuccess, setApplySuccess] = useState({});
  const [applyError, setApplyError] = useState({});

  useEffect(() => {
    loadData(false);
  }, []);

  const loadData = async (forceRefresh = false) => {
    if (forceRefresh) setRefreshing(true);
    else setLoading(true);

    try {
      const [recList, apps, resList] = await Promise.all([
        api.getResumeBasedInternships(forceRefresh).catch(() => []),
        api.listApplications().catch(() => []),
        api.listResumes().catch(() => [])
      ]);
      setRecs(recList || []);
      setResumes(resList || []);
      const appMap = {};
      (apps || []).forEach((a) => {
        appMap[a.internship_id] = a;
      });
      setApplications(appMap);
    } catch {}

    setRefreshing(false);
    setLoading(false);
  };

  const handleApply = async (internshipId) => {
    setApplying((prev) => ({ ...prev, [internshipId]: true }));
    setApplyError((prev) => ({ ...prev, [internshipId]: '' }));
    try {
      const res = await api.createApplication({ internship_id: internshipId, status: 'applied' });
      setApplications((prev) => ({ ...prev, [internshipId]: res }));
      setApplySuccess((prev) => ({ ...prev, [internshipId]: 'Applied Successfully!' }));
    } catch (err) {
      const msg = err.message || 'Application failed.';
      if (msg.toLowerCase().includes('already')) {
        setApplyError((prev) => ({ ...prev, [internshipId]: 'Already applied.' }));
      } else {
        setApplyError((prev) => ({ ...prev, [internshipId]: msg }));
      }
    } finally {
      setApplying((prev) => ({ ...prev, [internshipId]: false }));
    }
  };

  const handleAiQuery = async (queryText) => {
    const q = queryText || aiQuery;
    if (!q.trim()) return;
    setAiLoading(true);
    setAiQueryResult('');
    try {
      const res = await api.sendChatMessage({
        message: `Based on my resume and skills, answer this internship question: ${q}`
      });
      setAiQueryResult(res.assistant_response);
    } catch {
      setAiQueryResult('Unable to query AI at this moment.');
    } finally {
      setAiLoading(false);
    }
  };

  const latestResume = resumes[0] || null;
  const resumeSkills = Array.from(
    new Set([
      ...(latestResume?.extracted_data?.technical_skills || []),
      ...(latestResume?.extracted_data?.skills || []),
      ...(profile?.technical_skills || [])
    ].filter(Boolean))
  );

  const filtered = recs.filter((rec) => {
    const item = rec.internship || {};
    const matchesMode =
      selectedMode === 'All Modes' ||
      item.work_mode?.toLowerCase() === selectedMode.toLowerCase();
    const matchesSearch =
      !searchQuery ||
      item.role?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      item.company_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      (item.required_skills || []).some((s) => s.toLowerCase().includes(searchQuery.toLowerCase()));
    return matchesMode && matchesSearch;
  });

  if (loading) {
    return (
      <div className="p-12 text-center text-xs text-slate-400">
        <RefreshCw className="w-6 h-6 animate-spin text-indigo-600 mx-auto mb-2" />
        Finding internship opportunities tailored to your resume...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & Resume Context Banner */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold text-slate-900">Resume-Based Internship Opportunities</h2>
          <p className="text-xs text-slate-500">
            Dynamically curated internships aligned directly with your uploaded resume skills, projects, and education
          </p>
        </div>
        {resumeSkills.length > 0 && (
          <button
            onClick={() => loadData(true)}
            disabled={refreshing}
            className="px-4 py-2 rounded-xl border border-indigo-200 bg-indigo-50/70 hover:bg-indigo-100 text-indigo-700 text-xs font-bold transition flex items-center gap-1.5 self-start"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} />
            <span>{refreshing ? 'Generating From Resume...' : 'Refresh From My Resume'}</span>
          </button>
        )}
      </div>

      {/* Active Resume Summary Strip */}
      {latestResume && (
        <div className="bg-white rounded-2xl p-4 border border-slate-200/80 shadow-2xs flex flex-wrap items-center justify-between gap-3 text-xs">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-xl bg-emerald-50 text-emerald-600 flex items-center justify-center">
              <FileText className="w-4 h-4" />
            </div>
            <div>
              <span className="font-bold text-slate-800">Active Resume: </span>
              <span className="text-indigo-700 font-semibold">{latestResume.filename}</span>
            </div>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {resumeSkills.slice(0, 7).map((sk, idx) => (
              <span key={idx} className="px-2.5 py-0.5 rounded-lg bg-indigo-50 text-indigo-700 font-semibold text-[11px] border border-indigo-100">
                {sk}
              </span>
            ))}
            {resumeSkills.length > 7 && (
              <span className="text-[11px] text-slate-400 font-semibold self-center">+{resumeSkills.length - 7} more</span>
            )}
          </div>
        </div>
      )}

      {/* AI Assistant Query Box */}
      <div className="bg-gradient-to-r from-indigo-50 via-purple-50 to-indigo-50 rounded-2xl p-5 border border-indigo-100 shadow-sm space-y-3">
        <div className="flex items-center gap-2">
          <div className="w-7 h-7 rounded-lg bg-indigo-600 text-white flex items-center justify-center">
            <Bot className="w-4 h-4" />
          </div>
          <div>
            <h3 className="text-xs font-bold text-slate-800">Opportunities AI Assistant</h3>
            <p className="text-[11px] text-slate-500">Ask questions about internships matching your resume</p>
          </div>
        </div>

        <form onSubmit={(e) => { e.preventDefault(); handleAiQuery(); }} className="flex gap-2">
          <input
            type="text"
            value={aiQuery}
            onChange={(e) => setAiQuery(e.target.value)}
            placeholder="e.g. Which roles best match my projects and skills?"
            className="flex-1 px-4 py-2.5 text-xs bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
          />
          <button
            type="submit"
            disabled={aiLoading || !aiQuery.trim()}
            className="px-4 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-semibold shadow-sm transition flex items-center gap-1.5"
          >
            <Sparkles className="w-3.5 h-3.5" />
            <span>{aiLoading ? 'Querying...' : 'Ask AI'}</span>
          </button>
        </form>

        {aiQueryResult && (
          <div className="p-4 rounded-xl bg-white border border-indigo-200 text-xs text-slate-700 leading-relaxed whitespace-pre-line shadow-sm">
            {aiQueryResult}
          </div>
        )}
      </div>

      {/* Empty State when user hasn't uploaded a resume or added skills yet */}
      {resumeSkills.length === 0 ? (
        <div className="p-14 text-center space-y-4 bg-white rounded-3xl border border-dashed border-slate-300">
          <FileText className="w-11 h-11 text-slate-300 mx-auto" />
          <div className="space-y-1">
            <h4 className="font-bold text-sm text-slate-800">Upload Your Resume to Discover Matching Internships</h4>
            <p className="text-xs text-slate-500 max-w-md mx-auto">
              Instead of generic static listings, Career Companion dynamically generates and ranks internship opportunities tailored to your uploaded CV.
            </p>
          </div>
          <button
            onClick={() => setActiveTab && setActiveTab('profile')}
            className="px-5 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs shadow-sm transition"
          >
            Upload Resume in Profile →
          </button>
        </div>
      ) : (
        <>
          {/* Filter and Search */}
          <div className="flex flex-col sm:flex-row items-center gap-3">
            <select
              value={selectedMode}
              onChange={(e) => setSelectedMode(e.target.value)}
              className="w-full sm:w-48 px-3 py-2 text-xs bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-700"
            >
              <option value="All Modes">All Modes</option>
              <option value="Remote">Remote</option>
              <option value="Hybrid">Hybrid</option>
              <option value="On-site">On-site</option>
            </select>
            <div className="relative flex-1 w-full">
              <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-2.5" />
              <input
                type="text"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search by role, company, or skill..."
                className="w-full pl-9 pr-4 py-2 text-xs bg-white border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
              />
            </div>
          </div>

          <div className="text-xs text-slate-500 font-medium">
            Showing <span className="font-bold text-slate-800">{filtered.length}</span> resume-matched opportunities
          </div>

          {/* Internship Cards Grid */}
          {filtered.length === 0 ? (
            <div className="p-12 text-center text-xs text-slate-400 bg-white rounded-2xl border border-dashed border-slate-200">
              No internships match your search/mode filter.
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {filtered.map((rec) => {
                const item = rec.internship || {};
                const cleanCompany = (item.company_name || 'Tech Company').replace(/\s*\(Synthetic Sample\)/gi, '');
                const cleanEligibility = (item.eligibility || item.education_requirements || '').split('| Tailored for')[0].trim();
                const matchingSet = new Set((rec.matching_skills || []).map((s) => s.toLowerCase()));
                const score = Math.round(rec.match_score || 0);
                const existingApp = applications[item.id];
                const isApplying = applying[item.id];
                const successMsg = applySuccess[item.id];
                const errorMsg = applyError[item.id];

                return (
                  <div
                    key={item.id}
                    className="bg-white rounded-2xl p-5 border border-slate-200/80 shadow-sm hover:shadow-md hover:border-indigo-200 transition flex flex-col justify-between"
                  >
                    <div className="space-y-3">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="flex items-center gap-2">
                            <span className="text-[10px] font-bold text-indigo-600 uppercase tracking-wider">
                              {item.work_mode || 'Remote'}
                            </span>
                            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200">
                              {score}% Resume Match
                            </span>
                          </div>
                          <h3 className="font-bold text-sm text-slate-900 mt-1">{item.role}</h3>
                          <p className="text-xs text-slate-500 font-medium">{cleanCompany}</p>
                        </div>
                        {item.stipend && (
                          <span className="px-2.5 py-1 rounded-full text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200 whitespace-nowrap flex items-center gap-1">
                            <DollarSign className="w-2.5 h-2.5" />
                            {item.stipend}
                          </span>
                        )}
                      </div>

                      {item.description && (
                        <p className="text-xs text-slate-600 line-clamp-2 leading-relaxed">{item.description}</p>
                      )}

                      <div className="flex flex-wrap gap-1">
                        {(item.required_skills || []).slice(0, 5).map((s, i) => {
                          const isMatched = matchingSet.has(s.toLowerCase());
                          return (
                            <span
                              key={i}
                              className={`text-[10px] px-2 py-0.5 rounded font-semibold ${
                                isMatched
                                  ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                                  : 'bg-slate-100 text-slate-600'
                              }`}
                            >
                              {isMatched ? `✓ ${s}` : s}
                            </span>
                          );
                        })}
                      </div>

                      <div className="flex flex-wrap items-center gap-2 text-[11px] text-slate-400 font-medium pt-1 border-t border-slate-100">
                        <span className="flex items-center gap-1">
                          <MapPin className="w-3 h-3" /> {item.location || 'Remote'}
                        </span>
                        {item.duration && <span>• {item.duration}</span>}
                        {cleanEligibility && (
                          <span className="flex items-center gap-1">
                            <Users className="w-3 h-3" /> {cleanEligibility}
                          </span>
                        )}
                      </div>
                    </div>

                    {/* Action Area */}
                    <div className="pt-4 mt-2 space-y-2">
                      {successMsg && (
                        <div className="flex items-center gap-1.5 p-2 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-700 font-semibold">
                          <CheckCircle2 className="w-4 h-4" /> {successMsg}
                        </div>
                      )}
                      {errorMsg && !existingApp && (
                        <div className="flex items-center gap-1.5 p-2 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
                          <AlertTriangle className="w-3.5 h-3.5" /> {errorMsg}
                        </div>
                      )}

                      <div className="flex items-center gap-2">
                        {existingApp ? (
                          <div
                            className={`flex-1 py-2 text-center rounded-xl text-xs font-bold border ${
                              STATUS_COLORS[existingApp.status] || STATUS_COLORS.applied
                            }`}
                          >
                            Status: {existingApp.status?.charAt(0).toUpperCase() + existingApp.status?.slice(1)}
                          </div>
                        ) : (
                          <button
                            onClick={() => handleApply(item.id)}
                            disabled={isApplying}
                            className="flex-1 py-2 text-center rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-60 text-white font-semibold text-xs shadow-sm transition flex items-center justify-center gap-1.5"
                          >
                            {isApplying ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : null}
                            {isApplying ? 'Applying...' : 'Apply Now'}
                          </button>
                        )}
                        <button
                          onClick={() => setActiveTab('matching')}
                          className="py-2 px-3 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 font-semibold text-xs transition"
                        >
                          Match Score
                        </button>
                        {item.application_url && (
                          <a
                            href={item.application_url}
                            target="_blank"
                            rel="noreferrer"
                            title="Open External Listing"
                            className="p-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-500 transition"
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                          </a>
                        )}
                      </div>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}

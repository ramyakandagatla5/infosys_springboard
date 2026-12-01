import React, { useState, useEffect } from 'react';
import {
  Mic, Sparkles, CheckCircle2, Award, ChevronDown, ChevronUp,
  RefreshCw, BookOpen, Target, AlertTriangle, Clock, TrendingUp,
  ArrowRight, ArrowLeft, RotateCcw, AlertCircle, HelpCircle, Check, Lightbulb
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

const QUICK_ROLES = [
  'Backend Developer', 'Full Stack Developer', 'Data Scientist',
  'Machine Learning Engineer', 'DevOps Engineer', 'Frontend Developer'
];

const QUESTION_TYPES = ['All', 'Technical', 'HR', 'Behavioral', 'Project-Based'];

export default function InterviewPrep() {
  const { profile } = useAuth();
  const [sessions, setSessions] = useState([]);
  const [activeSession, setActiveSession] = useState(null);
  const [jobRole, setJobRole] = useState(profile?.target_job_role || profile?.preferred_role || 'Backend Developer');
  const [difficulty, setDifficulty] = useState('Medium');
  const [questionCount, setQuestionCount] = useState(5);
  const [generating, setGenerating] = useState(false);
  const [answers, setAnswers] = useState({});
  const [submitting, setSubmitting] = useState({});
  const [feedback, setFeedback] = useState({});
  const [feedbackSummary, setFeedbackSummary] = useState(null);
  const [filterType, setFilterType] = useState('All');
  const [expandedTips, setExpandedTips] = useState(false);
  const [resumeSkills, setResumeSkills] = useState([]);
  const [loading, setLoading] = useState(true);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [viewMode, setViewMode] = useState('single'); // 'single' question at a time or 'all'
  const [errorMessage, setErrorMessage] = useState('');
  const [successMessage, setSuccessMessage] = useState('');

  useEffect(() => {
    loadAll();
  }, []);

  const loadAll = async () => {
    setLoading(true);
    setErrorMessage('');
    try {
      const [sessData, resumeList] = await Promise.all([
        api.listInterviewSessions().catch(() => []),
        api.listResumes().catch(() => [])
      ]);

      setSessions(sessData || []);
      if (sessData && sessData.length > 0) {
        setActiveSession(sessData[0]);
        await loadFeedbackForSession(sessData[0]);
        if (sessData[0].job_role) setJobRole(sessData[0].job_role);
      }

      // Extract skills from resume for context
      if (resumeList && resumeList.length > 0) {
        const extData = resumeList[0].extracted_data || {};
        const skills = [...(extData.technical_skills || []), ...(extData.skills || [])].filter(Boolean);
        setResumeSkills(skills.slice(0, 10));
      }
    } catch (err) {
      setErrorMessage(err.message || 'Failed to load interview sessions');
    }
    setLoading(false);
  };

  const loadFeedbackForSession = async (session) => {
    try {
      const fb = await api.getInterviewFeedback(session.id);
      setFeedbackSummary(fb);
      const fbMap = {};
      (fb.detailed_feedback || []).forEach((item) => {
        fbMap[item.question] = item;
      });
      setFeedback(fbMap);
    } catch {}
  };

  const handleGenerate = async () => {
    if (!jobRole.trim()) {
      setErrorMessage('Please enter or select a target job role.');
      return;
    }
    setGenerating(true);
    setErrorMessage('');
    setSuccessMessage('');
    try {
      const payload = {
        job_role: jobRole.trim(),
        difficulty: difficulty,
        question_count: questionCount,
      };
      if (resumeSkills.length > 0) {
        payload.candidate_skills = resumeSkills;
      }
      const newSession = await api.generateInterview(payload);
      setActiveSession(newSession);
      setFeedback({});
      setAnswers({});
      setFeedbackSummary(null);
      setCurrentIndex(0);
      setSuccessMessage(`New interview session generated for ${jobRole} (${difficulty})!`);
      await loadAll();
    } catch (err) {
      setErrorMessage(err.message || 'Failed to generate interview questions with AI. Please check server or retry.');
    }
    setGenerating(false);
  };

  const handleSubmitAnswer = async (questionText) => {
    const ans = answers[questionText];
    if (!ans || !ans.trim() || !activeSession) {
      setErrorMessage('Please type an answer before submitting.');
      return;
    }

    setSubmitting({ ...submitting, [questionText]: true });
    setErrorMessage('');
    try {
      const res = await api.submitInterviewAnswer(activeSession.id, {
        question: questionText,
        answer: ans.trim()
      });
      setFeedback({ ...feedback, [questionText]: res });
      // Reload summary
      const fb = await api.getInterviewFeedback(activeSession.id);
      setFeedbackSummary(fb);
      setSuccessMessage('Answer evaluated and saved to your session history.');
    } catch (err) {
      setErrorMessage(err.message || 'Failed to evaluate answer. Please try again.');
    }
    setSubmitting({ ...submitting, [questionText]: false });
  };

  const questions = activeSession?.questions || [];
  const filteredQuestions = questions.filter(q => {
    if (filterType === 'All') return true;
    const qType = typeof q === 'object' ? (q.type || '').toLowerCase() : 'technical';
    return qType === filterType.toLowerCase();
  });

  const currentQ = filteredQuestions[currentIndex] || filteredQuestions[0];
  const answeredCount = Object.keys(feedback).length;
  const progressPct = questions.length > 0 ? Math.round((answeredCount / questions.length) * 100) : 0;

  if (loading) {
    return (
      <div className="p-12 text-center text-xs text-slate-400">
        <RefreshCw className="w-6 h-6 animate-spin text-indigo-600 mx-auto mb-2" />
        Loading interview sessions...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Title */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-bold text-slate-900">AI Mock Interview Preparation</h2>
          <p className="text-xs text-slate-500">Real-time simulation with AI question generation, answer evaluation, and scoring</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => setViewMode(viewMode === 'single' ? 'all' : 'single')}
            className="px-3 py-1.5 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 text-xs font-semibold text-slate-700 transition"
          >
            {viewMode === 'single' ? 'View All Questions' : 'Single Question Mode'}
          </button>
        </div>
      </div>

      {/* Notifications */}
      {errorMessage && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-xs flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{errorMessage}</span>
          </div>
          <button onClick={() => setErrorMessage('')} className="text-rose-500 hover:text-rose-700 font-bold">✕</button>
        </div>
      )}

      {successMessage && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-700 text-xs flex items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <CheckCircle2 className="w-4 h-4 flex-shrink-0" />
            <span>{successMessage}</span>
          </div>
          <button onClick={() => setSuccessMessage('')} className="text-emerald-500 hover:text-emerald-700 font-bold">✕</button>
        </div>
      )}

      {/* Resume Skills Context Banner */}
      {resumeSkills.length > 0 && (
        <div className="p-4 rounded-xl bg-indigo-50/80 border border-indigo-200 text-xs text-indigo-800 flex items-start gap-3">
          <Sparkles className="w-4 h-4 text-indigo-600 mt-0.5 flex-shrink-0" />
          <div>
            <div className="font-bold">Resume Context Active</div>
            <div className="text-indigo-600 mt-0.5">
              Targeted skills extracted from your resume: <span className="font-semibold">{resumeSkills.slice(0, 8).join(', ')}</span>
            </div>
          </div>
        </div>
      )}

      {/* Generator Controls */}
      <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
        <h3 className="font-bold text-xs text-slate-800 uppercase tracking-wider">Start or Configure Interview Session</h3>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-[11px] font-bold text-slate-700 uppercase mb-1">Target Job Role</label>
            <input
              type="text"
              value={jobRole}
              onChange={(e) => setJobRole(e.target.value)}
              placeholder="e.g. Python Backend Developer"
              className="w-full px-3.5 py-2 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 font-semibold text-slate-800"
            />
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-700 uppercase mb-1">Difficulty Level</label>
            <select
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value)}
              className="w-full px-3.5 py-2 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 font-semibold text-slate-800"
            >
              <option value="Easy">Easy (Foundational)</option>
              <option value="Medium">Medium (Mid-level / Intermediate)</option>
              <option value="Hard">Hard (Senior / Architectural)</option>
            </select>
          </div>
          <div>
            <label className="block text-[11px] font-bold text-slate-700 uppercase mb-1">Number of Questions</label>
            <select
              value={questionCount}
              onChange={(e) => setQuestionCount(parseInt(e.target.value))}
              className="w-full px-3.5 py-2 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 font-semibold text-slate-800"
            >
              <option value="3">3 Questions</option>
              <option value="5">5 Questions</option>
              <option value="8">8 Questions</option>
              <option value="10">10 Questions</option>
            </select>
          </div>
        </div>

        {/* Quick role chips */}
        <div className="flex flex-wrap gap-1.5 text-xs items-center">
          <span className="text-slate-500 font-semibold text-[11px]">Quick roles:</span>
          {QUICK_ROLES.map((role) => (
            <button
              key={role}
              onClick={() => setJobRole(role)}
              className={`px-2.5 py-1 rounded-full border text-[11px] font-semibold transition ${
                jobRole === role ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white border-slate-200 text-slate-600 hover:border-indigo-300'
              }`}
            >
              {role}
            </button>
          ))}
        </div>

        <button
          onClick={handleGenerate}
          disabled={generating || !jobRole.trim()}
          className="w-full sm:w-auto px-6 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 disabled:opacity-50 text-white font-semibold text-xs shadow-md shadow-indigo-100 transition flex items-center justify-center gap-2"
        >
          {generating ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-amber-300" />}
          <span>{generating ? 'Generating Questions with AI...' : 'Start New Interview Session'}</span>
        </button>
      </div>

      {/* Session History */}
      {sessions.length > 0 && (
        <div className="bg-white rounded-2xl p-4 border border-slate-200 shadow-sm space-y-2">
          <div className="flex items-center justify-between text-xs">
            <span className="font-bold text-slate-800 uppercase tracking-wider text-[11px]">Your Interview History ({sessions.length} sessions)</span>
          </div>
          <div className="flex items-center gap-2 text-xs flex-wrap">
            {sessions.slice(0, 6).map((s) => (
              <button
                key={s.id}
                onClick={() => {
                  setActiveSession(s);
                  setFeedback({});
                  setAnswers({});
                  setCurrentIndex(0);
                  loadFeedbackForSession(s);
                }}
                className={`px-3 py-1.5 rounded-xl border text-xs font-semibold transition flex items-center gap-1.5 ${
                  activeSession?.id === s.id ? 'bg-indigo-600 text-white border-indigo-600 shadow-sm' : 'bg-slate-50 border-slate-200 text-slate-600 hover:border-indigo-300'
                }`}
              >
                <span>{s.job_role}</span>
                <span className="text-[10px] opacity-80">({s.difficulty})</span>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Progress & Stats Bar */}
      {questions.length > 0 && (
        <div className="bg-white rounded-2xl p-5 border border-slate-200 shadow-sm space-y-3">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
            <div>
              <span className="font-bold text-slate-900">Current Session: </span>
              <span className="text-slate-600">{activeSession?.job_role} • <span className="font-semibold text-indigo-600">{activeSession?.difficulty}</span></span>
            </div>
            <div className="flex items-center gap-4">
              <span className="text-slate-500 font-medium">{answeredCount} of {questions.length} answered</span>
              {feedbackSummary && feedbackSummary.answered_questions > 0 && (
                <span className="font-bold text-indigo-600 flex items-center gap-1">
                  <Award className="w-3.5 h-3.5 text-amber-500" /> Avg: {feedbackSummary.average_score} / 10
                </span>
              )}
            </div>
          </div>
          <div className="w-full bg-slate-100 rounded-full h-2.5 overflow-hidden">
            <div
              className="bg-gradient-to-r from-indigo-600 to-purple-600 h-2.5 rounded-full transition-all duration-500"
              style={{ width: `${progressPct}%` }}
            ></div>
          </div>

          {/* Filter Chips */}
          <div className="flex items-center gap-1.5 pt-1 overflow-x-auto">
            <span className="text-[11px] text-slate-400 font-semibold mr-1">Filter:</span>
            {QUESTION_TYPES.map((t) => (
              <button
                key={t}
                onClick={() => {
                  setFilterType(t);
                  setCurrentIndex(0);
                }}
                className={`px-3 py-1 rounded-full text-xs font-semibold transition border ${
                  filterType === t ? 'bg-indigo-600 text-white border-indigo-600' : 'bg-white border-slate-200 text-slate-600 hover:border-indigo-200'
                }`}
              >
                {t}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Interview Tips Accordion */}
      <div className="bg-amber-50/70 rounded-2xl border border-amber-200">
        <button
          onClick={() => setExpandedTips(!expandedTips)}
          className="w-full flex items-center justify-between p-4 text-xs font-bold text-amber-800"
        >
          <span className="flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-amber-600" />
            Interview Best Practices & Scoring Rubric
          </span>
          {expandedTips ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
        </button>
        {expandedTips && (
          <div className="px-4 pb-4 text-xs text-amber-900 space-y-2 border-t border-amber-200/60 pt-3">
            {[
              'STAR Method: Clearly describe Situation, Task, Action taken, and measurable Result.',
              'Technical Depth: Explain why you chose a specific technology, design pattern, or algorithm.',
              'Trade-offs: Highlight edge cases, performance bottlenecks, and alternatives you considered.',
              'Evaluation Criteria: Relevance (40%), Technical Accuracy (30%), Structure & Clarity (30%).'
            ].map((tip, i) => (
              <div key={i} className="flex items-start gap-2">
                <Lightbulb className="w-3.5 h-3.5 text-amber-600 mt-0.5 flex-shrink-0" />
                <span>{tip}</span>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Question Display Area */}
      {filteredQuestions.length === 0 && questions.length === 0 ? (
        <div className="p-12 text-center text-xs text-slate-500 bg-white rounded-2xl border border-dashed border-slate-200 space-y-3">
          <Mic className="w-10 h-10 text-slate-300 mx-auto" />
          <div>
            <p className="font-semibold text-slate-700 text-sm">Ready to begin your mock interview?</p>
            <p className="text-slate-400 mt-1">Configure your target role and difficulty above, then click "Start New Interview Session".</p>
          </div>
        </div>
      ) : filteredQuestions.length === 0 ? (
        <div className="p-8 text-center text-xs text-slate-400 bg-white rounded-2xl border border-dashed border-slate-200">
          No questions match the "{filterType}" filter. Choose "All" to view all questions.
        </div>
      ) : viewMode === 'single' ? (
        /* SINGLE QUESTION FOCUS MODE (Clean 1-question-at-a-time flow) */
        (() => {
          const q = currentQ;
          const qText = typeof q === 'string' ? q : q.question || 'Interview Question';
          const qCategory = typeof q === 'object' ? q.category || q.type || 'Technical' : 'Technical';
          const qType = typeof q === 'object' ? q.type || 'technical' : 'technical';
          const fb = feedback[qText];
          const hasAnswered = !!fb;

          return (
            <div className="bg-white rounded-2xl p-6 sm:p-8 border border-slate-200 shadow-md space-y-6">
              {/* Top Question Header */}
              <div className="flex items-start justify-between gap-4 border-b border-slate-100 pb-4">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-mono px-2.5 py-0.5 rounded-full bg-indigo-100 text-indigo-700 font-bold">
                      Question {currentIndex + 1} of {filteredQuestions.length}
                    </span>
                    <span className={`text-[10px] font-semibold px-2.5 py-0.5 rounded-full ${
                      qType.toLowerCase() === 'hr' ? 'bg-purple-100 text-purple-700' : 'bg-slate-100 text-slate-600'
                    }`}>
                      {qCategory}
                    </span>
                  </div>
                  <h3 className="text-base sm:text-lg font-bold text-slate-900 leading-snug pt-1">
                    {qText}
                  </h3>
                </div>

                {fb && (
                  <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 font-bold text-sm flex-shrink-0 shadow-sm">
                    <Award className="w-4 h-4 text-emerald-600" />
                    <span>{fb.score} / 10</span>
                  </div>
                )}
              </div>

              {/* Input Area */}
              {!fb ? (
                <div className="space-y-3">
                  <label className="block text-xs font-bold text-slate-700">Your Answer:</label>
                  <textarea
                    rows="6"
                    value={answers[qText] || ''}
                    onChange={(e) => setAnswers({ ...answers, [qText]: e.target.value })}
                    placeholder="Structure your answer clearly. Explain your thought process, real-world examples, and specific technical decisions..."
                    className="w-full p-4 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 resize-none leading-relaxed text-slate-800"
                  />
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 pt-1">
                    <span className="text-[11px] text-slate-400">
                      Word count: <strong className="text-slate-600">{(answers[qText] || '').split(/\s+/).filter(Boolean).length}</strong> words
                    </span>
                    <button
                      onClick={() => handleSubmitAnswer(qText)}
                      disabled={submitting[qText] || !answers[qText]?.trim()}
                      className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold text-xs shadow-md shadow-indigo-100 transition flex items-center justify-center gap-2"
                    >
                      {submitting[qText] ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 text-amber-300" />}
                      <span>{submitting[qText] ? 'AI is grading your answer...' : 'Submit Answer for AI Evaluation'}</span>
                    </button>
                  </div>
                </div>
              ) : (
                /* Feedback View */
                <div className="space-y-4 pt-2 text-xs">
                  <div className="p-4 rounded-xl bg-slate-50 border border-slate-200/80 text-slate-700 space-y-1">
                    <span className="text-[11px] font-bold text-slate-500 uppercase tracking-wider block">Your Submitted Answer:</span>
                    <p className="whitespace-pre-line leading-relaxed">{fb.answer}</p>
                  </div>

                  {fb.ai_feedback && (
                    <div className="space-y-3">
                      {fb.ai_feedback.detailed_critique && (
                        <div className="p-4 rounded-xl bg-indigo-50/70 border border-indigo-200 text-indigo-950 space-y-1">
                          <span className="font-bold text-indigo-900 flex items-center gap-1.5">
                            <Sparkles className="w-3.5 h-3.5 text-indigo-600" /> Detailed AI Critique:
                          </span>
                          <p className="leading-relaxed">{fb.ai_feedback.detailed_critique}</p>
                        </div>
                      )}

                      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                        <div className="p-4 rounded-xl bg-emerald-50/70 border border-emerald-200">
                          <span className="font-bold text-emerald-900 block mb-1.5 flex items-center gap-1.5">
                            <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" /> Key Strengths:
                          </span>
                          <ul className="list-disc list-inside text-emerald-900 space-y-1">
                            {(fb.ai_feedback.strengths || []).map((s, i) => (
                              <li key={i}>{s}</li>
                            ))}
                          </ul>
                        </div>
                        <div className="p-4 rounded-xl bg-rose-50/70 border border-rose-200">
                          <span className="font-bold text-rose-900 block mb-1.5 flex items-center gap-1.5">
                            <AlertTriangle className="w-3.5 h-3.5 text-rose-600" /> Weaknesses / Gaps:
                          </span>
                          <ul className="list-disc list-inside text-rose-900 space-y-1">
                            {(fb.ai_feedback.weaknesses || ['Review edge cases and quantify technical outcomes.']).map((w, i) => (
                              <li key={i}>{w}</li>
                            ))}
                          </ul>
                        </div>
                        <div className="p-4 rounded-xl bg-amber-50/70 border border-amber-200">
                          <span className="font-bold text-amber-900 block mb-1.5 flex items-center gap-1.5">
                            <Target className="w-3.5 h-3.5 text-amber-600" /> Actionable Improvements:
                          </span>
                          <ul className="list-disc list-inside text-amber-900 space-y-1">
                            {(fb.ai_feedback.improvement_suggestions || []).map((s, i) => (
                              <li key={i}>{s}</li>
                            ))}
                          </ul>
                        </div>
                      </div>
                    </div>
                  )}
                </div>
              )}

              {/* Navigation Footer (Previous / Next Question) */}
              <div className="flex items-center justify-between border-t border-slate-100 pt-4">
                <button
                  onClick={() => setCurrentIndex(Math.max(0, currentIndex - 1))}
                  disabled={currentIndex === 0}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-40 text-xs font-semibold flex items-center gap-1.5 transition"
                >
                  <ArrowLeft className="w-3.5 h-3.5" />
                  <span>Previous</span>
                </button>

                <div className="flex items-center gap-1">
                  {filteredQuestions.map((_, dotIdx) => {
                    const isDotAnswered = !!feedback[typeof filteredQuestions[dotIdx] === 'string' ? filteredQuestions[dotIdx] : filteredQuestions[dotIdx].question];
                    return (
                      <button
                        key={dotIdx}
                        onClick={() => setCurrentIndex(dotIdx)}
                        className={`w-3 h-3 rounded-full transition-all ${
                          dotIdx === currentIndex
                            ? 'bg-indigo-600 ring-2 ring-indigo-200 scale-110'
                            : isDotAnswered
                            ? 'bg-emerald-500'
                            : 'bg-slate-200 hover:bg-slate-300'
                        }`}
                        title={`Go to Question ${dotIdx + 1}${isDotAnswered ? ' (Answered)' : ''}`}
                      />
                    );
                  })}
                </div>

                <button
                  onClick={() => setCurrentIndex(Math.min(filteredQuestions.length - 1, currentIndex + 1))}
                  disabled={currentIndex >= filteredQuestions.length - 1}
                  className="px-4 py-2 rounded-xl bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-40 text-xs font-semibold flex items-center gap-1.5 transition"
                >
                  <span>Next</span>
                  <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          );
        })()
      ) : (
        /* ALL QUESTIONS EXPANDED LIST VIEW */
        <div className="space-y-4">
          {filteredQuestions.map((q, idx) => {
            const qText = typeof q === 'string' ? q : q.question || 'Interview Question';
            const qCategory = typeof q === 'object' ? q.category || q.type || 'Technical' : 'Technical';
            const qType = typeof q === 'object' ? q.type || 'technical' : 'technical';
            const fb = feedback[qText];

            return (
              <div key={idx} className="bg-white rounded-2xl p-6 border border-slate-200/80 shadow-sm hover:border-indigo-200 transition space-y-4">
                <div className="flex items-start justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-bold">Q{idx + 1} • {qCategory}</span>
                      <span className={`text-[10px] font-semibold px-2 py-0.5 rounded ${qType === 'hr' ? 'bg-purple-50 text-purple-700' : 'bg-slate-100 text-slate-600'}`}>
                        {qType === 'hr' ? 'HR / Behavioral' : 'Technical'}
                      </span>
                    </div>
                    <h3 className="text-sm font-bold text-slate-900 leading-snug">{qText}</h3>
                  </div>
                  {fb && (
                    <div className="flex items-center gap-2 px-3 py-1.5 rounded-xl bg-emerald-50 border border-emerald-200 text-emerald-800 font-bold text-xs flex-shrink-0">
                      <Award className="w-4 h-4 text-emerald-600" />
                      <span>{fb.score} / 10</span>
                    </div>
                  )}
                </div>

                {!fb ? (
                  <div className="space-y-2">
                    <textarea
                      rows="4"
                      value={answers[qText] || ''}
                      onChange={(e) => setAnswers({ ...answers, [qText]: e.target.value })}
                      placeholder="Type your answer here..."
                      className="w-full p-3 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 resize-none leading-relaxed"
                    />
                    <div className="flex justify-between items-center">
                      <span className="text-[10px] text-slate-400">{(answers[qText] || '').split(' ').filter(Boolean).length} words</span>
                      <button
                        onClick={() => handleSubmitAnswer(qText)}
                        disabled={submitting[qText] || !answers[qText]?.trim()}
                        className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold text-xs shadow-sm transition flex items-center gap-1.5"
                      >
                        {submitting[qText] ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : null}
                        {submitting[qText] ? 'Evaluating...' : 'Submit for Grading'}
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="space-y-3 pt-2 border-t border-slate-100 text-xs">
                    <div className="p-3 rounded-xl bg-slate-50 text-slate-700">
                      <strong className="text-slate-800 block mb-0.5">Your Answer:</strong>
                      {fb.answer}
                    </div>

                    {fb.ai_feedback && (
                      <div className="space-y-2">
                        {fb.ai_feedback.detailed_critique && (
                          <div className="p-3 rounded-xl bg-indigo-50 border border-indigo-100 text-indigo-900">
                            <strong className="block mb-0.5">AI Critique:</strong>
                            {fb.ai_feedback.detailed_critique}
                          </div>
                        )}
                        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                          <div className="p-3 rounded-xl bg-emerald-50/60 border border-emerald-100">
                            <span className="font-bold text-emerald-800 block mb-1">Strengths:</span>
                            <ul className="list-disc list-inside text-emerald-900 space-y-0.5">
                              {(fb.ai_feedback.strengths || []).map((s, i) => <li key={i}>{s}</li>)}
                            </ul>
                          </div>
                          <div className="p-3 rounded-xl bg-rose-50/60 border border-rose-100">
                            <span className="font-bold text-rose-800 block mb-1">Weaknesses / Gaps:</span>
                            <ul className="list-disc list-inside text-rose-900 space-y-0.5">
                              {(fb.ai_feedback.weaknesses || ['Elaborate further on concrete outcomes.']).map((w, i) => <li key={i}>{w}</li>)}
                            </ul>
                          </div>
                          <div className="p-3 rounded-xl bg-amber-50/60 border border-amber-100">
                            <span className="font-bold text-amber-800 block mb-1">Improvements:</span>
                            <ul className="list-disc list-inside text-amber-900 space-y-0.5">
                              {(fb.ai_feedback.improvement_suggestions || []).map((s, i) => <li key={i}>{s}</li>)}
                            </ul>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {/* Final Score Summary Card */}
      {feedbackSummary && feedbackSummary.answered_questions > 0 && (
        <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="font-bold text-sm text-slate-900">Performance Diagnostic Summary</h3>
            <span className="text-xs font-semibold px-2.5 py-1 rounded-full bg-indigo-50 text-indigo-700">
              {feedbackSummary.answered_questions} of {feedbackSummary.total_questions} Questions Evaluated
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-center">
            <div className="p-4 rounded-xl bg-indigo-50 border border-indigo-100">
              <div className="text-3xl font-extrabold text-indigo-600">{feedbackSummary.average_score}</div>
              <div className="text-[11px] font-bold text-slate-500 uppercase mt-1">Average Score / 10</div>
            </div>
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-100">
              <div className="text-3xl font-extrabold text-emerald-600">{feedbackSummary.answered_questions}</div>
              <div className="text-[11px] font-bold text-slate-500 uppercase mt-1">Completed Answers</div>
            </div>
            <div className="p-4 rounded-xl bg-slate-50 border border-slate-100">
              <div className="text-3xl font-extrabold text-slate-700">{feedbackSummary.total_questions}</div>
              <div className="text-[11px] font-bold text-slate-500 uppercase mt-1">Total Questions</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
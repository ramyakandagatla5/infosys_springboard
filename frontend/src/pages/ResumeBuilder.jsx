import React, { useState, useEffect } from 'react';
import {
  FileText,
  Sparkles,
  Copy,
  Download,
  RefreshCw,
  Mail,
  Phone,
  MapPin,
  Linkedin,
  Github,
  Globe,
  AlertCircle,
  CheckCircle2
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

const TABS = [
  { id: 'resume', label: '✨ Tailor Resume for Role' },
  { id: 'coverletter', label: '✍️ AI Cover Letter Generator' },
  { id: 'cv', label: '🎓 Full CV Generator & PDF Exporter' }
];

export default function ResumeBuilder({ selectedInternship }) {
  const { profile, user } = useAuth();
  const initialRole =
    selectedInternship?.role ||
    profile?.target_job_role ||
    profile?.preferred_role ||
    'AI Engineer Intern';

  const [activeTab, setActiveTab] = useState('resume');
  const [targetRole, setTargetRole] = useState(initialRole);
  const [jobDescription, setJobDescription] = useState('');
  const [companyName, setCompanyName] = useState(selectedInternship?.company_name || 'TechCorp Innovations');
  const [letterTone, setLetterTone] = useState('Professional & Polished');
  const [generating, setGenerating] = useState(false);
  const [exportingPdf, setExportingPdf] = useState(false);
  const [copied, setCopied] = useState(false);
  const [toastMsg, setToastMsg] = useState('');
  const [errorMsg, setErrorMsg] = useState('');

  // Dynamic tailored resume state from backend
  const [tailoredSummary, setTailoredSummary] = useState('');
  const [keywords, setKeywords] = useState([]);
  const [impactBullets, setImpactBullets] = useState([]);

  // Cover letter state
  const [coverLetterContent, setCoverLetterContent] = useState('');

  // Full CV state from backend
  const [cvData, setCvData] = useState(null);
  const [loadingCv, setLoadingCv] = useState(true);

  useEffect(() => {
    if (selectedInternship) {
      if (selectedInternship.role) setTargetRole(selectedInternship.role);
      if (selectedInternship.company_name) setCompanyName(selectedInternship.company_name);
    }
  }, [selectedInternship]);

  useEffect(() => {
    loadInitialCvAndTailor();
  }, []);

  const showToast = (msg) => {
    setToastMsg(msg);
    setTimeout(() => setToastMsg(''), 4000);
  };

  const loadInitialCvAndTailor = async () => {
    setLoadingCv(true);
    setErrorMsg('');
    try {
      const cv = await api.getCvData();
      setCvData(cv);
      const roleToUse =
        selectedInternship?.role ||
        cv?.target_role ||
        profile?.target_job_role ||
        'Software Engineer Intern';
      setTargetRole(roleToUse);
      // Automatically tailor initial preview to the user's real resume & role
      const tailored = await api.tailorResume({
        target_role: roleToUse,
        job_description: ''
      });
      setTailoredSummary(tailored.tailored_summary || '');
      setKeywords(tailored.ats_keywords || []);
      setImpactBullets(tailored.impact_bullets || []);
    } catch (err) {
      setErrorMsg(err.message || 'Unable to load resume data.');
    } finally {
      setLoadingCv(false);
    }
  };

  const handleGenerateTailoredResume = async () => {
    if (!targetRole.trim()) return;
    setGenerating(true);
    setErrorMsg('');
    try {
      const res = await api.tailorResume({
        target_role: targetRole.trim(),
        job_description: jobDescription.trim()
      });
      setTailoredSummary(res.tailored_summary || '');
      setKeywords(res.ats_keywords || []);
      setImpactBullets(res.impact_bullets || []);
      showToast(`Tailored resume sections generated for "${res.target_role}"!`);
    } catch (err) {
      setErrorMsg(err.message || 'Failed to generate tailored resume.');
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerateCoverLetter = async () => {
    if (!companyName.trim() || !targetRole.trim()) return;
    setGenerating(true);
    setErrorMsg('');
    try {
      const res = await api.generateCustomCoverLetter({
        company_name: companyName.trim(),
        target_role: targetRole.trim(),
        letter_tone: letterTone,
        job_description: jobDescription.trim()
      });
      setCoverLetterContent(res.cover_letter || '');
      showToast(`Cover letter generated for ${companyName.trim()}!`);
    } catch (err) {
      setErrorMsg(err.message || 'Failed to generate cover letter.');
    } finally {
      setGenerating(false);
    }
  };

  const handleExportPdf = async (mode) => {
    setExportingPdf(true);
    setErrorMsg('');
    try {
      const fname = await api.exportBuilderPdf({
        mode,
        target_role: targetRole,
        tailored_summary: tailoredSummary,
        ats_keywords: keywords,
        impact_bullets: impactBullets,
        cover_letter_text: coverLetterContent,
        company_name: companyName
      });
      showToast(`Downloaded ${fname} successfully!`);
    } catch (err) {
      setErrorMsg(err.message || 'PDF export failed.');
    } finally {
      setExportingPdf(false);
    }
  };

  const handleCopy = (text) => {
    if (!text) return;
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleDownloadTxt = (content, filename) => {
    if (!content) return;
    const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const buildFullTailoredText = () => {
    const name = cvData?.full_name || user?.full_name || 'Candidate';
    return [
      `${name} — Tailored Resume for ${targetRole}`,
      cvData?.email ? `Contact: ${[cvData.email, cvData.phone, cvData.location].filter(Boolean).join(' | ')}` : '',
      '\nPROFESSIONAL SUMMARY\n' + tailoredSummary,
      '\nATS CORE KEYWORDS & COMPETENCIES\n' + keywords.join(', '),
      '\nOPTIMIZED IMPACT HIGHLIGHTS (STAR FORMAT)\n' + impactBullets.map((b) => `• ${b}`).join('\n')
    ]
      .filter(Boolean)
      .join('\n');
  };

  const buildFullCvText = () => {
    if (!cvData) return '';
    const lines = [
      cvData.full_name || user?.full_name || '',
      [cvData.email, cvData.phone, cvData.location].filter(Boolean).join(' | '),
      cvData.target_role ? `Target Role: ${cvData.target_role}` : '',
      cvData.summary ? `\nPROFESSIONAL SUMMARY\n${cvData.summary}` : '',
      cvData.technical_skills?.length ? `\nTECHNICAL SKILLS\n${cvData.technical_skills.join(', ')}` : '',
      cvData.soft_skills?.length ? `\nSOFT SKILLS\n${cvData.soft_skills.join(', ')}` : '',
      cvData.education?.length
        ? `\nEDUCATION\n` +
          cvData.education.map((e) => `• ${e.degree || ''} - ${e.institution || e.university || ''} ${e.graduation_year || ''}`).join('\n')
        : '',
      cvData.projects?.length
        ? `\nPROJECTS\n` +
          cvData.projects.map((p) => `• ${p.title || 'Project'}: ${p.description || ''}`).join('\n')
        : '',
      cvData.experience?.length
        ? `\nEXPERIENCE\n` +
          cvData.experience.map((e) => `• ${e.role || ''} at ${e.company || ''}: ${e.description || ''}`).join('\n')
        : '',
      cvData.certifications?.length ? `\nCERTIFICATIONS\n${cvData.certifications.map((c) => `• ${c}`).join('\n')}` : '',
      cvData.achievements?.length ? `\nACHIEVEMENTS\n${cvData.achievements.map((a) => `• ${a}`).join('\n')}` : ''
    ];
    return lines.filter(Boolean).join('\n');
  };

  return (
    <div className="space-y-6">
      {/* 3 Top Sub-tabs Bar */}
      <div className="bg-white rounded-2xl p-1.5 border border-slate-200 shadow-2xs flex items-center gap-2 overflow-x-auto">
        {TABS.map((t) => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`px-5 py-2.5 rounded-xl text-xs font-bold transition-all whitespace-nowrap ${
              activeTab === t.id
                ? 'bg-indigo-50/90 text-indigo-700 shadow-xs border border-indigo-200/80'
                : 'text-slate-600 hover:text-slate-900 hover:bg-slate-50 border border-transparent'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {errorMsg && (
        <div className="p-3.5 rounded-2xl bg-rose-50 border border-rose-200 text-rose-700 text-xs font-medium flex items-center gap-2">
          <AlertCircle className="w-4 h-4 flex-shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* TAB 1: Tailor Resume for Role */}
      {activeTab === 'resume' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          {/* Left Form */}
          <div className="lg:col-span-5 bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-5">
            <h3 className="font-extrabold text-sm text-slate-900 tracking-tight">
              Target Role & Job Description
            </h3>

            <div className="space-y-4 text-xs">
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Target Internship / Job Role:</label>
                <input
                  type="text"
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  placeholder="e.g. AI Engineer Intern, Full Stack Developer"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Job Description or Keywords (Optional):</label>
                <textarea
                  rows="6"
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste job description or requirements here to optimize your actual resume for specific ATS keywords..."
                  className="w-full p-3.5 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 resize-none text-slate-800 font-medium leading-relaxed"
                ></textarea>
              </div>

              <button
                onClick={handleGenerateTailoredResume}
                disabled={generating || !targetRole.trim()}
                className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-indigo-100 transition flex items-center justify-center gap-2"
              >
                {generating ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Sparkles className="w-4 h-4 fill-amber-300 text-amber-300" />}
                <span>{generating ? 'Tailoring From Your Resume...' : '⚡ Generate Tailored Resume'}</span>
              </button>
            </div>
          </div>

          {/* Right Column: Tailored Resume Sections with Download & PDF Options */}
          <div className="lg:col-span-7 bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
              <div>
                <h3 className="font-extrabold text-sm text-slate-900 tracking-tight flex items-center gap-2">
                  <span>🎯</span> Tailored Resume Sections
                </h3>
                <p className="text-[11px] text-slate-400 mt-0.5">
                  Personalized for <strong className="text-slate-700">{cvData?.full_name || user?.full_name}</strong> targeting <strong className="text-indigo-700">{targetRole}</strong>
                </p>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <button
                  onClick={() => handleCopy(buildFullTailoredText())}
                  disabled={!tailoredSummary}
                  className="px-3 py-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-50 text-xs font-bold transition flex items-center gap-1.5"
                >
                  <Copy className="w-3.5 h-3.5" />
                  <span>{copied ? 'Copied!' : 'Copy All'}</span>
                </button>
                <button
                  onClick={() =>
                    handleDownloadTxt(
                      buildFullTailoredText(),
                      `${(cvData?.full_name || 'Resume').replace(/\s+/g, '_')}_Tailored_${targetRole.replace(/\s+/g, '_')}.txt`
                    )
                  }
                  disabled={!tailoredSummary}
                  className="px-3 py-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-50 text-xs font-bold transition flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download .txt</span>
                </button>
                <button
                  onClick={() => handleExportPdf('tailored')}
                  disabled={exportingPdf || !tailoredSummary}
                  className="px-3.5 py-1.5 rounded-lg bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-bold transition flex items-center gap-1.5 shadow-xs"
                >
                  {exportingPdf ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Download className="w-3.5 h-3.5" />}
                  <span>Download PDF</span>
                </button>
              </div>
            </div>

            {loadingCv ? (
              <div className="py-12 text-center text-xs text-slate-400">
                <RefreshCw className="w-5 h-5 animate-spin text-indigo-600 mx-auto mb-2" />
                Generating role-tailored sections from your resume...
              </div>
            ) : (
              <>
                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-slate-900">Tailored Professional Summary:</h4>
                  <div className="p-4 rounded-2xl bg-slate-50/80 border border-slate-200 text-xs text-slate-700 leading-relaxed font-medium">
                    {tailoredSummary || 'Click Generate Tailored Resume to create your role-specific summary.'}
                  </div>
                </div>

                <div className="space-y-2">
                  <h4 className="text-xs font-bold text-slate-900">ATS Recommended Keywords & Core Competencies:</h4>
                  <div className="flex flex-wrap gap-1.5">
                    {keywords.map((kw, idx) => (
                      <span
                        key={idx}
                        className="px-3 py-1 rounded-lg text-xs font-bold bg-emerald-50 text-emerald-800 border border-emerald-200/70"
                      >
                        {kw}
                      </span>
                    ))}
                  </div>
                </div>

                <div className="space-y-2 pt-2 border-t border-slate-100">
                  <h4 className="text-xs font-bold text-slate-900">Optimized Impact Bullets (STAR Format):</h4>
                  <ul className="space-y-2 text-xs text-slate-700">
                    {impactBullets.map((bullet, idx) => (
                      <li key={idx} className="flex items-start gap-2 leading-relaxed">
                        <span className="text-indigo-600 font-bold">•</span>
                        <span>{bullet}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: AI Cover Letter Generator */}
      {activeTab === 'coverletter' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-5 bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-5">
            <h3 className="font-extrabold text-sm text-slate-900 tracking-tight">
              Cover Letter Parameters
            </h3>

            <div className="space-y-4 text-xs">
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Company Name:</label>
                <input
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="TechCorp Innovations"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Target Role:</label>
                <input
                  type="text"
                  value={targetRole}
                  onChange={(e) => setTargetRole(e.target.value)}
                  placeholder="Target Role"
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Letter Tone:</label>
                <select
                  value={letterTone}
                  onChange={(e) => setLetterTone(e.target.value)}
                  className="w-full px-3.5 py-2.5 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-bold"
                >
                  <option value="Professional & Polished">Professional & Polished</option>
                  <option value="Enthusiastic & Modern">Enthusiastic & Modern</option>
                  <option value="Technical & Detailed">Technical & Detailed</option>
                </select>
              </div>

              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Job Description / Context (Optional):</label>
                <textarea
                  rows="4"
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste any company mission points or specific requirements..."
                  className="w-full p-3.5 bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 resize-none text-slate-800 font-medium leading-relaxed"
                ></textarea>
              </div>

              <button
                onClick={handleGenerateCoverLetter}
                disabled={generating || !companyName.trim() || !targetRole.trim()}
                className="w-full py-3 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-indigo-100 transition flex items-center justify-center gap-2"
              >
                {generating ? <RefreshCw className="w-4 h-4 animate-spin" /> : <span>🔥 Generate Custom Cover Letter</span>}
              </button>
            </div>
          </div>

          <div className="lg:col-span-7 bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
              <h3 className="font-extrabold text-sm text-slate-900 tracking-tight flex items-center gap-2">
                <span>📄</span> Live Cover Letter Editor
              </h3>
              <div className="flex items-center gap-2">
                <button
                  onClick={() => handleCopy(coverLetterContent)}
                  disabled={!coverLetterContent}
                  className="px-3 py-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-50 text-xs font-bold transition flex items-center gap-1.5"
                >
                  <Copy className="w-3.5 h-3.5" />
                  <span>{copied ? 'Copied' : 'Copy'}</span>
                </button>
                <button
                  onClick={() => handleDownloadTxt(coverLetterContent, `Cover_Letter_${companyName.replace(/\s+/g, '_')}.txt`)}
                  disabled={!coverLetterContent}
                  className="px-3 py-1.5 rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50 disabled:opacity-50 text-xs font-bold transition flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>.txt</span>
                </button>
                <button
                  onClick={() => handleExportPdf('cover_letter')}
                  disabled={exportingPdf || !coverLetterContent}
                  className="px-3.5 py-1.5 rounded-lg bg-indigo-600 text-white hover:bg-indigo-700 disabled:opacity-50 text-xs font-bold transition flex items-center gap-1.5"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Download PDF</span>
                </button>
              </div>
            </div>

            <textarea
              rows="16"
              value={coverLetterContent}
              placeholder={`Click "Generate Custom Cover Letter" to craft a personalized letter for ${companyName}...`}
              onChange={(e) => setCoverLetterContent(e.target.value)}
              className="w-full p-4 text-xs font-mono bg-slate-50/70 border border-slate-200 rounded-2xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 resize-none leading-relaxed text-slate-800"
            />
          </div>
        </div>
      )}

      {/* TAB 3: Full CV Generator & PDF Exporter */}
      {activeTab === 'cv' && (
        <div className="bg-white rounded-3xl p-8 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-4 border-b border-slate-100">
            <div>
              <h3 className="font-extrabold text-sm text-slate-900 tracking-tight">
                🎓 Full Curriculum Vitae Generator & PDF Exporter
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">
                Live CV compiled from {cvData?.full_name || user?.full_name}'s database profile and parsed resume
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={loadInitialCvAndTailor}
                className="px-3.5 py-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-700 font-bold text-xs transition flex items-center gap-1.5"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                <span>Refresh Data</span>
              </button>
              <button
                onClick={() =>
                  handleDownloadTxt(
                    buildFullCvText(),
                    `${(cvData?.full_name || 'Candidate').replace(/\s+/g, '_')}_Full_CV.txt`
                  )
                }
                disabled={!cvData}
                className="px-3.5 py-2 rounded-xl border border-slate-200 hover:bg-slate-50 text-slate-700 font-bold text-xs transition flex items-center gap-1.5"
              >
                <Download className="w-3.5 h-3.5" />
                <span>Download .txt</span>
              </button>
              <button
                onClick={() => handleExportPdf('cv')}
                disabled={exportingPdf || !cvData}
                className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-indigo-100 transition flex items-center gap-2"
              >
                {exportingPdf ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Download className="w-4 h-4" />}
                <span>{exportingPdf ? 'Building PDF...' : 'Export CV as PDF'}</span>
              </button>
            </div>
          </div>

          {loadingCv || !cvData ? (
            <div className="py-12 text-center text-xs text-slate-400">
              <RefreshCw className="w-5 h-5 animate-spin text-indigo-600 mx-auto mb-2" />
              Compiling your Curriculum Vitae...
            </div>
          ) : (
            /* Live A4 Document Preview Card */
            <div className="max-w-4xl mx-auto rounded-2xl border border-slate-200 bg-white p-8 sm:p-10 shadow-sm space-y-6 text-xs text-slate-700">
              {/* CV Header */}
              <div className="border-b-2 border-indigo-600 pb-4 space-y-1.5">
                <h1 className="text-2xl font-extrabold text-slate-900 tracking-tight">
                  {cvData.full_name}
                </h1>
                {(targetRole || cvData.target_role) && (
                  <p className="text-xs font-bold text-indigo-700 uppercase tracking-wider">
                    {targetRole || cvData.target_role}
                  </p>
                )}
                <div className="flex flex-wrap items-center gap-3 text-[11px] text-slate-500 pt-1">
                  {cvData.email && <span className="flex items-center gap-1"><Mail className="w-3 h-3" /> {cvData.email}</span>}
                  {cvData.phone && <span className="flex items-center gap-1"><Phone className="w-3 h-3" /> {cvData.phone}</span>}
                  {cvData.location && <span className="flex items-center gap-1"><MapPin className="w-3 h-3" /> {cvData.location}</span>}
                  {cvData.linkedin_url && <span className="flex items-center gap-1 text-indigo-600"><Linkedin className="w-3 h-3" /> LinkedIn</span>}
                  {cvData.github_url && <span className="flex items-center gap-1"><Github className="w-3 h-3" /> GitHub</span>}
                  {cvData.portfolio_url && <span className="flex items-center gap-1"><Globe className="w-3 h-3" /> Portfolio</span>}
                </div>
              </div>

              {/* Summary */}
              {cvData.summary && (
                <div className="space-y-1.5">
                  <h4 className="font-extrabold text-indigo-700 uppercase tracking-wider text-[11px]">Professional Summary</h4>
                  <p className="leading-relaxed text-slate-700">{cvData.summary}</p>
                </div>
              )}

              {/* Skills */}
              {(cvData.technical_skills?.length > 0 || cvData.soft_skills?.length > 0) && (
                <div className="space-y-2">
                  <h4 className="font-extrabold text-indigo-700 uppercase tracking-wider text-[11px]">Technical & Core Skills</h4>
                  {cvData.technical_skills?.length > 0 && (
                    <div className="flex flex-wrap gap-1.5">
                      {cvData.technical_skills.map((s, idx) => (
                        <span key={idx} className="px-2.5 py-0.5 rounded-md bg-slate-100 text-slate-800 font-semibold text-[11px]">
                          {s}
                        </span>
                      ))}
                    </div>
                  )}
                  {cvData.soft_skills?.length > 0 && (
                    <p className="text-[11px] text-slate-600">
                      <strong className="text-slate-800">Soft Skills:</strong> {cvData.soft_skills.join(', ')}
                    </p>
                  )}
                </div>
              )}

              {/* Education */}
              {cvData.education?.length > 0 && (
                <div className="space-y-2">
                  <h4 className="font-extrabold text-indigo-700 uppercase tracking-wider text-[11px]">Education</h4>
                  <div className="space-y-2">
                    {cvData.education.map((edu, idx) => (
                      <div key={idx} className="flex justify-between items-start">
                        <div>
                          <div className="font-bold text-slate-900">{edu.degree || 'Degree'}</div>
                          <div className="text-slate-600">{edu.institution || edu.university || ''}</div>
                        </div>
                        <div className="text-right text-[11px] text-slate-500">
                          {edu.graduation_year && <div>{edu.graduation_year}</div>}
                          {edu.gpa && <div>GPA: {edu.gpa}</div>}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Experience */}
              {cvData.experience?.length > 0 && (
                <div className="space-y-2">
                  <h4 className="font-extrabold text-indigo-700 uppercase tracking-wider text-[11px]">Experience & Internships</h4>
                  <div className="space-y-3">
                    {cvData.experience.map((exp, idx) => (
                      <div key={idx}>
                        <div className="flex justify-between font-bold text-slate-900">
                          <span>{exp.role || 'Role'} {exp.company ? `— ${exp.company}` : ''}</span>
                          <span className="text-slate-400 font-normal">{exp.duration || ''}</span>
                        </div>
                        {exp.description && <p className="text-slate-600 mt-0.5 leading-relaxed">• {exp.description}</p>}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Projects */}
              {cvData.projects?.length > 0 && (
                <div className="space-y-2">
                  <h4 className="font-extrabold text-indigo-700 uppercase tracking-wider text-[11px]">Projects</h4>
                  <div className="space-y-2.5">
                    {cvData.projects.map((p, idx) => (
                      <div key={idx}>
                        <div className="font-bold text-slate-900">
                          {p.title || `Project ${idx + 1}`}
                          {p.technologies?.length > 0 && (
                            <span className="font-normal text-indigo-600 ml-1.5">({p.technologies.join(', ')})</span>
                          )}
                        </div>
                        {p.description && <p className="text-slate-600 mt-0.5 leading-relaxed">• {p.description}</p>}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Certifications & Achievements */}
              {(cvData.certifications?.length > 0 || cvData.achievements?.length > 0) && (
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2 border-t border-slate-100">
                  {cvData.certifications?.length > 0 && (
                    <div>
                      <h4 className="font-extrabold text-indigo-700 uppercase tracking-wider text-[11px] mb-1">Certifications</h4>
                      <ul className="space-y-1">
                        {cvData.certifications.map((c, i) => <li key={i}>• {c}</li>)}
                      </ul>
                    </div>
                  )}
                  {cvData.achievements?.length > 0 && (
                    <div>
                      <h4 className="font-extrabold text-indigo-700 uppercase tracking-wider text-[11px] mb-1">Achievements</h4>
                      <ul className="space-y-1">
                        {cvData.achievements.map((a, i) => <li key={i}>• {a}</li>)}
                      </ul>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Toast Notification */}
      {toastMsg && (
        <div className="fixed bottom-8 right-24 z-50 p-4 bg-white rounded-2xl shadow-2xl border border-slate-100 flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-emerald-50 text-emerald-600 flex items-center justify-center font-bold">
            <CheckCircle2 className="w-4 h-4" />
          </div>
          <div>
            <h5 className="font-extrabold text-xs text-slate-900 leading-tight">Resume & CV Builder</h5>
            <p className="text-[11px] text-slate-500 mt-0.5">{toastMsg}</p>
          </div>
          <button onClick={() => setToastMsg('')} className="text-slate-400 hover:text-slate-600 text-xs ml-2">✕</button>
        </div>
      )}
    </div>
  );
}

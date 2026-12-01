import React, { useState, useEffect, useRef } from 'react';
import {
  FileText, Upload, Sparkles, CheckCircle2, AlertTriangle, Mail,
  Phone, MapPin, Linkedin, Github, Code, BookOpen, Briefcase,
  Award, User, Edit3, Save, X, RefreshCw, Eye
} from 'lucide-react';
import { api } from '../services/api';

const NA = 'Not found in uploaded resume';

export default function ResumeParser({ setActiveTab }) {
  const [resumes, setResumes] = useState([]);
  const [selectedResume, setSelectedResume] = useState(null);
  const [activeSubTab, setActiveSubTab] = useState('structured');
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [reviewing, setReviewing] = useState(false);
  const [review, setReview] = useState(null);
  const [uploadError, setUploadError] = useState('');
  const [uploadSuccess, setUploadSuccess] = useState('');
  const fileInputRef = useRef(null);

  useEffect(() => {
    loadResumes();
  }, []);

  const loadResumes = async () => {
    setLoading(true);
    try {
      const list = await api.listResumes();
      setResumes(list || []);
      if (list && list.length > 0) {
        setSelectedResume(list[0]);
        loadReview(list[0].id);
      }
    } catch {}
    setLoading(false);
  };

  const loadReview = async (resumeId) => {
    try {
      const r = await api.reviewResume(resumeId);
      setReview(r);
    } catch {
      setReview(null);
    }
  };

  const handleFileUpload = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    setUploadError('');
    setUploadSuccess('');
    try {
      const uploaded = await api.uploadResume(file);
      setUploadSuccess('Resume uploaded and parsed successfully!');
      await loadResumes();
      setSelectedResume(uploaded);
      setReview(null);
      await loadReview(uploaded.id);
    } catch (err) {
      setUploadError(err.message || 'Upload failed. Please try again.');
    } finally {
      setUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleRequestReview = async () => {
    if (!selectedResume) return;
    setReviewing(true);
    try {
      const r = await api.reviewResume(selectedResume.id);
      setReview(r);
    } catch (err) {
      setUploadError(err.message || 'Review failed.');
    } finally {
      setReviewing(false);
    }
  };

  const extData = selectedResume?.extracted_data || {};

  const candidateName = extData.full_name || extData.candidate_name || null;
  const email = extData.email || null;
  const phone = extData.phone || null;
  const location = extData.address || null;
  const linkedin = extData.linkedin || null;
  const github = extData.github || null;
  const summary = extData.professional_summary || null;
  const skills = extData.technical_skills || extData.skills || [];
  const softSkills = extData.soft_skills || [];
  const projects = extData.projects || [];
  const experience = extData.work_experience || extData.experience || [];
  const education = extData.education || [];
  const certifications = extData.certifications || [];
  const internships = extData.internships || [];
  const achievements = extData.achievements || [];

  const atsScore = review?.ats_score || null;

  if (loading) {
    return (
      <div className="p-12 text-center text-xs text-slate-400">
        <RefreshCw className="w-6 h-6 animate-spin text-indigo-600 mx-auto mb-2" />
        Loading your resumes...
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-lg font-bold text-slate-900">Resume Parser & Candidate Profile</h2>
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-50 text-emerald-600 border border-emerald-200">AI Powered</span>
          </div>
          <p className="text-xs text-slate-500">Upload your resume to extract skills, education, experience, and more</p>
        </div>
        <div className="flex items-center gap-2">
          <input ref={fileInputRef} type="file" accept=".pdf,.docx,.doc" onChange={handleFileUpload} className="hidden" />
          <button
            onClick={() => fileInputRef.current?.click()}
            disabled={uploading}
            className="px-4 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white text-xs font-semibold shadow-sm transition flex items-center gap-1.5"
          >
            {uploading ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Upload className="w-4 h-4" />}
            <span>{uploading ? 'Uploading...' : resumes.length > 0 ? 'Re-upload Resume' : 'Upload Resume'}</span>
          </button>
          {resumes.length > 0 && (
            <button onClick={() => setActiveTab('matching')} className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 text-xs font-semibold transition">
              Job Matches →
            </button>
          )}
        </div>
      </div>

      {uploadSuccess && (
        <div className="p-3 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-700 font-medium flex items-center gap-2">
          <CheckCircle2 className="w-4 h-4" /> {uploadSuccess}
        </div>
      )}
      {uploadError && (
        <div className="p-3 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium flex items-center gap-2">
          <AlertTriangle className="w-4 h-4" /> {uploadError}
        </div>
      )}

      {resumes.length > 1 && (
        <div className="flex items-center gap-2 text-xs flex-wrap">
          <span className="font-semibold text-slate-600">Select version:</span>
          {resumes.map((r) => (
            <button
              key={r.id}
              onClick={() => { setSelectedResume(r); setReview(null); loadReview(r.id); }}
              className={`px-3 py-1 rounded-full border font-semibold transition ${selectedResume?.id === r.id ? 'bg-indigo-600 border-indigo-600 text-white' : 'bg-white border-slate-200 text-slate-600 hover:border-indigo-300'}`}
            >
              {r.filename.length > 25 ? r.filename.substring(0, 25) + '...' : r.filename}
            </button>
          ))}
        </div>
      )}

      {resumes.length === 0 && !uploading && (
        <div className="bg-white rounded-2xl p-12 border border-dashed border-slate-300 text-center space-y-4">
          <FileText className="w-12 h-12 text-slate-300 mx-auto" />
          <div>
            <h3 className="font-bold text-slate-700">No resume uploaded yet</h3>
            <p className="text-xs text-slate-500 mt-1">Upload your PDF or DOCX resume to extract and analyze your profile</p>
          </div>
          <button onClick={() => fileInputRef.current?.click()} className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 text-white font-semibold text-xs shadow-sm transition">
            Upload Resume Now
          </button>
        </div>
      )}

      {selectedResume && (
        <>
          {/* Profile Header */}
          <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 rounded-2xl p-6 text-white shadow-xl flex flex-col md:flex-row md:items-center justify-between gap-6">
            <div className="flex items-center gap-4">
              <div className="w-14 h-14 rounded-2xl bg-indigo-600 text-white font-extrabold text-lg flex items-center justify-center shadow-lg flex-shrink-0">
                {candidateName ? candidateName.charAt(0).toUpperCase() : <User className="w-7 h-7" />}
              </div>
              <div>
                <h3 className="text-xl font-bold tracking-tight text-white">
                  {candidateName || <span className="text-slate-400 italic text-base">{NA}</span>}
                </h3>
                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-300 mt-1">
                  {email && <span className="flex items-center gap-1"><Mail className="w-3.5 h-3.5 text-indigo-400" /> {email}</span>}
                  {phone && <span className="flex items-center gap-1"><Phone className="w-3.5 h-3.5 text-indigo-400" /> {phone}</span>}
                  {location && <span className="flex items-center gap-1"><MapPin className="w-3.5 h-3.5 text-indigo-400" /> {location}</span>}
                </div>
                <div className="flex items-center gap-3 mt-1 text-xs">
                  {linkedin && <a href={linkedin.startsWith('http') ? linkedin : `https://${linkedin}`} target="_blank" rel="noreferrer" className="flex items-center gap-1 text-blue-400 hover:text-blue-300"><Linkedin className="w-3.5 h-3.5" /> LinkedIn</a>}
                  {github && <a href={github.startsWith('http') ? github : `https://${github}`} target="_blank" rel="noreferrer" className="flex items-center gap-1 text-slate-300 hover:text-white"><Github className="w-3.5 h-3.5" /> GitHub</a>}
                </div>
              </div>
            </div>

            <div className="flex-shrink-0">
              {atsScore !== null ? (
                <div className="bg-white/10 backdrop-blur-md px-6 py-4 rounded-2xl border border-white/10 text-center">
                  <div className={`text-3xl font-extrabold leading-none ${atsScore >= 70 ? 'text-emerald-400' : atsScore >= 50 ? 'text-amber-400' : 'text-rose-400'}`}>
                    {Math.round(atsScore)}
                  </div>
                  <div className="text-[10px] font-bold text-slate-300 tracking-wider uppercase mt-1">ATS SCORE</div>
                </div>
              ) : (
                <button onClick={handleRequestReview} disabled={reviewing} className="px-4 py-2.5 rounded-xl bg-white/10 hover:bg-white/20 border border-white/20 text-white text-xs font-semibold transition flex items-center gap-1.5">
                  {reviewing ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5 text-amber-300" />}
                  <span>{reviewing ? 'Analyzing...' : 'Get ATS Score'}</span>
                </button>
              )}
            </div>
          </div>

          {/* Metrics */}
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            {[
              { label: 'Technical Skills', val: skills.length, color: 'text-indigo-600' },
              { label: 'Soft Skills', val: softSkills.length, color: 'text-purple-600' },
              { label: 'Projects', val: projects.length, color: 'text-emerald-600' },
              { label: 'Experience', val: experience.length, color: 'text-amber-600' },
              { label: 'Education', val: education.length, color: 'text-slate-700' },
            ].map((m) => (
              <div key={m.label} className="bg-white p-4 rounded-xl border border-slate-200 text-center">
                <div className={`text-2xl font-bold ${m.color}`}>{m.val}</div>
                <div className="text-[11px] font-semibold text-slate-500 mt-0.5">{m.label}</div>
              </div>
            ))}
          </div>

          {summary && (
            <div className="p-4 rounded-xl bg-indigo-50/80 border border-indigo-200 text-xs text-indigo-900">
              <strong className="block mb-1">Professional Summary</strong>{summary}
            </div>
          )}

          {review?.summary && (
            <div className="p-4 rounded-xl bg-amber-50/80 border border-amber-200 text-xs text-amber-900 flex items-start gap-2">
              <Sparkles className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
              <div><strong>ATS Insight: </strong>{review.summary}</div>
            </div>
          )}

          {/* Tabs */}
          <div className="border-b border-slate-200 flex items-center gap-4 text-xs font-semibold overflow-x-auto">
            {[
              { id: 'structured', label: 'Profile & Skills' },
              { id: 'experience', label: 'Experience & Projects' },
              { id: 'education', label: 'Education & Certs' },
              { id: 'ats', label: 'ATS Audit' },
              { id: 'raw', label: 'Raw Text' },
              { id: 'json', label: 'JSON Data' },
            ].map((tab) => (
              <button key={tab.id} onClick={() => setActiveSubTab(tab.id)} className={`pb-2.5 transition border-b-2 whitespace-nowrap ${activeSubTab === tab.id ? 'border-indigo-600 text-indigo-600' : 'border-transparent text-slate-500 hover:text-slate-800'}`}>
                {tab.label}
              </button>
            ))}
          </div>

          <div className="bg-white rounded-2xl p-6 border border-slate-200 shadow-sm">
            {/* PROFILE & SKILLS */}
            {activeSubTab === 'structured' && (
              <div className="space-y-6 text-xs">
                <div>
                  <h4 className="font-bold text-sm text-slate-800 mb-3">Technical Skills</h4>
                  {skills.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {skills.map((s, i) => <span key={i} className="px-3 py-1 rounded-full bg-indigo-50 text-indigo-700 font-semibold border border-indigo-100">{typeof s === 'string' ? s : JSON.stringify(s)}</span>)}
                    </div>
                  ) : <p className="text-slate-400 italic">{NA}</p>}
                </div>

                {softSkills.length > 0 && (
                  <div>
                    <h4 className="font-bold text-sm text-slate-800 mb-2">Soft Skills</h4>
                    <div className="flex flex-wrap gap-2">
                      {softSkills.map((s, i) => <span key={i} className="px-3 py-1 rounded-full bg-purple-50 text-purple-700 font-semibold border border-purple-100">{typeof s === 'string' ? s : JSON.stringify(s)}</span>)}
                    </div>
                  </div>
                )}

                {achievements.length > 0 && (
                  <div>
                    <h4 className="font-bold text-sm text-slate-800 mb-2">Achievements</h4>
                    <ul className="list-disc list-inside space-y-1 text-slate-700">
                      {achievements.map((a, i) => <li key={i}>{typeof a === 'string' ? a : JSON.stringify(a)}</li>)}
                    </ul>
                  </div>
                )}

                {internships.length > 0 && (
                  <div>
                    <h4 className="font-bold text-sm text-slate-800 mb-2">Internships</h4>
                    <div className="space-y-2">
                      {internships.map((intern, i) => (
                        <div key={i} className="p-3 rounded-xl bg-emerald-50 border border-emerald-200">
                          <div className="font-bold text-slate-800">{intern.role || intern.title || 'Intern'}</div>
                          {intern.company && <div className="text-slate-600">{intern.company}</div>}
                          {intern.duration && <div className="text-slate-400 text-[11px]">{intern.duration}</div>}
                          {intern.description && <p className="text-slate-600 mt-1">{intern.description}</p>}
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* EXPERIENCE & PROJECTS */}
            {activeSubTab === 'experience' && (
              <div className="space-y-6 text-xs">
                <div>
                  <h4 className="font-bold text-sm text-slate-800 mb-3">Work Experience</h4>
                  {experience.length > 0 ? (
                    <div className="space-y-3">
                      {experience.map((exp, i) => (
                        <div key={i} className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                          <div className="flex justify-between items-start">
                            <div>
                              <div className="font-bold text-slate-800">{exp.role || exp.position || exp.title || 'Role'}</div>
                              {exp.company && <div className="text-indigo-600 font-semibold">{exp.company}</div>}
                            </div>
                            {exp.duration && <span className="text-slate-400 font-mono text-[11px] flex-shrink-0 ml-4">{exp.duration}</span>}
                          </div>
                          {exp.description && <p className="text-slate-600 mt-2 leading-relaxed">{exp.description}</p>}
                        </div>
                      ))}
                    </div>
                  ) : <p className="text-slate-400 italic">{NA}</p>}
                </div>

                <div>
                  <h4 className="font-bold text-sm text-slate-800 mb-3">Projects</h4>
                  {projects.length > 0 ? (
                    <div className="space-y-3">
                      {projects.map((p, i) => (
                        <div key={i} className="p-4 rounded-xl bg-slate-50 border border-slate-200">
                          <div className="font-bold text-slate-800">{p.title || `Project ${i + 1}`}</div>
                          {p.description && <p className="text-slate-600 mt-1">{p.description}</p>}
                          {p.technologies?.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 mt-2">
                              {p.technologies.map((t, idx) => <span key={idx} className="text-[10px] px-2 py-0.5 rounded bg-indigo-50 text-indigo-700 font-mono border border-indigo-100">{t}</span>)}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : <p className="text-slate-400 italic">{NA}</p>}
                </div>
              </div>
            )}

            {/* EDUCATION & CERTS */}
            {activeSubTab === 'education' && (
              <div className="space-y-6 text-xs">
                <div>
                  <h4 className="font-bold text-sm text-slate-800 mb-3">Education</h4>
                  {education.length > 0 ? (
                    <div className="space-y-2">
                      {education.map((edu, i) => (
                        <div key={i} className="p-4 rounded-xl bg-slate-50 border border-slate-200 flex justify-between items-start">
                          <div>
                            <div className="font-bold text-slate-800">{edu.degree || 'Degree'}</div>
                            <div className="text-indigo-600 font-semibold">{edu.institution || edu.university || 'Institution'}</div>
                            {edu.gpa && <div className="text-slate-500 mt-0.5">GPA: {edu.gpa}</div>}
                          </div>
                          {edu.graduation_year && <span className="text-slate-400 font-mono text-[11px]">{edu.graduation_year}</span>}
                        </div>
                      ))}
                    </div>
                  ) : <p className="text-slate-400 italic">{NA}</p>}
                </div>

                <div>
                  <h4 className="font-bold text-sm text-slate-800 mb-3">Certifications</h4>
                  {certifications.length > 0 ? (
                    <div className="flex flex-wrap gap-2">
                      {certifications.map((c, i) => (
                        <span key={i} className="px-3 py-1.5 rounded-xl bg-amber-50 text-amber-700 font-semibold text-xs border border-amber-200 flex items-center gap-1.5">
                          <Award className="w-3.5 h-3.5" />{typeof c === 'string' ? c : JSON.stringify(c)}
                        </span>
                      ))}
                    </div>
                  ) : <p className="text-slate-400 italic">{NA}</p>}
                </div>
              </div>
            )}

            {/* ATS AUDIT */}
            {activeSubTab === 'ats' && (
              <div className="space-y-4 text-xs">
                <div className="flex items-center justify-between">
                  <h4 className="font-bold text-sm text-slate-800">ATS Formatting & Optimization Audit</h4>
                  <button onClick={handleRequestReview} disabled={reviewing} className="px-4 py-1.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-semibold text-xs flex items-center gap-1.5 transition">
                    {reviewing ? <RefreshCw className="w-3.5 h-3.5 animate-spin" /> : <Sparkles className="w-3.5 h-3.5" />}
                    <span>{reviewing ? 'Analyzing...' : 'Run ATS Audit'}</span>
                  </button>
                </div>
                {!review ? (
                  <div className="p-8 rounded-xl bg-slate-50 border border-dashed border-slate-200 text-center text-slate-400">
                    <Sparkles className="w-6 h-6 mx-auto mb-2 text-slate-300" />
                    Click "Run ATS Audit" to analyze your resume
                  </div>
                ) : (
                  <div className="space-y-4">
                    <div className="flex items-center gap-4 p-4 bg-slate-50 rounded-xl border border-slate-200">
                      <div className={`text-4xl font-extrabold ${review.ats_score >= 70 ? 'text-emerald-600' : review.ats_score >= 50 ? 'text-amber-600' : 'text-rose-600'}`}>{Math.round(review.ats_score)}</div>
                      <div><div className="font-bold text-slate-800">ATS Compatibility Score</div><div className="text-slate-500">{review.summary}</div></div>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                      <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200">
                        <div className="font-bold text-emerald-800 mb-2 flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 text-emerald-600" /> Strengths</div>
                        <ul className="list-disc list-inside space-y-1 text-emerald-900">{(review.strengths || []).map((s, i) => <li key={i}>{s}</li>)}</ul>
                      </div>
                      <div className="p-4 rounded-xl bg-amber-50 border border-amber-200">
                        <div className="font-bold text-amber-800 mb-2 flex items-center gap-1.5"><AlertTriangle className="w-4 h-4 text-amber-600" /> Areas for Improvement</div>
                        <ul className="list-disc list-inside space-y-1 text-amber-900">{(review.weaknesses || []).map((s, i) => <li key={i}>{s}</li>)}</ul>
                      </div>
                    </div>
                    {review.formatting_tips?.length > 0 && (
                      <div className="p-4 rounded-xl bg-sky-50 border border-sky-200">
                        <div className="font-bold text-sky-800 mb-2">Formatting Tips</div>
                        <ul className="list-disc list-inside space-y-1 text-sky-900">{review.formatting_tips.map((t, i) => <li key={i}>{t}</li>)}</ul>
                      </div>
                    )}
                  </div>
                )}
              </div>
            )}

            {activeSubTab === 'raw' && (
              <div>
                <h4 className="font-bold text-sm text-slate-800 mb-2">Raw Extracted Text</h4>
                <pre className="p-4 bg-slate-900 text-slate-100 rounded-xl text-xs font-mono whitespace-pre-wrap max-h-96 overflow-y-auto custom-scrollbar">{selectedResume?.extracted_text || 'No raw text available.'}</pre>
              </div>
            )}

            {activeSubTab === 'json' && (
              <div>
                <h4 className="font-bold text-sm text-slate-800 mb-2">Parsed JSON Data</h4>
                <pre className="p-4 bg-slate-900 text-emerald-400 rounded-xl text-xs font-mono whitespace-pre-wrap max-h-96 overflow-y-auto custom-scrollbar">{JSON.stringify(selectedResume?.extracted_data || {}, null, 2)}</pre>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}

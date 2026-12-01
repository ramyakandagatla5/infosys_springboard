import React, { useState, useEffect } from 'react';
import { Upload, FileText, CheckCircle2, Trash2, Download, AlertCircle, User as UserIcon, FileCode } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

export default function ProfileResumes({ onResumeUploaded }) {
  const { profile, user, refreshProfile } = useAuth();
  const [formData, setFormData] = useState({
    full_name: '',
    email: '',
    phone: '',
    address: '',
    university: '',
    degree: '',
    graduation_year: '',
    target_job_role: '',
    bio: '',
    linkedin_url: '',
    github_url: '',
    portfolio_url: ''
  });
  const [resumes, setResumes] = useState([]);
  const [fileToUpload, setFileToUpload] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState('');

  useEffect(() => {
    setFormData({
      full_name: profile?.full_name || user?.full_name || '',
      email: profile?.email || user?.email || '',
      phone: profile?.phone || '',
      address: profile?.address || '',
      university: profile?.university || profile?.college_name || '',
      degree: profile?.degree || '',
      graduation_year: profile?.graduation_year || '',
      target_job_role: profile?.target_job_role || profile?.preferred_role || '',
      bio: profile?.bio || '',
      linkedin_url: profile?.linkedin_url || '',
      github_url: profile?.github_url || '',
      portfolio_url: profile?.portfolio_url || ''
    });
    loadResumes();
  }, [profile, user]);

  const loadResumes = async () => {
    try {
      const res = await api.listResumes();
      setResumes(res || []);
    } catch {}
  };

  const handleProfileSubmit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setMessage('');
    try {
      const payload = {
        ...formData,
        graduation_year: formData.graduation_year ? parseInt(formData.graduation_year, 10) || null : null,
      };
      if (profile?.id) {
        await api.updateProfile(payload);
      } else {
        await api.saveProfile(payload);
      }
      await refreshProfile();
      setMessage('Profile saved successfully!');
    } catch (err) {
      setMessage(`Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const handleFileUpload = async (e) => {
    e.preventDefault();
    if (!fileToUpload) return;
    setUploading(true);
    setMessage('');
    try {
      const res = await api.uploadResume(fileToUpload);
      setFileToUpload(null);
      await loadResumes();
      await refreshProfile();
      setMessage(`Resume uploaded and parsed successfully (${res.filename})!`);
      if (onResumeUploaded) onResumeUploaded(res);
    } catch (err) {
      setMessage(`Upload error: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const handleDeleteResume = async (id) => {
    if (!confirm('Are you sure you want to delete this resume?')) return;
    try {
      await api.deleteResume(id);
      await loadResumes();
      setMessage('Resume deleted successfully.');
    } catch (err) {
      setMessage(`Delete error: ${err.message}`);
    }
  };

  return (
    <div className="space-y-6">
      {message && (
        <div className={`p-3.5 rounded-xl text-xs flex items-center justify-between gap-2 shadow-xs ${
          message.includes('Error') || message.includes('error')
            ? 'bg-rose-50 text-rose-700 border border-rose-200'
            : 'bg-emerald-50 text-emerald-700 border border-emerald-200'
        }`}>
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 flex-shrink-0" />
            <span>{message}</span>
          </div>
          <button onClick={() => setMessage('')} className="font-bold opacity-60 hover:opacity-100">✕</button>
        </div>
      )}

      {/* Two-Column Layout Exactly Matching Reference Image */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: Student Academic & Career Profile Form */}
        <div className="lg:col-span-8 bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-6">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100/80">
            <div className="flex items-center gap-2">
              <UserIcon className="w-4 h-4 text-indigo-600" />
              <h3 className="font-extrabold text-sm text-slate-900 tracking-tight">Student Academic & Career Profile</h3>
            </div>
            <span className="text-[10px] font-mono px-2.5 py-0.5 rounded-md bg-indigo-50 text-indigo-600 font-bold border border-indigo-100">
              Module 1
            </span>
          </div>

          <form onSubmit={handleProfileSubmit} className="space-y-4 text-xs">
            {/* Full Name & Email Address */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Full Name</label>
                <input
                  type="text"
                  value={formData.full_name}
                  onChange={(e) => setFormData({ ...formData, full_name: e.target.value })}
                  placeholder="Enter your full name"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Email Address</label>
                <input
                  type="email"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                  placeholder="name@example.com"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
            </div>

            {/* Phone Number & Current Location */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Phone Number</label>
                <input
                  type="text"
                  value={formData.phone}
                  onChange={(e) => setFormData({ ...formData, phone: e.target.value })}
                  placeholder="+91 9876543210"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Current Location</label>
                <input
                  type="text"
                  value={formData.address}
                  onChange={(e) => setFormData({ ...formData, address: e.target.value })}
                  placeholder="Bengaluru, India"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
            </div>

            {/* University / College & Degree & Major */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">University / College</label>
                <input
                  type="text"
                  value={formData.university}
                  onChange={(e) => setFormData({ ...formData, university: e.target.value })}
                  placeholder="Computer Science & Engineering"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Degree & Major</label>
                <input
                  type="text"
                  value={formData.degree}
                  onChange={(e) => setFormData({ ...formData, degree: e.target.value })}
                  placeholder="Bachelor of Engineering / B.Tech"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
            </div>

            {/* Graduation Year & Target Internship Role */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Graduation Year</label>
                <input
                  type="text"
                  value={formData.graduation_year}
                  onChange={(e) => setFormData({ ...formData, graduation_year: e.target.value })}
                  placeholder="2026"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Target Internship Role</label>
                <input
                  type="text"
                  value={formData.target_job_role}
                  onChange={(e) => setFormData({ ...formData, target_job_role: e.target.value })}
                  placeholder="Software Engineer Intern"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
            </div>

            {/* Professional Bio / Objective */}
            <div>
              <label className="block font-bold text-slate-700 mb-1.5">Professional Bio / Objective</label>
              <textarea
                rows="3"
                value={formData.bio}
                onChange={(e) => setFormData({ ...formData, bio: e.target.value })}
                placeholder="Passionate student seeking opportunities to apply core engineering and development skills."
                className="w-full p-3.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 resize-none text-slate-800 leading-relaxed font-medium"
              ></textarea>
            </div>

            {/* Social Links */}
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">LinkedIn URL</label>
                <input
                  type="url"
                  value={formData.linkedin_url}
                  onChange={(e) => setFormData({ ...formData, linkedin_url: e.target.value })}
                  placeholder="https://linkedin.com/in/..."
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">GitHub URL</label>
                <input
                  type="url"
                  value={formData.github_url}
                  onChange={(e) => setFormData({ ...formData, github_url: e.target.value })}
                  placeholder="https://github.com/..."
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
              <div>
                <label className="block font-bold text-slate-700 mb-1.5">Portfolio / Personal Website</label>
                <input
                  type="url"
                  value={formData.portfolio_url}
                  onChange={(e) => setFormData({ ...formData, portfolio_url: e.target.value })}
                  placeholder="https://myportfolio.dev"
                  className="w-full px-3.5 py-2.5 bg-slate-50/70 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-slate-800 font-medium"
                />
              </div>
            </div>

            <div className="pt-2">
              <button
                type="submit"
                disabled={saving}
                className="px-6 py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-indigo-100 transition"
              >
                {saving ? 'Saving...' : 'Save Profile Details'}
              </button>
            </div>
          </form>
        </div>

        {/* Right Column: Resume Management & Versions */}
        <div className="lg:col-span-4 bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] space-y-6">
          <div className="flex items-center justify-between pb-3 border-b border-slate-100/80">
            <div className="flex items-center gap-2">
              <FileText className="w-4 h-4 text-indigo-600" />
              <h3 className="font-extrabold text-sm text-slate-900 tracking-tight">Resume Management & Versions</h3>
            </div>
            <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-slate-100 text-slate-600">
              {resumes.length} Uploaded
            </span>
          </div>

          {/* Dashed Upload Box matching image */}
          <form onSubmit={handleFileUpload} className="space-y-4">
            <div className="border border-dashed border-slate-300 hover:border-indigo-400 rounded-2xl p-6 text-center bg-slate-50/30 transition">
              <h4 className="font-bold text-xs text-slate-900 mb-1">Upload New Resume</h4>
              <p className="text-[11px] text-slate-400 mb-4 leading-relaxed">
                Upload your latest PDF or DOCX file for automatic parsing and matching.
              </p>

              <div className="flex justify-center mb-4">
                <input
                  type="file"
                  id="resume-file"
                  accept=".pdf,.docx"
                  onChange={(e) => setFileToUpload(e.target.files[0])}
                  className="text-xs text-slate-500 file:mr-2 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-slate-200 file:text-slate-700 hover:file:bg-slate-300 cursor-pointer"
                />
              </div>

              <button
                type="submit"
                disabled={!fileToUpload || uploading}
                className="w-full py-2.5 rounded-xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-indigo-100 transition"
              >
                {uploading ? 'Extracting & Parsing with Groq LLM...' : 'Upload & Parse Resume'}
              </button>
            </div>
          </form>

          {/* Your Resume Versions Section */}
          <div className="space-y-3 pt-2">
            <h4 className="text-xs font-bold text-slate-900">Your Resume Versions</h4>
            {resumes.length === 0 ? (
              <p className="text-center py-6 text-xs text-slate-400">
                No resumes uploaded yet. Upload a PDF/DOCX to get started!
              </p>
            ) : (
              <div className="space-y-2 max-h-64 overflow-y-auto custom-scrollbar">
                {resumes.map((r) => (
                  <div
                    key={r.id}
                    className="p-3 rounded-xl bg-slate-50 border border-slate-200 flex items-center justify-between text-xs"
                  >
                    <div className="flex items-center gap-2.5 overflow-hidden">
                      <FileCode className="w-4 h-4 text-indigo-600 flex-shrink-0" />
                      <div className="truncate">
                        <p className="font-semibold text-slate-800 truncate">{r.filename}</p>
                        <p className="text-[10px] text-slate-400">
                          {new Date(r.uploaded_at).toLocaleDateString()} • {r.file_type.toUpperCase()}
                        </p>
                      </div>
                    </div>
                    <button
                      onClick={() => handleDeleteResume(r.id)}
                      className="p-1 rounded text-slate-400 hover:text-rose-600 transition"
                      title="Delete Resume"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

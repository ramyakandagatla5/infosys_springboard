import React, { useState } from 'react';
import { useAuth } from './context/AuthContext';
import Sidebar from './components/Sidebar';
import Header from './components/Header';
import ChatModal from './components/ChatModal';
import Dashboard from './pages/Dashboard';
import ProfileResumes from './pages/ProfileResumes';
import ResumeParser from './pages/ResumeParser';
import InternshipOpportunities from './pages/InternshipOpportunities';
import JobMatching from './pages/JobMatching';
import SkillGapAnalysis from './pages/SkillGapAnalysis';
import ResumeBuilder from './pages/ResumeBuilder';
import InterviewPrep from './pages/InterviewPrep';
import AICareerCompanion from './pages/AICareerCompanion';
import Login from './pages/Login';
import { Sparkles } from 'lucide-react';

const MODULE_TITLES = {
  dashboard: {
    title: '0. Executive Command Dashboard',
    subtitle: 'Overview of matches, skills diagnostics, and career progress metrics',
    status: 'Live'
  },
  profile: {
    title: '1. Student Profile & Resume Management',
    subtitle: 'Configure your academic background, target role, and manage resume versions',
    status: 'Live'
  },
  parser: {
    title: '2. Resume Parser & Extraction Studio',
    subtitle: 'Deep extract skills, experience, projects, and verify details against ATS standards',
    status: 'Live'
  },
  internships: {
    title: '3. Internship Opportunities',
    subtitle: 'Explore verified tech internship roles, stipends, and real-time application tracking',
    status: 'Live'
  },
  matching: {
    title: '4. Job-Resume Matching & Compatibility Scoring',
    subtitle: 'AI-driven multi-factor compatibility scoring comparing skills, domain, and experience',
    status: 'Live'
  },
  skillgap: {
    title: '5. Skill Gap Analysis & Career Growth Engine',
    subtitle: 'Benchmark your verified skills against industry target roles, identify critical hiring filters, and follow a structured roadmap',
    status: 'Live'
  },
  resumebuilder: {
    title: '6. Role-Specific Resume & Cover Letter Customization',
    subtitle: 'Optimize your resume for ATS, craft tailored cover letters, and build downloadable CVs',
    status: 'Live'
  },
  interview: {
    title: '7. AI Mock Interview Preparation Simulator',
    subtitle: 'Practice role-specific technical & HR questions with instant grading, feedback, and scoring rubric',
    status: 'Live'
  },
  companion: {
    title: '8. AI Career Companion Agent',
    subtitle: 'AI-Powered Preparation Agent for Internship Matching and Interview Preparation grounded in your extracted resume data',
    status: 'Live'
  }
};

export default function App() {
  const { user, loading } = useAuth();
  const [activeTab, setActiveTab] = useState('profile');
  const [isChatOpen, setIsChatOpen] = useState(false);
  const [selectedInternship, setSelectedInternship] = useState(null);
  const [selectedSkillGapRole, setSelectedSkillGapRole] = useState('');

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-50 flex items-center justify-center text-xs font-semibold text-slate-500">
        Loading AI Career Companion...
      </div>
    );
  }

  if (!user) {
    return <Login />;
  }

  const currentMeta = MODULE_TITLES[activeTab] || MODULE_TITLES.profile;

  return (
    <div className="min-h-screen bg-slate-50/50 flex text-slate-800 antialiased font-['Plus_Jakarta_Sans',sans-serif]">
      {/* Sidebar (MOD-00 to MOD-08) */}
      <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />

      {/* Main Content Area */}
      <div className="flex-1 flex flex-col min-w-0 bg-slate-50/50">
        <Header 
          onOpenChat={() => setIsChatOpen(true)}
          currentTitle={currentMeta.title}
          currentSubtitle={currentMeta.subtitle}
          currentStatus={currentMeta.status}
        />

        <main className="flex-1 p-8 max-w-[1400px] w-full mx-auto overflow-y-auto">
          {activeTab === 'dashboard' && (
            <Dashboard setActiveTab={setActiveTab} onOpenChat={() => setIsChatOpen(true)} />
          )}
          {activeTab === 'profile' && <ProfileResumes />}
          {activeTab === 'parser' && <ResumeParser setActiveTab={setActiveTab} />}
          {activeTab === 'internships' && (
            <InternshipOpportunities setActiveTab={setActiveTab} />
          )}
          {activeTab === 'matching' && (
            <JobMatching
              setActiveTab={setActiveTab}
              setSelectedInternshipForCL={(intern) => setSelectedInternship(intern)}
              setSelectedSkillGapRole={(role) => setSelectedSkillGapRole(role)}
            />
          )}
          {activeTab === 'skillgap' && (
            <SkillGapAnalysis
              setActiveTab={setActiveTab}
              initialRole={selectedSkillGapRole}
            />
          )}
          {activeTab === 'resumebuilder' && (
            <ResumeBuilder selectedInternship={selectedInternship} />
          )}
          {activeTab === 'interview' && <InterviewPrep />}
          {activeTab === 'companion' && <AICareerCompanion />}
        </main>
      </div>

      {/* Floating Ask AI Button matching reference image bottom-right */}
      <button
        onClick={() => setIsChatOpen(true)}
        className="fixed bottom-6 right-8 z-40 px-5 py-3 rounded-full bg-indigo-600 hover:bg-indigo-700 text-white font-bold text-xs shadow-xl shadow-indigo-200 flex items-center gap-2 transition transform hover:scale-105 active:scale-95"
      >
        <Sparkles className="w-4 h-4 text-amber-300" />
        <span>Ask AI</span>
        <span className="w-2 h-2 rounded-full bg-emerald-400"></span>
      </button>

      {/* AI Chatbot Modal */}
      <ChatModal isOpen={isChatOpen} onClose={() => setIsChatOpen(false)} />
    </div>
  );
}

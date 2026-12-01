import React, { useState, useEffect, useRef, useCallback } from 'react';
import {
  X, Send, Bot, User as UserIcon, Sparkles, Layers,
  ChevronDown, ChevronUp, RefreshCw, Plus, Mic, MicOff,
  FileText, AlertCircle
} from 'lucide-react';
import { api } from '../services/api';

const QUICK_QUESTIONS = [
  'How does internship matching work?',
  'How do I upload and parse my resume?',
  'What is skill gap analysis?',
  'How is my ATS score calculated?',
];

export default function ChatModal({ isOpen, onClose }) {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: 'Hello! I am your AI Career Companion. Ask me about the platform, your career path, resume tips, interview preparation, or anything related to your job search!'
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [expandedDocs, setExpandedDocs] = useState({});
  const [isListening, setIsListening] = useState(false);
  const [micSupported, setMicSupported] = useState(false);
  const [resumeSkills, setResumeSkills] = useState([]);
  const [resumeContext, setResumeContext] = useState('');
  const [resumeLoaded, setResumeLoaded] = useState(false);

  const scrollRef = useRef(null);
  const recognitionRef = useRef(null);

  // Check mic support
  useEffect(() => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    setMicSupported(!!SpeechRec);
  }, []);

  // Load resume context on open
  useEffect(() => {
    if (!isOpen) return;
    api.listResumes().then((list) => {
      if (list && list.length > 0) {
        const latest = list[0];
        const data = latest?.extracted_data || {};
        const skills = [
          ...(data.technical_skills || []),
          ...(data.skills || [])
        ].filter(Boolean);
        setResumeSkills(skills);
        const name = data.full_name || '';
        const role = data.work_experience?.[0]?.role || '';
        const edu = data.education?.[0]?.institution || '';
        const ctx = [
          name ? `Candidate: ${name}` : '',
          skills.length > 0 ? `Skills: ${skills.slice(0, 10).join(', ')}` : '',
          role ? `Recent Role: ${role}` : '',
          edu ? `Education: ${edu}` : '',
        ].filter(Boolean).join(' | ');
        setResumeContext(ctx);
        setResumeLoaded(true);
      }
    }).catch(() => {});
  }, [isOpen]);

  // Auto scroll
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading]);

  if (!isOpen) return null;

  // ── Microphone ──────────────────────────────────────────────
  const startListening = () => {
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRec) return;

    const recognition = new SpeechRec();
    recognition.lang = 'en-US';
    recognition.interimResults = false;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event) => {
      const transcript = event.results[0][0].transcript;
      setInput((prev) => prev ? `${prev} ${transcript}` : transcript);
      setIsListening(false);
    };

    recognition.onerror = () => setIsListening(false);
    recognition.onend = () => setIsListening(false);

    recognitionRef.current = recognition;
    recognition.start();
    setIsListening(true);
  };

  const stopListening = () => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
    }
    setIsListening(false);
  };

  const toggleMic = () => {
    if (isListening) {
      stopListening();
    } else {
      startListening();
    }
  };

  // ── Chat ─────────────────────────────────────────────────────
  const handleStartNew = () => {
    setSessionId(null);
    setExpandedDocs({});
    setMessages([
      {
        role: 'assistant',
        content: 'Started a fresh session! What would you like to know about your career or the AI Career Companion platform?'
      }
    ]);
  };

  const handleSend = async (messageText) => {
    const textToSend = (messageText || input).trim();
    if (!textToSend || loading) return;

    // Prepend resume context to message if available and it's first message
    const enrichedMessage = resumeContext && messages.length <= 2
      ? `[User Context: ${resumeContext}]\n\n${textToSend}`
      : textToSend;

    const userMsg = { role: 'user', content: textToSend }; // display only user text
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setLoading(true);

    try {
      const res = await api.sendChatMessage({
        message: enrichedMessage,
        session_id: sessionId
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.assistant_response,
          context_used: res.context_used,
          context_docs: res.context_docs
        }
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: `Error: ${err.message || 'Unable to connect to AI server.'}` }
      ]);
    } finally {
      setLoading(false);
    }
  };

  const toggleDocExpand = (idx) => {
    setExpandedDocs((prev) => ({ ...prev, [idx]: !prev[idx] }));
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-sm">
      <div className="w-full max-w-xl bg-white rounded-2xl shadow-2xl border border-slate-200 flex flex-col h-[620px] overflow-hidden">

        {/* ── Header ──────────────────────────────────── */}
        <div className="px-5 py-3.5 border-b border-slate-100 bg-gradient-to-r from-indigo-600 to-purple-600 text-white flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-white/10 flex items-center justify-center">
              <Bot className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-sm tracking-tight">AI Career Companion</h3>
              <p className="text-[11px] text-white/80">
                RAG Grounded • Session #{sessionId || 'New'}
                {resumeLoaded && <span className="ml-1 text-emerald-300">• Resume Context Active</span>}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1">
            <button
              onClick={handleStartNew}
              title="New Chat"
              className="p-1.5 rounded-lg text-white/80 hover:text-white hover:bg-white/10 transition"
            >
              <Plus className="w-4 h-4" />
            </button>
            <button
              onClick={onClose}
              className="p-1.5 rounded-lg text-white/80 hover:text-white hover:bg-white/10 transition"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* ── Resume Context Banner ──────────────────── */}
        {resumeLoaded && resumeSkills.length > 0 && (
          <div className="px-4 py-2 bg-emerald-50 border-b border-emerald-100 flex items-start gap-2">
            <FileText className="w-3.5 h-3.5 text-emerald-600 flex-shrink-0 mt-0.5" />
            <p className="text-[10px] text-emerald-700 leading-relaxed">
              <span className="font-bold">Resume context loaded.</span>{' '}
              Detected skills: {resumeSkills.slice(0, 8).join(', ')}{resumeSkills.length > 8 ? ` +${resumeSkills.length - 8} more` : ''}.
              Your questions will be answered in the context of your profile.
            </p>
          </div>
        )}

        {/* ── Message Feed ─────────────────────────── */}
        <div ref={scrollRef} className="flex-1 p-5 overflow-y-auto space-y-4 bg-slate-50/50 custom-scrollbar">
          {messages.map((m, i) => {
            const isUser = m.role === 'user';
            const hasDocs = m.context_docs && m.context_docs.length > 0;
            const isExpanded = expandedDocs[i];

            return (
              <div key={i} className={`flex gap-3 ${isUser ? 'justify-end' : 'justify-start'}`}>
                {!isUser && (
                  <div className="w-7 h-7 rounded-full bg-gradient-to-tr from-indigo-600 to-purple-600 text-white flex items-center justify-center flex-shrink-0 mt-0.5">
                    <Bot className="w-3.5 h-3.5" />
                  </div>
                )}
                <div className="max-w-[80%] space-y-1.5">
                  <div
                    className={`rounded-2xl px-4 py-2.5 text-xs leading-relaxed whitespace-pre-line ${
                      isUser
                        ? 'bg-gradient-to-r from-indigo-600 to-purple-600 text-white rounded-tr-none shadow-sm'
                        : 'bg-white text-slate-800 border border-slate-200/80 shadow-sm rounded-tl-none'
                    }`}
                  >
                    {m.content}
                  </div>

                  {!isUser && hasDocs && (
                    <div className="bg-slate-100/70 border border-slate-200/70 rounded-xl p-2 text-[10px]">
                      <button
                        onClick={() => toggleDocExpand(i)}
                        className="w-full flex items-center justify-between text-indigo-600 font-semibold"
                      >
                        <span className="flex items-center gap-1">
                          <Layers className="w-3 h-3" />
                          <span>Grounded ({m.context_docs.length} sources)</span>
                        </span>
                        {isExpanded ? <ChevronUp className="w-3 h-3" /> : <ChevronDown className="w-3 h-3" />}
                      </button>
                      {isExpanded && (
                        <div className="pt-1.5 space-y-1 text-slate-600 border-t border-slate-200 mt-1">
                          {m.context_docs.map((doc, dIdx) => (
                            <div key={dIdx} className="bg-white p-1.5 rounded border border-slate-200 text-[10px]">
                              <p className="font-semibold text-slate-800">{doc.title}</p>
                              <p className="text-slate-500 line-clamp-2 mt-0.5">{doc.snippet}</p>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  )}
                </div>

                {isUser && (
                  <div className="w-7 h-7 rounded-full bg-slate-200 text-slate-700 flex items-center justify-center flex-shrink-0 mt-0.5">
                    <UserIcon className="w-3.5 h-3.5" />
                  </div>
                )}
              </div>
            );
          })}

          {loading && (
            <div className="flex gap-2.5 justify-start">
              <div className="w-7 h-7 rounded-full bg-gradient-to-tr from-indigo-600 to-purple-600 text-white flex items-center justify-center">
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              </div>
              <div className="bg-white border border-slate-200 rounded-2xl px-4 py-2.5 text-xs text-slate-500 shadow-sm">
                AI Assistant is analyzing career knowledge...
              </div>
            </div>
          )}
        </div>

        {/* ── Quick Chips ──────────────────────────── */}
        <div className="px-4 py-2 bg-white border-t border-slate-100 flex items-center gap-1.5 overflow-x-auto custom-scrollbar">
          <span className="text-[10px] font-semibold text-slate-400 whitespace-nowrap flex items-center gap-1">
            <Sparkles className="w-3 h-3 text-amber-400" />
            Suggested:
          </span>
          {QUICK_QUESTIONS.map((q, idx) => (
            <button
              key={idx}
              onClick={() => handleSend(q)}
              disabled={loading}
              className="px-2.5 py-1 rounded-lg bg-slate-50 hover:bg-indigo-50 border border-slate-200 hover:border-indigo-200 text-slate-600 hover:text-indigo-600 text-[10px] whitespace-nowrap transition"
            >
              {q}
            </button>
          ))}
        </div>

        {/* ── Input Bar ────────────────────────────── */}
        <div className="p-3 bg-white border-t border-slate-100">
          {isListening && (
            <div className="mb-2 flex items-center gap-1.5 text-[10px] text-rose-600 font-semibold animate-pulse">
              <div className="w-2 h-2 rounded-full bg-rose-500" />
              Listening… speak now
            </div>
          )}
          <form
            onSubmit={(e) => { e.preventDefault(); handleSend(); }}
            className="flex items-center gap-2"
          >
            {/* Microphone Button */}
            {micSupported && (
              <button
                type="button"
                onClick={toggleMic}
                title={isListening ? 'Stop recording' : 'Voice input'}
                className={`p-2.5 rounded-xl transition flex-shrink-0 ${
                  isListening
                    ? 'bg-rose-500 text-white animate-pulse shadow-md shadow-rose-200'
                    : 'bg-slate-100 hover:bg-slate-200 text-slate-600'
                }`}
              >
                {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
              </button>
            )}

            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={isListening ? 'Listening...' : 'Ask about your career, skills, or platform...'}
              className="flex-1 px-4 py-2.5 text-xs bg-slate-50 border border-slate-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
            />
            <button
              type="submit"
              disabled={!input.trim() || loading}
              className="p-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-purple-600 hover:from-indigo-700 hover:to-purple-700 disabled:opacity-50 text-white transition shadow-sm flex-shrink-0"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}

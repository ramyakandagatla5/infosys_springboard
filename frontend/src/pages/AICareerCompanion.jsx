import React, { useState, useEffect, useRef } from 'react';
import {
  Mic,
  MicOff,
  Volume2,
  VolumeX,
  Paperclip,
  RefreshCw,
  FileText,
  Sparkles,
  AlertCircle,
  CheckCircle2
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';

export default function AICareerCompanion() {
  const { user, profile } = useAuth();
  const userName = profile?.full_name || user?.full_name || user?.email?.split('@')[0] || 'Student';
  const userInitial = userName.charAt(0).toUpperCase();

  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content:
        "👋 Hi! I'm your AI Career Companion.\n\n" +
        "I provide accurate, CV-grounded career guidance, interview preparation, role recommendations, and resume improvements. Attach your CV/document with the paperclip icon or speak using the microphone!"
    }
  ]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [uploadingDoc, setUploadingDoc] = useState(false);
  const [sessionId, setSessionId] = useState(null);
  const [attachedDoc, setAttachedDoc] = useState(null);
  const [isListening, setIsListening] = useState(false);
  const [micError, setMicError] = useState('');
  const [isSpeaking, setIsSpeaking] = useState(false);
  const scrollRef = useRef(null);
  const recognitionRef = useRef(null);
  const fileInputRef = useRef(null);

  // Load user's existing latest resume name on mount so they know CV context is active
  useEffect(() => {
    api.listResumes()
      .then((list) => {
        if (list && list.length > 0) {
          const latest = list[0];
          const skills = latest.extracted_data?.technical_skills || latest.extracted_data?.skills || [];
          setAttachedDoc({ filename: latest.filename, skills: skills.slice(0, 8) });
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, loading, uploadingDoc]);

  // Voice speech synthesis (Listen Aloud)
  const handleListenAloud = (text) => {
    if (!('speechSynthesis' in window)) return;
    if (isSpeaking) {
      window.speechSynthesis.cancel();
      setIsSpeaking(false);
      return;
    }
    window.speechSynthesis.cancel();
    const cleanText = text.replace(/[*#_`]/g, '');
    const utterance = new SpeechSynthesisUtterance(cleanText);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => setIsSpeaking(false);
    window.speechSynthesis.speak(utterance);
    setIsSpeaking(true);
  };

  // Voice recognition (Microphone)
  const toggleListening = () => {
    setMicError('');
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      setMicError('Voice input requires Chrome or Edge desktop browser with Web Speech API support.');
      return;
    }

    if (isListening) {
      try {
        if (recognitionRef.current) recognitionRef.current.stop();
      } catch {}
      setIsListening(false);
      return;
    }

    try {
      const recognition = new SpeechRecognition();
      recognition.lang = 'en-US';
      recognition.interimResults = true;
      recognition.continuous = false;

      let finalTranscript = '';
      const prefix = input ? input.trim() + ' ' : '';

      recognition.onresult = (event) => {
        let interim = '';
        for (let i = event.resultIndex; i < event.results.length; i++) {
          const chunk = event.results[i][0].transcript;
          if (event.results[i].isFinal) {
            finalTranscript += chunk;
          } else {
            interim += chunk;
          }
        }
        setInput((prefix + finalTranscript + interim).trimStart());
      };

      recognition.onerror = (event) => {
        if (event.error === 'not-allowed') {
          setMicError('Microphone permission blocked. Please allow microphone access in browser settings.');
        } else if (event.error !== 'no-speech' && event.error !== 'aborted') {
          setMicError(`Microphone error: ${event.error}`);
        }
        setIsListening(false);
      };

      recognition.onend = () => setIsListening(false);

      recognitionRef.current = recognition;
      recognition.start();
      setIsListening(true);
    } catch (err) {
      setMicError('Could not start microphone recognition.');
      setIsListening(false);
    }
  };

  // CV / Document upload handler
  const handleFileSelected = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingDoc(true);
    setMicError('');

    setMessages((prev) => [
      ...prev,
      { role: 'user', content: `📎 Attached CV / Document: ${file.name}` }
    ]);

    try {
      const res = await api.uploadChatDocument(file, sessionId);
      setSessionId(res.session_id);
      setAttachedDoc({
        filename: res.filename,
        skills: res.extracted_skills || []
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.assistant_response
        }
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: `Unable to process "${file.name}": ${err.message || 'Please upload a readable PDF, DOCX, or TXT file.'}`
        }
      ]);
    } finally {
      setUploadingDoc(false);
      if (fileInputRef.current) fileInputRef.current.value = '';
    }
  };

  const handleSend = async (customText) => {
    const textToSend = (customText ?? input).trim();
    if (!textToSend || loading || uploadingDoc) return;
    if (isListening && recognitionRef.current) {
      try {
        recognitionRef.current.stop();
      } catch {}
      setIsListening(false);
    }

    const userMsg = { role: 'user', content: textToSend };
    setMessages((prev) => [...prev, userMsg]);
    if (!customText) setInput('');
    setLoading(true);

    try {
      const res = await api.sendChatMessage({
        message: textToSend,
        session_id: sessionId
      });
      setSessionId(res.session_id);
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: res.assistant_response,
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

  return (
    <div className="bg-white rounded-3xl p-7 border border-slate-100 shadow-[0_2px_16px_rgba(0,0,0,0.03)] flex flex-col h-[670px] space-y-4">
      {/* Active CV Context Status Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-slate-100">
        <div className="flex items-center gap-2 text-xs">
          {attachedDoc ? (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 font-semibold">
              <CheckCircle2 className="w-3.5 h-3.5" />
              CV Context Active: {attachedDoc.filename}
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-50 text-amber-700 border border-amber-200 font-semibold">
              <FileText className="w-3.5 h-3.5" />
              Attach your CV using the paperclip below for personalized Q&A
            </span>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {['Review my CV strengths', 'Which roles fit my CV?', 'How can I improve my CV?'].map((q) => (
            <button
              key={q}
              onClick={() => handleSend(q)}
              disabled={loading || uploadingDoc}
              className="px-2.5 py-1 rounded-lg bg-slate-50 hover:bg-indigo-50 border border-slate-200 hover:border-indigo-200 text-[11px] font-semibold text-slate-600 hover:text-indigo-700 transition"
            >
              <Sparkles className="w-3 h-3 inline mr-1 text-indigo-500" />
              {q}
            </button>
          ))}
        </div>
      </div>

      {/* Messages Feed */}
      <div ref={scrollRef} className="flex-1 overflow-y-auto space-y-5 pr-2 custom-scrollbar">
        {messages.map((m, i) => {
          const isUser = m.role === 'user';
          return (
            <div key={i} className={`flex items-start gap-3.5 ${isUser ? 'flex-row-reverse' : ''}`}>
              {!isUser ? (
                <div className="w-9 h-9 rounded-2xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-lg flex-shrink-0 shadow-2xs">
                  🤖
                </div>
              ) : (
                <div className="w-8 h-8 rounded-full bg-indigo-600 text-white font-bold text-xs flex items-center justify-center flex-shrink-0">
                  {userInitial}
                </div>
              )}

              <div className="max-w-[85%] space-y-2">
                <div
                  className={`p-5 rounded-3xl text-xs leading-relaxed whitespace-pre-line ${
                    isUser
                      ? 'bg-indigo-600 text-white rounded-tr-none shadow-xs'
                      : 'bg-slate-50/70 border border-slate-200/70 text-slate-800 rounded-tl-none font-medium'
                  }`}
                >
                  {m.content}
                </div>

                {!isUser && (
                  <button
                    onClick={() => handleListenAloud(m.content)}
                    className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full border border-slate-200 hover:border-indigo-300 bg-white text-[11px] font-bold text-slate-600 hover:text-indigo-600 transition shadow-2xs"
                  >
                    {isSpeaking ? <VolumeX className="w-3.5 h-3.5 text-rose-500" /> : <Volume2 className="w-3.5 h-3.5 text-indigo-500" />}
                    <span>{isSpeaking ? 'Stop Audio' : 'Listen Aloud'}</span>
                  </button>
                )}
              </div>
            </div>
          );
        })}

        {(loading || uploadingDoc) && (
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-2xl bg-indigo-50 border border-indigo-100 flex items-center justify-center text-lg shadow-2xs">
              🤖
            </div>
            <div className="p-4 rounded-3xl bg-slate-50 border border-slate-200 text-xs text-slate-500 flex items-center gap-2">
              <RefreshCw className="w-3.5 h-3.5 animate-spin text-indigo-600" />
              <span>
                {uploadingDoc
                  ? 'Extracting, indexing, and analyzing your attached CV with RAG...'
                  : 'Generating accurate response grounded in your CV & career data...'}
              </span>
            </div>
          </div>
        )}
      </div>

      {micError && (
        <div className="px-3.5 py-2 rounded-xl bg-rose-50 border border-rose-200 text-rose-700 text-[11px] font-medium flex items-center gap-2">
          <AlertCircle className="w-3.5 h-3.5 flex-shrink-0" />
          <span>{micError}</span>
        </div>
      )}

      {/* Bottom Bar: File Upload Paperclip, Mic button, Input, Send */}
      <div className="pt-3 border-t border-slate-100 flex items-center gap-2.5">
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={handleFileSelected}
          className="hidden"
        />
        <button
          type="button"
          onClick={() => fileInputRef.current?.click()}
          disabled={uploadingDoc || loading}
          className="p-3 rounded-2xl bg-slate-100 hover:bg-indigo-50 hover:text-indigo-700 disabled:opacity-50 text-slate-600 transition shadow-2xs"
          title="Upload CV / Resume (PDF, DOCX, TXT)"
        >
          <Paperclip className="w-4 h-4" />
        </button>

        <button
          type="button"
          onClick={toggleListening}
          className={`p-3 rounded-2xl transition shadow-xs flex items-center justify-center ${
            isListening
              ? 'bg-rose-600 text-white animate-pulse ring-4 ring-rose-200'
              : 'bg-rose-500/90 hover:bg-rose-600 text-white'
          }`}
          title={isListening ? 'Stop Recording' : 'Voice Input (Speak now)'}
        >
          {isListening ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
        </button>

        <input
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && handleSend()}
          placeholder={
            isListening
              ? 'Listening to speech... Speak now...'
              : 'Ask about your CV, role matches, interview prep, or technical concepts...'
          }
          className="flex-1 px-4 py-3 bg-slate-50/80 border border-slate-200 rounded-2xl focus:outline-none focus:ring-2 focus:ring-indigo-500/20 text-xs text-slate-800 font-medium"
        />

        <button
          type="button"
          onClick={() => handleSend()}
          disabled={!input.trim() || loading || uploadingDoc}
          className="px-5 py-3 rounded-2xl bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-indigo-100 transition flex items-center gap-1.5"
        >
          <span>Send</span>
          <span>→</span>
        </button>
      </div>
    </div>
  );
}

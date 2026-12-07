import React, { useState, useEffect, useRef } from 'react';
import { api } from '../api';

export default function InterviewRoomView({ initialCompany = '', initialRole = '' }) {
  // Session Setup State
  const [inSession, setInSession] = useState(false);
  const [mode, setMode] = useState('mixed');
  const [difficulty, setDifficulty] = useState('medium');
  const [questionCount, setQuestionCount] = useState(5);
  const [company, setCompany] = useState(initialCompany);
  const [role, setRole] = useState(initialRole);
  const [starting, setStarting] = useState(false);

  // Linked Resume & JD State (FR-INT-1, G3)
  const [resumes, setResumes] = useState([]);
  const [jds, setJds] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [selectedJdId, setSelectedJdId] = useState('');

  // Autocomplete & Coverage State (UI-6, FR-CQ-12)
  const [companySuggestions, setCompanySuggestions] = useState([]);
  const [roleSuggestions, setRoleSuggestions] = useState([]);
  const [coverageCount, setCoverageCount] = useState(null);

  useEffect(() => {
    Promise.all([api.listResumes(), api.listJDs()])
      .then(([rList, jList]) => {
        setResumes(rList || []);
        setJds(jList || []);
        if (rList?.length > 0) setSelectedResumeId(rList[0].id);
      })
      .catch(() => {});
  }, []);

  // Active Session State
  const [session, setSession] = useState(null);
  const [currentTurn, setCurrentTurn] = useState(null);
  const [answerText, setAnswerText] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [evalResult, setEvalResult] = useState(null);
  const [summary, setSummary] = useState(null);
  const [finishing, setFinishing] = useState(false);

  // Timer State (FR-INT-4)
  const [timerSeconds, setTimerSeconds] = useState(0);
  const [timerActive, setTimerActive] = useState(false);
  const timerRef = useRef(null);

  // Autocomplete triggers
  useEffect(() => {
    if (company.trim().length > 1) {
      api.searchCompanies(company).then(setCompanySuggestions).catch(() => {});
    } else {
      setCompanySuggestions([]);
    }
  }, [company]);

  useEffect(() => {
    if (role.trim().length > 1) {
      api.searchRoles(role).then(setRoleSuggestions).catch(() => {});
    } else {
      setRoleSuggestions([]);
    }
  }, [role]);

  // Check question intelligence coverage (UI-6, FR-CQ-12)
  useEffect(() => {
    if (company.trim()) {
      api.getQuestions(company, role, 'all')
        .then(res => setCoverageCount(res.coverage_count || 0))
        .catch(() => setCoverageCount(0));
    } else {
      setCoverageCount(null);
    }
  }, [company, role]);

  // Timer effect
  useEffect(() => {
    if (timerActive) {
      timerRef.current = setInterval(() => {
        setTimerSeconds(s => s + 1);
      }, 1000);
    } else if (timerRef.current) {
      clearInterval(timerRef.current);
    }
    return () => clearInterval(timerRef.current);
  }, [timerActive]);

  const formatTimer = (secs) => {
    const mins = Math.floor(secs / 60);
    const rem = secs % 60;
    return `${mins.toString().padStart(2, '0')}:${rem.toString().padStart(2, '0')}`;
  };

  const handleStartSession = async (e) => {
    e.preventDefault();
    setStarting(true);
    try {
      const res = await api.createInterview({
        company: company || undefined,
        role: role || undefined,
        mode,
        difficulty,
        question_count: Number(questionCount),
        resume_id: selectedResumeId || undefined,
        jd_id: selectedJdId || undefined
      });
      setSession(res);
      setCurrentTurn(res.current_turn);
      setInSession(true);
      setTimerSeconds(0);
      setTimerActive(true);
      setEvalResult(null);
      setSummary(null);
    } catch (err) {
      alert(err.message || 'Failed to start interview session');
    } finally {
      setStarting(false);
    }
  };

  const handleSubmitAnswer = async (e) => {
    e.preventDefault();
    if (!answerText.trim()) return;

    setSubmitting(true);
    try {
      const res = await api.submitAnswer(session.id, answerText);
      setEvalResult(res.evaluated_turn);
      setAnswerText('');

      if (res.next_turn) {
        setCurrentTurn(res.next_turn);
      } else {
        // All questions completed, finalize session cleanly
        await handleFinishSession();
      }
    } catch (err) {
      alert(err.message || 'Error submitting answer');
    } finally {
      setSubmitting(false);
    }
  };

  const handleFinishSession = async () => {
    setFinishing(true);
    try {
      const res = await api.finishInterview(session.id);
      setSummary(res.summary);
      setTimerActive(false);
    } catch (err) {
      alert(err.message || 'Error finalizing session');
    } finally {
      setFinishing(false);
    }
  };

  // SETUP SCREEN
  if (!inSession) {
    return (
      <div style={{ maxWidth: 840, margin: '0 auto', padding: '24px 16px' }}>
        <div className="card" style={{ padding: 32 }}>
          <div style={{ textAlign: 'center', marginBottom: 24 }}>
            <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)' }}>
              AI Interview Room Setup
            </h1>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem', marginTop: 4 }}>
              Grounded practice using company intelligence, curated banks, and tailored resume facts.
            </p>
          </div>

          <form onSubmit={handleStartSession} style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
            {/* Mode Selector */}
            <div>
              <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 6 }}>
                Interview Mode
              </label>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(140px, 1fr))', gap: 8 }}>
                {[
                  { id: 'mixed', label: 'Mixed Practice', icon: '🔀' },
                  { id: 'technical', label: 'Technical Depth', icon: '💻' },
                  { id: 'behavioural', label: 'Behavioural (STAR)', icon: '🤝' },
                  { id: 'resume deep-dive', label: 'Resume Deep-Dive', icon: '🔍' },
                  { id: 'JD-targeted', label: 'JD-Targeted', icon: '🎯' }
                ].map(m => (
                  <button
                    key={m.id}
                    type="button"
                    onClick={() => setMode(m.id)}
                    style={{
                      padding: '10px 8px',
                      borderRadius: 'var(--radius-sm)',
                      border: mode === m.id ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                      backgroundColor: mode === m.id ? 'var(--primary-light)' : 'var(--bg-surface)',
                      fontWeight: mode === m.id ? 700 : 500,
                      fontSize: '0.82rem',
                      display: 'flex',
                      flexDirection: 'column',
                      alignItems: 'center',
                      gap: 4
                    }}
                  >
                    <span>{m.icon}</span>
                    <span>{m.label}</span>
                  </button>
                ))}
              </div>
            </div>

            {/* Company & Role Autocomplete (UI-6, FR-CQ-12) */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
              <div style={{ position: 'relative' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
                  Company Name (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. Google, Amazon, TCS..."
                  value={company}
                  onChange={(e) => setCompany(e.target.value)}
                />
                {companySuggestions.length > 0 && (
                  <div style={{
                    position: 'absolute',
                    top: '100%',
                    left: 0,
                    right: 0,
                    background: 'var(--bg-surface)',
                    border: '1px solid var(--border-color)',
                    borderRadius: 6,
                    zIndex: 20,
                    boxShadow: 'var(--card-shadow)',
                    maxHeight: 180,
                    overflowY: 'auto'
                  }}>
                    {companySuggestions.map(c => (
                      <div
                        key={c.id}
                        onClick={() => { setCompany(c.name); setCompanySuggestions([]); }}
                        style={{ padding: '8px 12px', cursor: 'pointer', fontSize: '0.85rem', borderBottom: '1px solid var(--border-color)' }}
                      >
                        <strong>{c.name}</strong> <span style={{ color: 'var(--text-muted)', fontSize: '0.75rem' }}>({c.sector})</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              <div style={{ position: 'relative' }}>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
                  Target Role Title (Optional)
                </label>
                <input
                  type="text"
                  placeholder="e.g. Software Engineer, SDE..."
                  value={role}
                  onChange={(e) => setRole(e.target.value)}
                />
                {roleSuggestions.length > 0 && (
                  <div style={{
                    position: 'absolute',
                    top: '100%',
                    left: 0,
                    right: 0,
                    background: 'var(--bg-surface)',
                    border: '1px solid var(--border-color)',
                    borderRadius: 6,
                    zIndex: 20,
                    boxShadow: 'var(--card-shadow)',
                    maxHeight: 180,
                    overflowY: 'auto'
                  }}>
                    {roleSuggestions.map(r => (
                      <div
                        key={r.id}
                        onClick={() => { setRole(r.canonical_title); setRoleSuggestions([]); }}
                        style={{ padding: '8px 12px', cursor: 'pointer', fontSize: '0.85rem', borderBottom: '1px solid var(--border-color)' }}
                      >
                        <strong>{r.canonical_title}</strong>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Coverage Indicator Badge (UI-6, FR-CQ-12) */}
            {company.trim() && coverageCount !== null && (
              <div style={{
                padding: '8px 14px',
                borderRadius: 8,
                backgroundColor: coverageCount > 0 ? 'var(--success-bg)' : 'var(--bg-elevated)',
                border: `1px solid ${coverageCount > 0 ? 'var(--success)' : 'var(--border-color)'}`,
                fontSize: '0.85rem',
                display: 'flex',
                alignItems: 'center',
                gap: 8
              }}>
                <span>{coverageCount > 0 ? '🎯' : 'ℹ️'}</span>
                <span>
                  {coverageCount > 0
                    ? `Company Coverage: ${coverageCount} real reported questions available for ${company}.`
                    : `No reported questions found for ${company}. System will automatically provide predicted & curated role questions.`}
                </span>
              </div>
            )}

            {/* Link Resume & Target JD (G3: Connect tailoring & interviews) */}
            {(resumes.length > 0 || jds.length > 0) && (
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
                    Link Resume (Optional, used in Deep-Dive)
                  </label>
                  <select value={selectedResumeId} onChange={(e) => setSelectedResumeId(e.target.value)}>
                    <option value="">-- No resume linked --</option>
                    {resumes.map(r => <option key={r.id} value={r.id}>{r.label} (v{r.version})</option>)}
                  </select>
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
                    Link Target JD (Optional)
                  </label>
                  <select
                    value={selectedJdId}
                    onChange={(e) => {
                      const val = e.target.value;
                      setSelectedJdId(val);
                      const picked = jds.find(j => j.id === val);
                      if (picked) {
                        if (!company) setCompany(picked.company);
                        if (!role) setRole(picked.title);
                      }
                    }}
                  >
                    <option value="">-- No JD linked --</option>
                    {jds.map(j => <option key={j.id} value={j.id}>{j.company} – {j.title}</option>)}
                  </select>
                </div>
              </div>
            )}

            {/* Difficulty & Question Count */}
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 14 }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
                  Difficulty Level
                </label>
                <select value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
                  <option value="easy">Easy (Foundational & Core concepts)</option>
                  <option value="medium">Medium (Standard production scenarios)</option>
                  <option value="hard">Hard (Senior architecture & edge cases)</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
                  Number of Questions (3 to 10)
                </label>
                <input
                  type="number"
                  min={3}
                  max={10}
                  value={questionCount}
                  onChange={(e) => setQuestionCount(e.target.value)}
                />
              </div>
            </div>

            <button type="submit" disabled={starting} className="btn-primary" style={{ padding: '12px', fontSize: '1rem', marginTop: 10 }}>
              {starting ? <span className="spinner" /> : '🚀 Enter Interview Room'}
            </button>
          </form>
        </div>
      </div>
    );
  }

  // ACTIVE INTERVIEW ROOM (FR-INT-4, 5, 6, 7, UI-7)
  return (
    <div style={{ maxWidth: 960, margin: '0 auto', padding: '24px 16px' }}>
      {/* Session Top Bar */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <span className="badge badge-blue" style={{ marginRight: 8 }}>{session?.mode}</span>
          <span className="badge badge-amber">{session?.difficulty}</span>
          <h2 style={{ fontSize: '1.25rem', fontWeight: 800, marginTop: 4 }}>
            Question {currentTurn?.idx || 1} of {session?.question_count || 5}
          </h2>
        </div>

        {/* Timer Control (FR-INT-4) */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div style={{
            fontSize: '1.1rem',
            fontFamily: 'JetBrains Mono, monospace',
            fontWeight: 700,
            background: 'var(--bg-elevated)',
            padding: '4px 12px',
            borderRadius: 6
          }}>
            ⏱️ {formatTimer(timerSeconds)}
          </div>
          <button
            onClick={() => setTimerActive(!timerActive)}
            className="btn-secondary"
            style={{ padding: '5px 10px', fontSize: '0.78rem' }}
          >
            {timerActive ? 'Pause' : 'Resume'}
          </button>
          <button
            onClick={handleFinishSession}
            disabled={finishing}
            className="btn-secondary"
            style={{ padding: '5px 10px', fontSize: '0.78rem' }}
          >
            Finish Early
          </button>
        </div>
      </div>

      {/* Question Card with Mandatory Provenance Badge (UI-7, FR-CQ-3) */}
      <div className="card" style={{ marginBottom: 20, borderLeft: '5px solid var(--primary)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 10 }}>
          <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)', textTransform: 'uppercase' }}>
            Topic: {currentTurn?.question_meta?.topic || 'Interview'}
          </span>
          {/* Mandatory Provenance Badge UI-7 [M] */}
          <span className="badge badge-blue">
            🏷️ {currentTurn?.question_meta?.provenance_label || 'Curated Question Bank'}
          </span>
        </div>

        <p style={{ fontSize: '1.15rem', fontWeight: 600, color: 'var(--text-primary)', lineHeight: 1.5 }}>
          {currentTurn?.question}
        </p>

        {currentTurn?.question_meta?.resume_item_ref && (
          <div style={{ marginTop: 8, fontSize: '0.8rem', color: 'var(--primary)', fontStyle: 'italic' }}>
            Grounded Reference: "{currentTurn.question_meta.resume_item_ref}"
          </div>
        )}
      </div>

      {/* Answer Submission Input (FR-INT-4) */}
      {!summary && (
        <form onSubmit={handleSubmitAnswer} style={{ marginBottom: 24 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
            <label style={{ fontSize: '0.85rem', fontWeight: 600 }}>Your Answer</label>
            <span style={{ fontSize: '0.78rem', color: answerText.length > 2800 ? 'var(--danger)' : 'var(--text-muted)' }}>
              {answerText.length} / 3,000 characters
            </span>
          </div>

          <textarea
            rows={7}
            required
            maxLength={3000}
            placeholder="Structure your answer clearly (Situation, Task, Action, Result for behavioral, or mechanism, complexity and trade-offs for technical)..."
            value={answerText}
            onChange={(e) => setAnswerText(e.target.value)}
            style={{ marginBottom: 12, lineHeight: 1.5 }}
          />

          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
            <button
              type="submit"
              disabled={submitting || !answerText.trim()}
              className="btn-primary"
              style={{ padding: '10px 24px' }}
            >
              {submitting ? <span className="spinner" /> : 'Submit Answer & Get Scored Feedback'}
            </button>
          </div>
        </form>
      )}

      {/* Live Answer Evaluation Feedback Card (FR-INT-5) */}
      {evalResult && (
        <div className="card" style={{ marginBottom: 24, backgroundColor: 'var(--bg-elevated)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700 }}>
              Turn Feedback & Dimension Breakdown
            </h3>
            <span style={{ fontSize: '1.1rem', fontWeight: 800, color: 'var(--primary)' }}>
              Overall Score: {evalResult.score?.overall} / 5.0
            </span>
          </div>

          {/* Dimension Scores */}
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 10, marginBottom: 16 }}>
            <div style={{ padding: 8, background: 'var(--bg-surface)', borderRadius: 6, textAlign: 'center' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Relevance</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--primary)' }}>{evalResult.score?.relevance}/5</div>
            </div>
            <div style={{ padding: 8, background: 'var(--bg-surface)', borderRadius: 6, textAlign: 'center' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Correct / STAR</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--success)' }}>{evalResult.score?.correctness_or_star}/5</div>
            </div>
            <div style={{ padding: 8, background: 'var(--bg-surface)', borderRadius: 6, textAlign: 'center' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Depth</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700, color: 'var(--warning)' }}>{evalResult.score?.depth}/5</div>
            </div>
            <div style={{ padding: 8, background: 'var(--bg-surface)', borderRadius: 6, textAlign: 'center' }}>
              <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Clarity</div>
              <div style={{ fontSize: '1.2rem', fontWeight: 700, color: '#8b5cf6' }}>{evalResult.score?.clarity}/5</div>
            </div>
          </div>

          {/* Strengths & Improvements */}
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12, marginBottom: 14 }}>
            <div>
              <strong style={{ fontSize: '0.85rem', color: 'var(--success)' }}>Strengths:</strong>
              <ul style={{ margin: '6px 0 0 16px', fontSize: '0.82rem' }}>
                {evalResult.feedback?.strengths?.map((s, idx) => <li key={idx}>{s}</li>)}
              </ul>
            </div>
            <div>
              <strong style={{ fontSize: '0.85rem', color: 'var(--warning)' }}>Improvements:</strong>
              <ul style={{ margin: '6px 0 0 16px', fontSize: '0.82rem' }}>
                {evalResult.feedback?.improvements?.map((i, idx) => <li key={idx}>{i}</li>)}
              </ul>
            </div>
          </div>

          {/* Model Answer Outline with Disclaimer (FR-CQ-11) */}
          <div style={{ borderTop: '1px solid var(--border-color)', paddingTop: 10, fontSize: '0.82rem' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
              <strong>Model-Answer Outline:</strong>
              <span style={{ fontSize: '0.72rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>
                AI-generated guidance, never an official answer
              </span>
            </div>
            <p style={{ color: 'var(--text-secondary)' }}>
              {evalResult.feedback?.model_answer_outline}
            </p>
          </div>
        </div>
      )}

      {/* FINAL SESSION SUMMARY MODAL (FR-INT-7) */}
      {summary && (
        <div className="card" style={{
          backgroundColor: 'var(--bg-surface)',
          border: '2px solid var(--primary)',
          padding: 28,
          marginBottom: 24,
          boxShadow: 'var(--card-shadow-lg)'
        }}>
          <div style={{ textAlign: 'center', marginBottom: 20 }}>
            <span style={{ fontSize: '2.5rem' }}>🏆</span>
            <h2 style={{ fontSize: '1.5rem', fontWeight: 800 }}>Practice Session Complete!</h2>
            <div style={{ fontSize: '2.2rem', fontWeight: 900, color: 'var(--primary)', marginTop: 4 }}>
              {summary.overall_score} <span style={{ fontSize: '1.2rem', fontWeight: 500 }}>/ 5.0</span>
            </div>
          </div>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16, marginBottom: 20 }}>
            <div style={{ padding: 14, background: 'var(--bg-elevated)', borderRadius: 8 }}>
              <strong style={{ color: 'var(--success)', display: 'block', marginBottom: 6 }}>
                Top 3 Strengths
              </strong>
              <ul style={{ margin: '0 0 0 16px', fontSize: '0.85rem' }}>
                {summary.top_strengths?.map((s, idx) => <li key={idx}>{s}</li>)}
              </ul>
            </div>

            <div style={{ padding: 14, background: 'var(--bg-elevated)', borderRadius: 8 }}>
              <strong style={{ color: 'var(--warning)', display: 'block', marginBottom: 6 }}>
                Top 3 Gaps & Growth Areas
              </strong>
              <ul style={{ margin: '0 0 0 16px', fontSize: '0.85rem' }}>
                {summary.top_gaps?.map((g, idx) => <li key={idx}>{g}</li>)}
              </ul>
            </div>
          </div>

          <div style={{ padding: 14, background: 'var(--primary-light)', borderRadius: 8, marginBottom: 20 }}>
            <strong style={{ color: 'var(--primary)', display: 'block', marginBottom: 6 }}>
              Recommended Practice Topics
            </strong>
            <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
              {summary.recommended_topics?.map((topic, idx) => (
                <span key={idx} className="badge badge-blue" style={{ fontSize: '0.8rem', padding: '4px 10px' }}>
                  {topic}
                </span>
              ))}
            </div>
          </div>

          <div style={{ textAlign: 'center' }}>
            <button
              onClick={() => { setInSession(false); setSummary(null); }}
              className="btn-primary"
              style={{ padding: '10px 24px' }}
            >
              Start Another Practice Session
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

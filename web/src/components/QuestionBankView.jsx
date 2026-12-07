import React, { useState, useEffect } from 'react';
import { api } from '../api';

export default function QuestionBankView({ user }) {
  const [company, setCompany] = useState('');
  const [role, setRole] = useState('');
  const [roundType, setRoundType] = useState('all');
  const [questions, setQuestions] = useState([]);
  const [loading, setLoading] = useState(false);
  const [activeTab, setActiveTab] = useState('bank'); // bank, mine, operator

  // Community & operator submissions
  const [myReports, setMyReports] = useState([]);
  const [pendingReports, setPendingReports] = useState([]);

  const searchQuestions = async () => {
    setLoading(true);
    try {
      const res = await api.getQuestions(company, role, roundType);
      setQuestions(res.questions || []);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    searchQuestions();
  }, [company, role, roundType]);

  const loadMyReports = async () => {
    try {
      const res = await api.getMyQuestionReports();
      setMyReports(res);
    } catch (e) {
      console.error(e);
    }
  };

  const loadPendingReports = async () => {
    if (!user?.is_operator) return;
    try {
      const res = await api.getPendingReports();
      setPendingReports(res);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    if (activeTab === 'mine') loadMyReports();
    if (activeTab === 'operator') loadPendingReports();
  }, [activeTab]);

  const handleModerate = async (reportId, action) => {
    try {
      await api.moderateReport(reportId, action);
      loadPendingReports();
      searchQuestions();
    } catch (err) {
      alert(err.message);
    }
  };

  return (
    <div style={{ maxWidth: 1100, margin: '0 auto', padding: '24px 16px' }}>
      {/* Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20 }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800 }}>Company Question Intelligence</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Curated and community-reported questions with verified candidate provenance (FR-CQ).
          </p>
        </div>

        {/* Tab switcher */}
        <div style={{ display: 'flex', gap: 6 }}>
          <button
            onClick={() => setActiveTab('bank')}
            className={activeTab === 'bank' ? 'btn-primary' : 'btn-secondary'}
            style={{ fontSize: '0.82rem' }}
          >
            Question Bank
          </button>
          <button
            onClick={() => setActiveTab('mine')}
            className={activeTab === 'mine' ? 'btn-primary' : 'btn-secondary'}
            style={{ fontSize: '0.82rem' }}
          >
            My Reports
          </button>
          {user?.is_operator && (
            <button
              onClick={() => setActiveTab('operator')}
              className={activeTab === 'operator' ? 'btn-primary' : 'btn-secondary'}
              style={{ fontSize: '0.82rem', borderColor: 'var(--warning)', color: 'var(--warning)' }}
            >
              🛡️ Operator Queue ({pendingReports.length})
            </button>
          )}
        </div>
      </div>

      {/* TAB 1: QUESTION BANK EXPLORER */}
      {activeTab === 'bank' && (
        <div>
          {/* Filters (FR-CQ-14) */}
          <div className="card" style={{ marginBottom: 20, display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))', gap: 12 }}>
            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Filter Company</label>
              <input
                type="text"
                placeholder="Google, Amazon, TCS..."
                value={company}
                onChange={(e) => setCompany(e.target.value)}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Filter Role</label>
              <input
                type="text"
                placeholder="Software Engineer, SDE..."
                value={role}
                onChange={(e) => setRole(e.target.value)}
              />
            </div>

            <div>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Round Type</label>
              <select value={roundType} onChange={(e) => setRoundType(e.target.value)}>
                <option value="all">All Rounds</option>
                <option value="technical">Technical Round</option>
                <option value="OA">Online Assessment (OA)</option>
                <option value="HR">HR Round</option>
                <option value="managerial">Managerial Round</option>
              </select>
            </div>
          </div>

          {/* Question List */}
          {loading ? (
            <div style={{ textAlign: 'center', padding: '40px 0' }}>
              <div className="spinner" style={{ margin: '0 auto', borderColor: 'var(--primary)', borderTopColor: 'transparent' }} />
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {questions.map((q, idx) => (
                <div key={idx} className="card" style={{ padding: 16 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
                    <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                      <strong style={{ fontSize: '0.95rem' }}>{q.company}</strong>
                      <span style={{ color: 'var(--text-muted)' }}>•</span>
                      <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>{q.role}</span>
                      <span className="badge badge-amber" style={{ fontSize: '0.65rem' }}>{q.round_type}</span>
                    </div>

                    {/* Provenance Badge (FR-CQ-3, UI-7) */}
                    <span className="badge badge-blue">
                      🏷️ {q.provenance_label}
                    </span>
                  </div>

                  <p style={{ fontSize: '0.95rem', fontWeight: 500, lineHeight: 1.5 }}>
                    {q.text}
                  </p>

                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 10, fontSize: '0.78rem', color: 'var(--text-muted)' }}>
                    <span>Topic: {q.topic} • Difficulty: {q.difficulty}</span>
                    {q.source_url && (
                      <a href={q.source_url} target="_blank" rel="noreferrer" style={{ color: 'var(--primary)' }}>
                        Source Link ↗
                      </a>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 2: MY LOGGED QUESTIONS (FR-CQ-7, FR-CQ-8) */}
      {activeTab === 'mine' && (
        <div className="card">
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 8 }}>My Reported Interview Questions</h3>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 16 }}>
            Questions you logged from real interviews. Available to you immediately and published to the community after moderation.
          </p>

          {myReports.length === 0 ? (
            <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>You have not reported any questions yet.</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {myReports.map(r => (
                <div key={r.id} style={{ padding: 12, background: 'var(--bg-elevated)', borderRadius: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <strong>{r.company_name} ({r.role_name})</strong>
                    <span className={`badge ${r.status === 'approved' ? 'badge-green' : 'badge-amber'}`}>
                      {r.status}
                    </span>
                  </div>
                  <p style={{ fontSize: '0.9rem' }}>{r.question_text}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* TAB 3: OPERATOR MODERATION QUEUE (FR-CQ-7, Section 6) */}
      {activeTab === 'operator' && user?.is_operator && (
        <div className="card">
          <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 8 }}>🛡️ Moderation Queue</h3>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 16 }}>
            Review pending question statements reported by candidates. Reject any confidential or NDA-violating material.
          </p>

          {pendingReports.length === 0 ? (
            <p style={{ color: 'var(--success)', fontWeight: 600 }}>No reports pending moderation.</p>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
              {pendingReports.map(r => (
                <div key={r.id} style={{ padding: 14, border: '1px solid var(--border-color)', borderRadius: 8 }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <div>
                      <strong>{r.company_name}</strong> • <span>{r.role_name}</span>
                      <span className="badge badge-amber" style={{ marginLeft: 8 }}>{r.round_type}</span>
                    </div>
                    <div style={{ display: 'flex', gap: 6 }}>
                      <button
                        onClick={() => handleModerate(r.id, 'approve')}
                        className="btn-primary"
                        style={{ padding: '4px 10px', fontSize: '0.78rem' }}
                      >
                        ✓ Approve
                      </button>
                      <button
                        onClick={() => handleModerate(r.id, 'reject')}
                        className="btn-danger"
                        style={{ padding: '4px 10px', fontSize: '0.78rem' }}
                      >
                        ✕ Reject
                      </button>
                    </div>
                  </div>
                  <p style={{ fontSize: '0.92rem', marginTop: 6 }}>{r.question_text}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}

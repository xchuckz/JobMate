import React, { useState, useEffect } from 'react';
import { api } from '../api';

export default function DashboardView({ onNavigate }) {
  const [summary, setSummary] = useState(null);
  const [trends, setTrends] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = async () => {
    setLoading(true);
    setError('');
    try {
      const [sumRes, trRes] = await Promise.all([
        api.getDashboardSummary(),
        api.getDashboardTrends()
      ]);
      setSummary(sumRes);
      setTrends(trRes);
    } catch (err) {
      setError(err.message || 'Failed to load dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading) {
    return (
      <div style={{ textAlign: 'center', padding: '60px 0' }}>
        <div className="spinner" style={{ margin: '0 auto 16px', borderColor: 'var(--primary)', borderTopColor: 'transparent' }} />
        <p style={{ color: 'var(--text-muted)' }}>Loading analytics and practice trends...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card" style={{ maxWidth: 600, margin: '40px auto', borderColor: 'var(--danger)' }}>
        <h3 style={{ color: 'var(--danger)', marginBottom: 8 }}>Dashboard Error</h3>
        <p style={{ color: 'var(--text-secondary)', marginBottom: 16 }}>{error}</p>
        <button onClick={loadData} className="btn-primary">Retry</button>
      </div>
    );
  }

  const statusCounts = summary?.applications_by_status || {};
  const followupsDue = summary?.followups_due || [];

  return (
    <div style={{ maxWidth: 1200, margin: '0 auto', padding: '24px 16px' }}>
      {/* Follow-up Alerts (FR-TRK-4) */}
      {followupsDue.length > 0 && (
        <div style={{
          backgroundColor: 'var(--warning-bg)',
          border: '1px solid var(--warning)',
          borderRadius: 'var(--radius-md)',
          padding: '14px 18px',
          marginBottom: 24,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 12
        }}>
          <div>
            <strong style={{ color: 'var(--warning)', display: 'block', fontSize: '0.95rem' }}>
              ⚠️ Follow-ups Due ({followupsDue.length})
            </strong>
            <span style={{ fontSize: '0.85rem', color: 'var(--text-secondary)' }}>
              You have {followupsDue.length} application(s) requiring follow-up action today: {followupsDue.map(f => `${f.company} (${f.role})`).join(', ')}.
            </span>
          </div>
          <button onClick={() => onNavigate('tracker')} className="btn-secondary" style={{ whiteSpace: 'nowrap', fontSize: '0.82rem' }}>
            Open Tracker
          </button>
        </div>
      )}

      {/* Top Banner / Hero */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24, flexWrap: 'wrap', gap: 16 }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800, color: 'var(--text-primary)' }}>
            Candidate Overview
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.92rem' }}>
            Track resume match scores, mock interview progression, and application milestones.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button onClick={() => onNavigate('resumes')} className="btn-primary">
            + Tailor Resume
          </button>
          <button onClick={() => onNavigate('interviews')} className="btn-secondary">
            🎙️ Mock Interview
          </button>
        </div>
      </div>

      {/* Key Metric Counters (FR-DSH-4) */}
      <div className="grid-cols-4" style={{ marginBottom: 24 }}>
        <div className="card">
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
            Practice Streak
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--primary)', marginTop: 4 }}>
            🔥 {summary?.practice_streak_days || 0} <span style={{ fontSize: '1rem', fontWeight: 500 }}>days</span>
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 4 }}>
            Consistent daily practice
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
            Interviews Completed
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--success)', marginTop: 4 }}>
            {summary?.sessions_completed || 0}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 4 }}>
            AI mock sessions with scored feedback
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
            Active Applications
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--text-primary)', marginTop: 4 }}>
            {summary?.total_applications || 0}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 4 }}>
            In pipeline tracker
          </div>
        </div>

        <div className="card">
          <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', fontWeight: 600, textTransform: 'uppercase' }}>
            Interview Stage
          </div>
          <div style={{ fontSize: '2rem', fontWeight: 800, color: 'var(--warning)', marginTop: 4 }}>
            {(statusCounts['interview'] || 0) + (statusCounts['OA'] || 0)}
          </div>
          <div style={{ fontSize: '0.78rem', color: 'var(--text-secondary)', marginTop: 4 }}>
            Online tests & live rounds
          </div>
        </div>
      </div>

      {/* Main Charts / Trends Grid */}
      <div className="grid-cols-2" style={{ marginBottom: 24 }}>
        {/* Interview Score Trends with Dimensions (FR-DSH-2) */}
        <div className="card">
          <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: 12 }}>
            📈 Interview Performance Over Time
          </h3>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 16 }}>
            Overall score and 4-dimension evaluation bars (Relevance, Correctness/STAR, Depth, Clarity).
          </p>

          {trends?.interview_trends?.length === 0 ? (
            <div style={{ padding: '30px 0', textAlign: 'center', color: 'var(--text-muted)' }}>
              No mock interviews completed yet. Complete a session in the Interview Room to see score trends!
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              {trends?.interview_trends?.map((item, idx) => (
                <div key={idx} style={{ padding: '10px 12px', backgroundColor: 'var(--bg-elevated)', borderRadius: 'var(--radius-sm)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                    <span style={{ fontWeight: 600, fontSize: '0.88rem' }}>
                      {item.date} • {item.mode}
                    </span>
                    <span style={{ fontWeight: 700, color: 'var(--primary)' }}>
                      ⭐ {item.overall_score} / 5.0
                    </span>
                  </div>
                  {/* Dimension Bars */}
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 8, fontSize: '0.75rem' }}>
                    <div>
                      <div style={{ color: 'var(--text-muted)' }}>Relevance</div>
                      <div style={{ height: 6, background: '#cbd5e1', borderRadius: 3, marginTop: 3 }}>
                        <div style={{ height: '100%', width: `${(item.dimensions.relevance / 5) * 100}%`, background: '#2563eb', borderRadius: 3 }} />
                      </div>
                      <div style={{ fontWeight: 600, marginTop: 2 }}>{item.dimensions.relevance}</div>
                    </div>
                    <div>
                      <div style={{ color: 'var(--text-muted)' }}>Correct/STAR</div>
                      <div style={{ height: 6, background: '#cbd5e1', borderRadius: 3, marginTop: 3 }}>
                        <div style={{ height: '100%', width: `${(item.dimensions.correctness_or_star / 5) * 100}%`, background: '#16a34a', borderRadius: 3 }} />
                      </div>
                      <div style={{ fontWeight: 600, marginTop: 2 }}>{item.dimensions.correctness_or_star}</div>
                    </div>
                    <div>
                      <div style={{ color: 'var(--text-muted)' }}>Depth</div>
                      <div style={{ height: 6, background: '#cbd5e1', borderRadius: 3, marginTop: 3 }}>
                        <div style={{ height: '100%', width: `${(item.dimensions.depth / 5) * 100}%`, background: '#d97706', borderRadius: 3 }} />
                      </div>
                      <div style={{ fontWeight: 600, marginTop: 2 }}>{item.dimensions.depth}</div>
                    </div>
                    <div>
                      <div style={{ color: 'var(--text-muted)' }}>Clarity</div>
                      <div style={{ height: 6, background: '#cbd5e1', borderRadius: 3, marginTop: 3 }}>
                        <div style={{ height: '100%', width: `${(item.dimensions.clarity / 5) * 100}%`, background: '#8b5cf6', borderRadius: 3 }} />
                      </div>
                      <div style={{ fontWeight: 600, marginTop: 2 }}>{item.dimensions.clarity}</div>
                    </div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Match Score Trends (FR-DSH-1) & Weakest Topics (FR-DSH-3) */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          {/* Match Score Trends */}
          <div className="card">
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: 8 }}>
              🎯 Resume Match Scores
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 12 }}>
              Keyword and skills match scores across tailored job applications.
            </p>
            {trends?.match_score_trends?.length === 0 ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem' }}>
                No resumes analyzed yet. Head over to Resume Lab to compare your resume against a target JD!
              </p>
            ) : (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {trends?.match_score_trends?.map((m, idx) => (
                  <div key={idx} style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
                    <span style={{ fontSize: '0.88rem', fontWeight: 500 }}>{m.company} ({m.date})</span>
                    <div style={{ display: 'flex', alignItems: 'center', gap: 8, width: '45%' }}>
                      <div style={{ flex: 1, height: 8, background: 'var(--bg-elevated)', borderRadius: 4, overflow: 'hidden' }}>
                        <div style={{ height: '100%', width: `${m.score}%`, background: m.score > 70 ? 'var(--success)' : 'var(--primary)' }} />
                      </div>
                      <span style={{ fontSize: '0.85rem', fontWeight: 700, minWidth: 42 }}>{m.score}%</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Weakest Topics (FR-DSH-3) */}
          <div className="card">
            <h3 style={{ fontSize: '1.05rem', fontWeight: 700, marginBottom: 8 }}>
              🎯 Recommended Focus Areas
            </h3>
            <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: 12 }}>
              Ranked gaps from your recent interview practice sessions.
            </p>
            {(!trends?.weakest_topics || trends.weakest_topics.length === 0) ? (
              <p style={{ color: 'var(--text-muted)', fontSize: '0.88rem' }}>
                Complete a mock interview session to identify your top focus areas.
              </p>
            ) : (
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                {trends.weakest_topics.map((topic, idx) => (
                  <div key={idx} style={{
                    padding: '6px 12px',
                    backgroundColor: 'var(--bg-elevated)',
                    border: '1px solid var(--border-color)',
                    borderRadius: 'var(--radius-sm)',
                    fontSize: '0.85rem',
                    display: 'flex',
                    alignItems: 'center',
                    gap: 6
                  }}>
                    <span style={{ color: 'var(--warning)', fontWeight: 'bold' }}>#{idx + 1}</span>
                    <span style={{ fontWeight: 500 }}>{topic.topic}</span>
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

import React, { useState, useEffect } from 'react';
import { api } from '../api';

const STATUS_COLUMNS = [
  { id: 'wishlist', label: 'Wishlist', color: '#94a3b8' },
  { id: 'applied', label: 'Applied', color: '#3b82f6' },
  { id: 'OA', label: 'Online Assessment', color: '#8b5cf6' },
  { id: 'interview', label: 'Interview', color: '#f59e0b' },
  { id: 'offer', label: 'Offer Received', color: '#22c55e' },
  { id: 'rejected', label: 'Rejected', color: '#ef4444' },
  { id: 'withdrawn', label: 'Withdrawn', color: '#64748b' }
];

export default function TrackerView({ onStartInterviewForApp }) {
  const [applications, setApplications] = useState([]);
  const [loading, setLoading] = useState(true);

  // New Application Modal
  const [showAddModal, setShowAddModal] = useState(false);
  const [newCompany, setNewCompany] = useState('');
  const [newRole, setNewRole] = useState('');
  const [newStatus, setNewStatus] = useState('wishlist');
  const [newFollowup, setNewFollowup] = useState('');
  const [newNotes, setNewNotes] = useState('');

  // Log Interview Questions Modal (UI-8, FR-CQ-7, FR-CQ-9)
  const [showLogModal, setShowLogModal] = useState(false);
  const [logApp, setLogApp] = useState(null);
  const [logRoundType, setLogRoundType] = useState('technical');
  const [logQuestionText, setLogQuestionText] = useState('');
  const [logSubmitting, setLogSubmitting] = useState(false);
  const [logNotice, setLogNotice] = useState('');

  const loadApplications = async () => {
    setLoading(true);
    try {
      const data = await api.listApplications();
      setApplications(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadApplications();
  }, []);

  const handleCreateApplication = async (e) => {
    e.preventDefault();
    try {
      await api.createApplication({
        company: newCompany,
        role: newRole,
        status: newStatus,
        followup_on: newFollowup ? new Date(newFollowup).toISOString() : null,
        notes: newNotes
      });
      setShowAddModal(false);
      setNewCompany('');
      setNewRole('');
      setNewNotes('');
      loadApplications();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleStatusChange = async (appId, nextStatus) => {
    try {
      await api.updateApplicationStatus(appId, nextStatus);
      loadApplications();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleDeleteApp = async (appId) => {
    if (!confirm('Are you sure you want to delete this application?')) return;
    try {
      await api.deleteApplication(appId);
      loadApplications();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleExportCSV = async () => {
    try {
      const blob = await api.exportApplicationsCSV();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `applications_${new Date().toISOString().slice(0, 10)}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => window.URL.revokeObjectURL(url), 1000);
    } catch (err) {
      alert(err.message);
    }
  };

  // Submit interview questions from tracker card (FR-CQ-7, FR-CQ-9, UI-8)
  const handleSubmitLogQuestion = async (e) => {
    e.preventDefault();
    setLogSubmitting(true);
    setLogNotice('');
    try {
      const res = await api.submitQuestionReport({
        company_name: logApp.company,
        role_name: logApp.role,
        round_type: logRoundType,
        question_text: logQuestionText
      });
      setLogNotice(res.message);
      setLogQuestionText('');
      setTimeout(() => {
        setShowLogModal(false);
        setLogNotice('');
      }, 2500);
    } catch (err) {
      alert(err.message);
    } finally {
      setLogSubmitting(false);
    }
  };

  return (
    <div style={{ maxWidth: 1400, margin: '0 auto', padding: '24px 16px' }}>
      {/* Top Header */}
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 20, flexWrap: 'wrap', gap: 12 }}>
        <div>
          <h1 style={{ fontSize: '1.6rem', fontWeight: 800 }}>Job Application Kanban</h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
            Track application stages, follow-up deadlines, and log real interview questions.
          </p>
        </div>
        <div style={{ display: 'flex', gap: 10 }}>
          <button onClick={handleExportCSV} className="btn-secondary">
            📥 Export CSV
          </button>
          <button onClick={() => setShowAddModal(true)} className="btn-primary">
            + Add Application
          </button>
        </div>
      </div>

      {/* Kanban Board (FR-TRK-2) */}
      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
        gap: 14,
        alignItems: 'start'
      }}>
        {STATUS_COLUMNS.map(col => {
          const colApps = applications.filter(a => a.status === col.id);
          return (
            <div
              key={col.id}
              style={{
                backgroundColor: 'var(--bg-elevated)',
                borderRadius: 'var(--radius-md)',
                padding: 12,
                minHeight: 400
              }}
            >
              {/* Column Header */}
              <div style={{
                display: 'flex',
                justifyContent: 'space-between',
                alignItems: 'center',
                marginBottom: 12,
                paddingBottom: 8,
                borderBottom: `2px solid ${col.color}`
              }}>
                <span style={{ fontWeight: 700, fontSize: '0.88rem' }}>{col.label}</span>
                <span className="badge" style={{ backgroundColor: 'var(--bg-surface)' }}>
                  {colApps.length}
                </span>
              </div>

              {/* Cards */}
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
                {colApps.map(app => (
                  <div
                    key={app.id}
                    className="card"
                    style={{ padding: 12, borderLeft: `4px solid ${col.color}` }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                      <strong style={{ fontSize: '0.95rem' }}>{app.company}</strong>
                      <button
                        onClick={() => handleDeleteApp(app.id)}
                        style={{ color: 'var(--text-muted)', fontSize: '0.8rem' }}
                        title="Delete"
                      >
                        ✕
                      </button>
                    </div>

                    <div style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', marginTop: 2 }}>
                      {app.role}
                    </div>

                    {/* Follow-up flag (FR-TRK-4) */}
                    {app.followup_on && (
                      <div style={{ fontSize: '0.75rem', color: 'var(--warning)', marginTop: 6, display: 'flex', alignItems: 'center', gap: 4 }}>
                        📅 Follow-up: {new Date(app.followup_on).toLocaleDateString()}
                      </div>
                    )}

                    {app.notes && (
                      <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 6, fontStyle: 'italic' }}>
                        "{app.notes}"
                      </div>
                    )}

                    {/* Status Mover Dropdown */}
                    <div style={{ marginTop: 10, display: 'flex', gap: 6, alignItems: 'center' }}>
                      <select
                        value={app.status}
                        onChange={(e) => handleStatusChange(app.id, e.target.value)}
                        style={{ fontSize: '0.75rem', padding: '3px 6px' }}
                      >
                        {STATUS_COLUMNS.map(s => (
                          <option key={s.id} value={s.id}>{s.label}</option>
                        ))}
                      </select>
                    </div>

                    {/* Action shortcuts */}
                    <div style={{ marginTop: 10, borderTop: '1px solid var(--border-color)', paddingTop: 8, display: 'flex', gap: 6 }}>
                      <button
                        onClick={() => {
                          setLogApp(app);
                          setShowLogModal(true);
                        }}
                        className="btn-secondary"
                        style={{ fontSize: '0.72rem', padding: '3px 8px', flex: 1 }}
                        title="Log real questions from your interview"
                      >
                        ✍️ Log Questions
                      </button>
                      <button
                        onClick={() => onStartInterviewForApp(app.company, app.role)}
                        className="btn-secondary"
                        style={{ fontSize: '0.72rem', padding: '3px 8px', flex: 1 }}
                        title="Start mock practice for this company"
                      >
                        🎙️ Mock
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          );
        })}
      </div>

      {/* ADD APPLICATION MODAL */}
      {showAddModal && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          backgroundColor: 'rgba(0,0,0,0.5)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 100,
          padding: 16
        }}>
          <div className="card" style={{ maxWidth: 480, width: '100%', padding: 24 }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 800, marginBottom: 16 }}>Add Job Application</h3>
            <form onSubmit={handleCreateApplication} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Company</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Netflix"
                  value={newCompany}
                  onChange={(e) => setNewCompany(e.target.value)}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Role Title</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Senior Software Engineer"
                  value={newRole}
                  onChange={(e) => setNewRole(e.target.value)}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Status</label>
                <select value={newStatus} onChange={(e) => setNewStatus(e.target.value)}>
                  {STATUS_COLUMNS.map(s => <option key={s.id} value={s.id}>{s.label}</option>)}
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Follow-Up Date</label>
                <input
                  type="date"
                  value={newFollowup}
                  onChange={(e) => setNewFollowup(e.target.value)}
                />
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Notes</label>
                <textarea
                  rows={3}
                  placeholder="Referral name, recruiter email, or key talking points..."
                  value={newNotes}
                  onChange={(e) => setNewNotes(e.target.value)}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 10 }}>
                <button type="button" onClick={() => setShowAddModal(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" className="btn-primary">
                  Create Application
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* LOG INTERVIEW QUESTIONS MODAL (UI-8, FR-CQ-7, FR-CQ-9) */}
      {showLogModal && logApp && (
        <div style={{
          position: 'fixed',
          top: 0, left: 0, right: 0, bottom: 0,
          backgroundColor: 'rgba(0,0,0,0.5)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          zIndex: 100,
          padding: 16
        }}>
          <div className="card" style={{ maxWidth: 540, width: '100%', padding: 24 }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 800, marginBottom: 8 }}>
              Log Real Interview Questions: {logApp.company}
            </h3>

            {/* Mandatory NDA / Confidentiality Warning UI-8 [S], FR-CQ-9 [M] */}
            <div style={{
              backgroundColor: 'var(--warning-bg)',
              border: '1px solid var(--warning)',
              color: 'var(--warning)',
              padding: '10px 14px',
              borderRadius: 'var(--radius-sm)',
              fontSize: '0.8rem',
              marginBottom: 16
            }}>
              <strong>⚠️ Confidentiality & NDA Policy:</strong> Submit question statements only. Do NOT include answer keys, proprietary test material, confidential assessment content, or internal company information. Respect your NDA and company policies.
            </div>

            {logNotice && (
              <div style={{ padding: '10px 14px', background: 'var(--success-bg)', color: 'var(--success)', borderRadius: 6, fontSize: '0.85rem', marginBottom: 14 }}>
                {logNotice}
              </div>
            )}

            <form onSubmit={handleSubmitLogQuestion} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Interview Round</label>
                <select value={logRoundType} onChange={(e) => setLogRoundType(e.target.value)}>
                  <option value="technical">Technical Round</option>
                  <option value="OA">Online Assessment (OA)</option>
                  <option value="HR">HR / Culture Fit</option>
                  <option value="managerial">Managerial / System Architecture</option>
                </select>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>
                  Question Statement
                </label>
                <textarea
                  rows={4}
                  required
                  placeholder="e.g. Design a distributed rate limiter supporting sliding windows across multiple microservices..."
                  value={logQuestionText}
                  onChange={(e) => setLogQuestionText(e.target.value)}
                />
              </div>

              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10 }}>
                <button type="button" onClick={() => setShowLogModal(false)} className="btn-secondary">
                  Cancel
                </button>
                <button type="submit" disabled={logSubmitting || !logQuestionText.trim()} className="btn-primary">
                  {logSubmitting ? <span className="spinner" /> : 'Submit Question Anonymously'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}

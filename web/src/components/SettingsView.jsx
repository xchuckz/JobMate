import React, { useState, useEffect } from 'react';
import { api } from '../api';

export default function SettingsView({ user, onUserUpdate, onLogout }) {
  const [targetRoles, setTargetRoles] = useState('');
  const [experienceLevel, setExperienceLevel] = useState('Mid-Level');
  const [techStack, setTechStack] = useState('');
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState('');

  useEffect(() => {
    if (user?.profile) {
      setTargetRoles((user.profile.target_roles || []).join(', '));
      setExperienceLevel(user.profile.experience_level || 'Mid-Level');
      setTechStack((user.profile.preferred_technologies || []).join(', '));
    }
  }, [user]);

  const handleSaveProfile = async (e) => {
    e.preventDefault();
    setSaving(true);
    setSaveMessage('');
    try {
      const updatedUser = await api.updateProfile({
        target_roles: targetRoles.split(',').map(s => s.trim()).filter(Boolean),
        experience_level: experienceLevel,
        preferred_technologies: techStack.split(',').map(s => s.trim()).filter(Boolean)
      });
      onUserUpdate(updatedUser);
      setSaveMessage('Profile settings updated successfully!');
      setTimeout(() => setSaveMessage(''), 3000);
    } catch (err) {
      alert(err.message);
    } finally {
      setSaving(false);
    }
  };

  const handleDeleteAccount = async () => {
    const confirmation = prompt('Are you sure? This action is irreversible and permanently deletes your account, resumes, analyses, sessions, and applications. Type DELETE to confirm:');
    if (confirmation !== 'DELETE') return;

    try {
      await api.deleteAccount();
      alert('Your account and all associated data have been permanently deleted.');
      onLogout();
    } catch (err) {
      alert(err.message);
    }
  };

  return (
    <div style={{ maxWidth: 760, margin: '0 auto', padding: '24px 16px' }}>
      <h1 style={{ fontSize: '1.6rem', fontWeight: 800, marginBottom: 4 }}>Account & Candidate Profile</h1>
      <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: 24 }}>
        Configure target engineering roles, experience level, and data privacy preferences (FR-AUTH-4).
      </p>

      {saveMessage && (
        <div style={{ padding: '10px 14px', background: 'var(--success-bg)', color: 'var(--success)', borderRadius: 6, marginBottom: 16 }}>
          {saveMessage}
        </div>
      )}

      {/* Profile Form (FR-AUTH-4) */}
      <div className="card" style={{ marginBottom: 24 }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 16 }}>Target Career Preferences</h3>
        <form onSubmit={handleSaveProfile} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
              Account Email
            </label>
            <input type="text" disabled value={user?.email || ''} style={{ opacity: 0.7 }} />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
              Target Role Titles (comma separated)
            </label>
            <input
              type="text"
              placeholder="e.g. Senior Backend Engineer, Systems Engineer, Platform Lead"
              value={targetRoles}
              onChange={(e) => setTargetRoles(e.target.value)}
            />
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
              Experience Level
            </label>
            <select value={experienceLevel} onChange={(e) => setExperienceLevel(e.target.value)}>
              <option value="Entry-Level">Entry-Level (0 - 2 years)</option>
              <option value="Mid-Level">Mid-Level (2 - 5 years)</option>
              <option value="Senior">Senior (5 - 8 years)</option>
              <option value="Staff / Principal">Staff / Principal (8+ years)</option>
            </select>
          </div>

          <div>
            <label style={{ display: 'block', fontSize: '0.85rem', fontWeight: 600, marginBottom: 4 }}>
              Preferred Technologies & Tech Stack
            </label>
            <input
              type="text"
              placeholder="e.g. Python, FastAPI, Docker, Kubernetes, PostgreSQL"
              value={techStack}
              onChange={(e) => setTechStack(e.target.value)}
            />
          </div>

          <div>
            <button type="submit" disabled={saving} className="btn-primary" style={{ padding: '9px 20px' }}>
              {saving ? <span className="spinner" /> : 'Save Profile Preferences'}
            </button>
          </div>
        </form>
      </div>

      {/* Free Software & Privacy Transparency (Section 8 Non-Functional, Appendix C) */}
      <div className="card" style={{ marginBottom: 24, backgroundColor: 'var(--bg-elevated)' }}>
        <h3 style={{ fontSize: '1rem', fontWeight: 700, marginBottom: 8 }}>
          🔒 Privacy & Zero Cost Architecture Notice
        </h3>
        <p style={{ fontSize: '0.82rem', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
          All contact details (emails, phone numbers, addresses) are stripped before sending any text to external LLMs.
          The platform operates entirely under open-source licenses and free tiers (Gemini, Groq, OpenRouter, Valkey, PostgreSQL, WeasyPrint, Celery).
          No user data is ever sold or shared with commercial ATS vendors.
        </p>
      </div>

      {/* Danger Zone: Account Deletion (FR-AUTH-5) */}
      <div className="card" style={{ borderColor: 'var(--danger)' }}>
        <h3 style={{ fontSize: '1.1rem', fontWeight: 700, color: 'var(--danger)', marginBottom: 8 }}>
          Danger Zone: Delete Account
        </h3>
        <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: 16 }}>
          Permanently remove your account and all associated resumes, match analyses, interview sessions, and job applications in a single atomic transaction (FR-AUTH-5).
        </p>
        <button onClick={handleDeleteAccount} className="btn-danger">
          Delete My Account & Data
        </button>
      </div>
    </div>
  );
}

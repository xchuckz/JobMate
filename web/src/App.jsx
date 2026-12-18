import React, { useState, useEffect } from 'react';
import Navbar from './components/Navbar';
import AuthView from './components/AuthView';
import DashboardView from './components/DashboardView';
import ResumeLabView from './components/ResumeLabView';
import InterviewRoomView from './components/InterviewRoomView';
import TrackerView from './components/TrackerView';
import QuestionBankView from './components/QuestionBankView';
import SettingsView from './components/SettingsView';
import { api, getStoredToken, setStoredToken } from './api';

export default function App() {
  const [user, setUser] = useState(null);
  const [loadingUser, setLoadingUser] = useState(true);
  const [activeTab, setActiveTab] = useState('dashboard');
  const [theme, setTheme] = useState(localStorage.getItem('cp_theme') || 'light');

  // Cross-linking state (from tracker to interview room)
  const [interviewCompany, setInterviewCompany] = useState('');
  const [interviewRole, setInterviewRole] = useState('');

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('cp_theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme(t => (t === 'light' ? 'dark' : 'light'));
  };

  useEffect(() => {
    const token = getStoredToken();
    if (token) {
      api.getMe()
        .then(u => setUser(u))
        .catch(() => {
          setStoredToken('');
          setUser(null);
        })
        .finally(() => setLoadingUser(false));
      return;
    }

    // Restore session silently via HttpOnly refresh cookie
    api.refresh()
      .then(data => {
        setStoredToken(data.access_token);
        setUser(data.user);
      })
      .catch(() => {
        setStoredToken('');
        setUser(null);
      })
      .finally(() => setLoadingUser(false));
  }, []);

  const handleLogout = async () => {
    try {
      await api.logout();
    } catch (_) {}
    setStoredToken('');
    setUser(null);
  };

  const handleStartInterviewForApp = (company, role) => {
    setInterviewCompany(company);
    setInterviewRole(role);
    setActiveTab('interviews');
  };

  if (loadingUser) {
    return (
      <div style={{
        minHeight: '100vh',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        backgroundColor: 'var(--bg-primary)'
      }}>
        <div className="spinner" style={{ borderColor: 'var(--primary)', borderTopColor: 'transparent', width: 32, height: 32 }} />
      </div>
    );
  }

  if (!user) {
    return <AuthView onAuthSuccess={setUser} />;
  }

  return (
    <div style={{ minHeight: '100vh', display: 'flex', flexDirection: 'column' }}>
      <Navbar
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        user={user}
        onLogout={handleLogout}
        theme={theme}
        toggleTheme={toggleTheme}
      />

      <main style={{ flex: 1, paddingBottom: 40 }}>
        {activeTab === 'dashboard' && <DashboardView onNavigate={setActiveTab} />}
        {activeTab === 'resumes' && <ResumeLabView />}
        {activeTab === 'interviews' && (
          <InterviewRoomView
            initialCompany={interviewCompany}
            initialRole={interviewRole}
          />
        )}
        {activeTab === 'tracker' && (
          <TrackerView onStartInterviewForApp={handleStartInterviewForApp} />
        )}
        {activeTab === 'qbank' && <QuestionBankView user={user} />}
        {activeTab === 'settings' && (
          <SettingsView
            user={user}
            onUserUpdate={setUser}
            onLogout={handleLogout}
          />
        )}
      </main>
    </div>
  );
}

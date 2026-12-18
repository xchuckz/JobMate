import React, { useState, useEffect } from 'react';
import { api } from '../api';

export default function ResumeLabView() {
  const [resumes, setResumes] = useState([]);
  const [jds, setJds] = useState([]);
  const [selectedResumeId, setSelectedResumeId] = useState('');
  const [selectedJdId, setSelectedJdId] = useState('');
  const [activeSubTab, setActiveSubTab] = useState('resumes'); // resumes, jds, analyze, tailor, cover_letter

  // Upload state
  const [uploadFile, setUploadFile] = useState(null);
  const [uploadLabel, setUploadLabel] = useState('My Resume');
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');

  // Resume Editor State (FR-RES-4)
  const [editingResume, setEditingResume] = useState(null);
  const [saveSuccess, setSaveSuccess] = useState('');

  // JD Form State (FR-RES-5)
  const [jdCompany, setJdCompany] = useState('');
  const [jdTitle, setJdTitle] = useState('');
  const [jdRawText, setJdRawText] = useState('');
  const [jdUrl, setJdUrl] = useState('');
  const [savingJd, setSavingJd] = useState(false);

  // Analysis State (FR-RES-7)
  const [analysis, setAnalysis] = useState(null);
  const [analyzing, setAnalyzing] = useState(false);
  const [analysisError, setAnalysisError] = useState('');

  // Bullet Rewriter State (FR-RES-9, 10, UI-4)
  const [selectedBullet, setSelectedBullet] = useState('');
  const [customBullet, setCustomBullet] = useState('');
  const [rewrites, setRewrites] = useState(null);
  const [rewriting, setRewriting] = useState(false);
  const [rewriteError, setRewriteError] = useState('');
  const [rewriteSuccess, setRewriteSuccess] = useState('');

  // Cover Letter State (FR-RES-12)
  const [coverLetter, setCoverLetter] = useState(null);
  const [generatingLetter, setGeneratingLetter] = useState(false);

  // Export State (FR-RES-13)
  const [exportingFormat, setExportingFormat] = useState('');
  const [exportError, setExportError] = useState('');

  // Diff State (FR-RES-14)
  const [showDiff, setShowDiff] = useState(false);
  const [diffOriginal, setDiffOriginal] = useState('');
  const [diffTailored, setDiffTailored] = useState('');

  const loadData = async () => {
    try {
      const [rList, jList] = await Promise.all([
        api.listResumes(),
        api.listJDs()
      ]);
      setResumes(rList);
      setJds(jList);
      if (rList.length > 0 && !selectedResumeId) {
        setSelectedResumeId(rList[0].id);
        setEditingResume(rList[0]);
      }
      if (jList.length > 0 && !selectedJdId) setSelectedJdId(jList[0].id);
    } catch (e) {
      console.error(e);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  // Keep editingResume synced with selectedResumeId so Tab 1 & Tab 4 always show the chosen resume
  useEffect(() => {
    if (!selectedResumeId || resumes.length === 0) return;
    const found = resumes.find(r => r.id === selectedResumeId);
    if (found && (!editingResume || editingResume.id !== found.id)) {
      setEditingResume(found);
    }
  }, [selectedResumeId, resumes]);

  const handleFileUpload = async (e) => {
    e.preventDefault();
    if (!uploadFile) return;

    setUploading(true);
    setUploadError('');
    try {
      const formData = new FormData();
      formData.append('file', uploadFile);
      formData.append('label', uploadLabel);
      const newResume = await api.uploadResume(formData);
      setUploadFile(null);
      await loadData();
      setSelectedResumeId(newResume.id);
      setEditingResume(newResume);
      setActiveSubTab('resumes');
    } catch (err) {
      setUploadError(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleSaveParsedResume = async () => {
    if (!editingResume) return;
    try {
      await api.updateResume(editingResume.id, editingResume.parsed);
      setSaveSuccess('Resume updated successfully!');
      setTimeout(() => setSaveSuccess(''), 3000);
      await loadData();
    } catch (err) {
      alert(err.message);
    }
  };

  const handleCreateJd = async (e) => {
    e.preventDefault();
    setSavingJd(true);
    try {
      const newJd = await api.createJD({
        company: jdCompany,
        title: jdTitle,
        raw_text: jdRawText,
        url: jdUrl || null
      });
      setJdCompany('');
      setJdTitle('');
      setJdRawText('');
      setJdUrl('');
      await loadData();
      setSelectedJdId(newJd.id);
      setActiveSubTab('analyze');
    } catch (err) {
      alert(err.message);
    } finally {
      setSavingJd(false);
    }
  };

  const handleRunAnalysis = async () => {
    if (!selectedResumeId || !selectedJdId) {
      setAnalysisError('Please select both a resume and a job description.');
      return;
    }
    setAnalyzing(true);
    setAnalysisError('');
    try {
      const res = await api.createAnalysis(selectedResumeId, selectedJdId);
      setAnalysis(res);
      setActiveSubTab('analyze');
    } catch (err) {
      setAnalysisError(err.message || 'Analysis failed');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleRequestRewrite = async (bulletText) => {
    const cleanText = (bulletText || '').trim();
    if (!cleanText) return;
    const resumeId = editingResume?.id || selectedResumeId;
    if (!resumeId) {
      setRewriteError('Please upload or select a resume first.');
      return;
    }

    setSelectedBullet(cleanText);
    setRewriteError('');
    setRewriteSuccess('');
    setRewriting(true);
    try {
      const targetJd = jds.find(j => j.id === selectedJdId);
      const jobContext = targetJd ? `${targetJd.title} at ${targetJd.company}` : 'Software Engineer';
      let res;
      if (analysis?.id && analysis.resume_id === resumeId) {
        res = await api.rewriteBullet(analysis.id, cleanText, jobContext, resumeId);
      } else {
        res = await api.rewriteResumeBullet(resumeId, cleanText, jobContext);
      }
      setRewrites(res);
    } catch (err) {
      setRewriteError(err.message || 'Failed to generate bullet rewrites.');
    } finally {
      setRewriting(false);
    }
  };

  // UI-4: Rewrites are never auto-applied; user accepts each one explicitly
  const handleAcceptRewrite = async (newBullet) => {
    const baseResume = (editingResume && editingResume.id === selectedResumeId) ? editingResume : currentResumeObj;
    if (!baseResume) return;

    const currentExp = (baseResume.parsed?.experience || []).map(exp => ({
      ...exp,
      bullets: [...(exp.bullets || [])]
    }));

    let replaced = false;
    for (let exp of currentExp) {
      const idx = exp.bullets.indexOf(selectedBullet);
      if (idx !== -1) {
        exp.bullets[idx] = newBullet;
        replaced = true;
        break;
      }
    }

    // If custom bullet wasn't in existing experience bullets, append it to the first experience role
    if (!replaced && currentExp.length > 0) {
      currentExp[0].bullets.push(newBullet);
      replaced = true;
    }

    if (replaced) {
      const updatedParsed = { ...baseResume.parsed, experience: currentExp };
      const updatedResume = { ...baseResume, parsed: updatedParsed };
      setEditingResume(updatedResume);
      setResumes(prev => prev.map(r => (r.id === updatedResume.id ? updatedResume : r)));
      setDiffOriginal(selectedBullet);
      setDiffTailored(newBullet);
      setRewrites(null);

      try {
        await api.updateResume(baseResume.id, updatedParsed);
        if (analysis?.id && analysis.resume_id === baseResume.id) {
          await api.saveTailoredResume(analysis.id, updatedParsed);
        }
        setRewriteSuccess('Variant accepted and saved to your tailored resume! Exports will now use this updated bullet.');
      } catch (err) {
        setRewriteError(`Applied locally, but failed to persist: ${err.message}`);
      }
    }
  };

  const handleGenerateCoverLetter = async () => {
    if (!analysis) {
      alert('Please run a Match Analysis first so the cover letter is tailored to a target job.');
      return;
    }
    setGeneratingLetter(true);
    try {
      const res = await api.generateCoverLetter(analysis.id);
      setCoverLetter(res);
      setActiveSubTab('cover_letter');
    } catch (err) {
      alert(err.message);
    } finally {
      setGeneratingLetter(false);
    }
  };

  const handleExport = async (format) => {
    const resumeId = editingResume?.id || selectedResumeId;
    if (!analysis && !resumeId) {
      setExportError('Please select a resume or run a match analysis first.');
      return;
    }
    setExportingFormat(format);
    setExportError('');
    try {
      const targetJd = jds.find(j => j.id === selectedJdId);
      const blob = analysis
        ? await api.exportResume(analysis.id, format)
        : await api.exportResumeDirect(resumeId, format, targetJd?.company || 'Tailored');
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      const safeCompany = (targetJd?.company || 'Tailored').replace(/[^A-Za-z0-9._-]+/g, '_');
      a.download = `${safeCompany}_Resume.${format === 'docx' ? 'docx' : 'pdf'}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => window.URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setExportError(err.message || `Failed to export ${format.toUpperCase()}`);
    } finally {
      setExportingFormat('');
    }
  };

  const currentResumeObj = resumes.find(r => r.id === selectedResumeId);

  return (
    <div style={{ maxWidth: 1200, margin: '0 auto', padding: '24px 16px' }}>
      {/* Sub Tabs */}
      <div style={{
        display: 'flex',
        gap: 8,
        borderBottom: '1px solid var(--border-color)',
        paddingBottom: 12,
        marginBottom: 24,
        overflowX: 'auto'
      }}>
        {[
          { id: 'resumes', label: `Resumes (${resumes.length}/10)` },
          { id: 'jds', label: `Target Jobs (${jds.length})` },
          { id: 'analyze', label: 'Match Analysis' },
          { id: 'tailor', label: 'Tailor & Rewrites' },
          { id: 'cover_letter', label: 'Cover Letter' }
        ].map(tab => (
          <button
            key={tab.id}
            onClick={() => {
              setActiveSubTab(tab.id);
              if (tab.id === 'resumes' && currentResumeObj) setEditingResume(currentResumeObj);
            }}
            className={activeSubTab === tab.id ? 'btn-primary' : 'btn-secondary'}
            style={{ fontSize: '0.88rem' }}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* TAB 1: RESUMES & UPLOAD */}
      {activeSubTab === 'resumes' && (
        <div className="grid-cols-2">
          {/* Upload Box (FR-RES-1, 2) */}
          <div className="card">
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 8 }}>
              Upload Resume (PDF or DOCX)
            </h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 16 }}>
              Maximum 5 MB. PDF or DOCX format. Magic byte signature verified. Up to 10 versions.
            </p>

            {uploadError && (
              <div style={{ padding: '8px 12px', background: 'var(--danger-bg)', color: 'var(--danger)', borderRadius: 6, fontSize: '0.85rem', marginBottom: 14 }}>
                {uploadError}
              </div>
            )}

            <form onSubmit={handleFileUpload} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div>
                <label style={{ display: 'block', fontSize: '0.82rem', fontWeight: 600, marginBottom: 4 }}>
                  Resume Label / Version Name
                </label>
                <input
                  type="text"
                  required
                  placeholder="e.g. Backend Lead 2026"
                  value={uploadLabel}
                  onChange={(e) => setUploadLabel(e.target.value)}
                />
              </div>

              <div style={{
                border: '2px dashed var(--border-color)',
                borderRadius: 'var(--radius-md)',
                padding: '24px 16px',
                textAlign: 'center',
                backgroundColor: 'var(--bg-elevated)'
              }}>
                <input
                  type="file"
                  required
                  accept=".pdf,.docx"
                  onChange={(e) => setUploadFile(e.target.files[0])}
                  style={{ display: 'none' }}
                  id="resume-file-input"
                />
                <label htmlFor="resume-file-input" style={{ cursor: 'pointer' }}>
                  <div style={{ fontSize: '2rem', marginBottom: 8 }}>📄</div>
                  <div style={{ fontWeight: 600, color: 'var(--primary)' }}>
                    {uploadFile ? uploadFile.name : 'Choose PDF or DOCX file'}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)', marginTop: 4 }}>
                    Text-based PDF or DOCX up to 5 MB
                  </div>
                </label>
              </div>

              <button
                type="submit"
                disabled={uploading || !uploadFile}
                className="btn-primary"
              >
                {uploading ? <span className="spinner" /> : 'Parse & Save Resume'}
              </button>
            </form>

            {/* Resume Version Selector */}
            <div style={{ marginTop: 24, borderTop: '1px solid var(--border-color)', paddingTop: 16 }}>
              <h4 style={{ fontSize: '0.9rem', fontWeight: 600, marginBottom: 8 }}>Saved Resumes</h4>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
                {resumes.map(r => (
                  <div
                    key={r.id}
                    onClick={() => { setSelectedResumeId(r.id); setEditingResume(r); }}
                    style={{
                      padding: '8px 12px',
                      borderRadius: 6,
                      border: selectedResumeId === r.id ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                      backgroundColor: selectedResumeId === r.id ? 'var(--primary-light)' : 'var(--bg-surface)',
                      cursor: 'pointer',
                      display: 'flex',
                      justifyContent: 'space-between',
                      alignItems: 'center'
                    }}
                  >
                    <div>
                      <div style={{ fontWeight: 600, fontSize: '0.88rem' }}>{r.label}</div>
                      <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                        Version {r.version} • {new Date(r.created_at).toLocaleDateString()}
                      </div>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        if (confirm('Delete this resume version?')) api.deleteResume(r.id).then(loadData);
                      }}
                      style={{ color: 'var(--danger)', fontSize: '0.8rem' }}
                    >
                      Delete
                    </button>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Parsed Fields Review & Editor (FR-RES-4) */}
          <div className="card">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>
                Review & Edit Parsed Resume
              </h3>
              {saveSuccess && <span style={{ color: 'var(--success)', fontSize: '0.85rem', fontWeight: 600 }}>{saveSuccess}</span>}
            </div>

            {editingResume ? (
              <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>
                    Candidate Name
                  </label>
                  <input
                    type="text"
                    value={editingResume.parsed.contact?.name || ''}
                    onChange={(e) => setEditingResume({
                      ...editingResume,
                      parsed: {
                        ...editingResume.parsed,
                        contact: { ...editingResume.parsed.contact, name: e.target.value }
                      }
                    })}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>
                    Professional Summary
                  </label>
                  <textarea
                    rows={3}
                    value={editingResume.parsed.summary || ''}
                    onChange={(e) => setEditingResume({
                      ...editingResume,
                      parsed: { ...editingResume.parsed, summary: e.target.value }
                    })}
                  />
                </div>

                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>
                    Technical Skills (comma separated)
                  </label>
                  <input
                    type="text"
                    value={(editingResume.parsed.skills || []).join(', ')}
                    onChange={(e) => setEditingResume({
                      ...editingResume,
                      parsed: {
                        ...editingResume.parsed,
                        skills: e.target.value.split(',').map(s => s.trim()).filter(Boolean)
                      }
                    })}
                  />
                </div>

                {/* Experience Bullets */}
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>
                    Experience Bullets
                  </label>
                  <div style={{ display: 'flex', flexDirection: 'column', gap: 8, maxHeight: 220, overflowY: 'auto' }}>
                    {editingResume.parsed.experience?.map((exp, eIdx) => (
                      <div key={eIdx} style={{ padding: 8, background: 'var(--bg-elevated)', borderRadius: 6 }}>
                        <div style={{ fontWeight: 600, fontSize: '0.85rem', marginBottom: 4 }}>
                          {exp.title} ({exp.organisation})
                        </div>
                        {exp.bullets?.map((b, bIdx) => (
                          <div key={bIdx} style={{ display: 'flex', gap: 6, alignItems: 'flex-start', marginBottom: 4 }}>
                            <span style={{ color: 'var(--primary)' }}>•</span>
                            <span style={{ fontSize: '0.82rem', flex: 1 }}>{b}</span>
                            <button
                              onClick={() => {
                                setSelectedBullet(b);
                                setActiveSubTab('tailor');
                                handleRequestRewrite(b);
                              }}
                              className="btn-secondary"
                              style={{ padding: '2px 6px', fontSize: '0.72rem' }}
                            >
                              Rewrite
                            </button>
                          </div>
                        ))}
                      </div>
                    ))}
                  </div>
                </div>

                <button onClick={handleSaveParsedResume} className="btn-primary" style={{ marginTop: 8 }}>
                  💾 Save Resume Edits
                </button>
              </div>
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>
                Select a resume on the left to review or edit parsed sections.
              </p>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: TARGET JOB DESCRIPTIONS */}
      {activeSubTab === 'jds' && (
        <div className="grid-cols-2">
          {/* Paste JD form (FR-RES-5) */}
          <div className="card">
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 8 }}>
              Add Target Job Description (JD)
            </h3>
            <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 16 }}>
              Paste JD text up to 15,000 characters. Optional URL is stored but never fetched (FR-RES-5).
            </p>

            <form onSubmit={handleCreateJd} style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10 }}>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Company</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Stripe"
                    value={jdCompany}
                    onChange={(e) => setJdCompany(e.target.value)}
                  />
                </div>
                <div>
                  <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Role Title</label>
                  <input
                    type="text"
                    required
                    placeholder="e.g. Backend Engineer"
                    value={jdTitle}
                    onChange={(e) => setJdTitle(e.target.value)}
                  />
                </div>
              </div>

              <div>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Job Posting URL (Optional)</label>
                <input
                  type="url"
                  placeholder="https://company.com/careers/..."
                  value={jdUrl}
                  onChange={(e) => setJdUrl(e.target.value)}
                />
              </div>

              <div>
                <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                  <label style={{ fontSize: '0.8rem', fontWeight: 600 }}>Pasted Job Description Text</label>
                  <span style={{ fontSize: '0.75rem', color: jdRawText.length > 14000 ? 'var(--danger)' : 'var(--text-muted)' }}>
                    {jdRawText.length} / 15,000 chars
                  </span>
                </div>
                <textarea
                  rows={8}
                  required
                  maxLength={15000}
                  placeholder="Paste the full job description text here..."
                  value={jdRawText}
                  onChange={(e) => setJdRawText(e.target.value)}
                />
              </div>

              <button type="submit" disabled={savingJd} className="btn-primary">
                {savingJd ? <span className="spinner" /> : 'Save Job Description'}
              </button>
            </form>
          </div>

          {/* List of saved JDs */}
          <div className="card">
            <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 12 }}>Saved Job Descriptions</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {jds.map(j => (
                <div
                  key={j.id}
                  style={{
                    padding: 12,
                    borderRadius: 8,
                    border: selectedJdId === j.id ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                    backgroundColor: selectedJdId === j.id ? 'var(--primary-light)' : 'var(--bg-surface)',
                    display: 'flex',
                    justifyContent: 'space-between',
                    alignItems: 'center'
                  }}
                >
                  <div>
                    <div style={{ fontWeight: 700 }}>{j.company} – {j.title}</div>
                    <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', marginTop: 2 }}>
                      Required skills: {(j.parsed.required_skills || []).slice(0, 4).join(', ')}
                    </div>
                  </div>
                  <div style={{ display: 'flex', gap: 6 }}>
                    <button
                      onClick={() => { setSelectedJdId(j.id); setActiveSubTab('analyze'); }}
                      className="btn-primary"
                      style={{ padding: '5px 10px', fontSize: '0.78rem' }}
                    >
                      Analyze
                    </button>
                    <button
                      onClick={() => { if (confirm('Delete JD?')) api.deleteJD(j.id).then(loadData); }}
                      style={{ color: 'var(--danger)', fontSize: '0.8rem', padding: '0 6px' }}
                    >
                      ✕
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: MATCH ANALYSIS (FR-RES-7, UI-3, FR-RES-11) */}
      {activeSubTab === 'analyze' && (
        <div>
          {/* Selection Header */}
          <div className="card" style={{ marginBottom: 24, display: 'flex', gap: 16, alignItems: 'center', flexWrap: 'wrap' }}>
            <div style={{ flex: 1, minWidth: 200 }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Selected Resume</label>
              <select value={selectedResumeId} onChange={(e) => setSelectedResumeId(e.target.value)}>
                {resumes.map(r => <option key={r.id} value={r.id}>{r.label} (v{r.version})</option>)}
              </select>
            </div>

            <div style={{ flex: 1, minWidth: 200 }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Target Job Description</label>
              <select value={selectedJdId} onChange={(e) => setSelectedJdId(e.target.value)}>
                {jds.map(j => <option key={j.id} value={j.id}>{j.company} – {j.title}</option>)}
              </select>
            </div>

            <div style={{ alignSelf: 'flex-end' }}>
              <button onClick={handleRunAnalysis} disabled={analyzing} className="btn-primary" style={{ padding: '9px 24px' }}>
                {analyzing ? <span className="spinner" /> : 'Run Match Analysis'}
              </button>
            </div>
          </div>

          {analysisError && (
            <div style={{ padding: '12px', background: 'var(--danger-bg)', color: 'var(--danger)', borderRadius: 8, marginBottom: 20 }}>
              {analysisError}
            </div>
          )}

          {/* Results Display */}
          {analysis && (
            <div style={{ display: 'flex', flexDirection: 'column', gap: 20 }}>
              {/* Match Score Banner with Mandatory Disclaimer (UI-3) */}
              <div className="card" style={{
                textAlign: 'center',
                padding: '32px 20px',
                background: 'linear-gradient(to bottom, var(--bg-surface), var(--bg-elevated))'
              }}>
                <div style={{ fontSize: '3.6rem', fontWeight: 900, color: analysis.score >= 70 ? 'var(--success)' : 'var(--primary)' }}>
                  {analysis.score}<span style={{ fontSize: '1.8rem' }}>/100</span>
                </div>
                {/* Mandatory Disclaimer Label UI-3 [M] */}
                <div style={{
                  display: 'inline-block',
                  backgroundColor: 'var(--warning-bg)',
                  color: 'var(--warning)',
                  fontWeight: 700,
                  fontSize: '0.88rem',
                  padding: '6px 16px',
                  borderRadius: 9999,
                  border: '1px solid var(--warning)',
                  marginTop: 8
                }}>
                  keyword and skills match, not an ATS score
                </div>
                <div style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginTop: 10, maxWidth: 600, margin: '10px auto 0' }}>
                  Computed via Formula 4.2.1: 50% Required Skills (R) + 15% Preferred Skills (P) + 25% Cosine Embedding Similarity (S) + 10% TF-IDF Keyword Coverage (K).
                </div>
              </div>

              {/* Score Breakdown (R, P, S, K) */}
              <div className="grid-cols-4">
                <div className="card">
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Required Skills (R, 50%)</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 800, marginTop: 4 }}>
                    {analysis.breakdown?.matched_required_count || 0} / {analysis.breakdown?.total_required_count || 0}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                    Weight: 0.50 • Match: {((analysis.breakdown?.R_required_skills_fraction || 0) * 100).toFixed(0)}%
                  </div>
                </div>

                <div className="card">
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Preferred Skills (P, 15%)</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 800, marginTop: 4 }}>
                    {analysis.breakdown?.matched_preferred_count || 0} / {analysis.breakdown?.total_preferred_count || 0}
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                    Weight: 0.15 • Match: {((analysis.breakdown?.P_preferred_skills_fraction || 0) * 100).toFixed(0)}%
                  </div>
                </div>

                <div className="card">
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Semantic Similarity (S, 25%)</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 800, marginTop: 4 }}>
                    {((analysis.breakdown?.S_embedding_similarity || 0) * 100).toFixed(0)}%
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                    Cosine embedding match
                  </div>
                </div>

                <div className="card">
                  <div style={{ fontSize: '0.78rem', color: 'var(--text-muted)', fontWeight: 600 }}>Top Keywords (K, 10%)</div>
                  <div style={{ fontSize: '1.5rem', fontWeight: 800, marginTop: 4 }}>
                    {analysis.breakdown?.top_keywords_found?.length || 0} / 20
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                    TF-IDF domain keywords
                  </div>
                </div>
              </div>

              {/* Honest Gap Report (FR-RES-11) */}
              <div className="card">
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 8 }}>
                  🛡️ Honest Skills Gap Report
                </h3>
                <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 14 }}>
                  The system never suggests claiming skills you lack. Here are actionable, honest pathways for missing requirements:
                </p>

                {(!analysis.missing_skills || analysis.missing_skills.length === 0) ? (
                  <div style={{ color: 'var(--success)', fontWeight: 600 }}>
                    ✅ Outstanding match! All required skills are verified in your resume.
                  </div>
                ) : (
                  <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: 12 }}>
                    {analysis.missing_skills.map((gap, gIdx) => (
                      <div key={gIdx} style={{
                        padding: 12,
                        borderRadius: 8,
                        backgroundColor: 'var(--bg-elevated)',
                        borderLeft: `4px solid ${gap.type === 'required' ? 'var(--danger)' : 'var(--warning)'}`
                      }}>
                        <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                          <span style={{ fontWeight: 700, fontSize: '0.9rem' }}>{gap.skill}</span>
                          <span className={`badge ${gap.type === 'required' ? 'badge-red' : 'badge-amber'}`} style={{ fontSize: '0.65rem' }}>
                            {gap.type}
                          </span>
                        </div>
                        <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
                          {gap.guidance}
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Next Steps Buttons */}
              {exportError && (
                <div style={{ padding: '10px 14px', background: 'var(--danger-bg)', color: 'var(--danger)', borderRadius: 6, fontSize: '0.85rem' }}>
                  {exportError}
                </div>
              )}
              <div style={{ display: 'flex', gap: 12, justifyContent: 'flex-end', flexWrap: 'wrap' }}>
                <button
                  onClick={() => {
                    if (!editingResume && currentResumeObj) setEditingResume(currentResumeObj);
                    setActiveSubTab('tailor');
                  }}
                  className="btn-primary"
                >
                  Tailor Bullets & Rewrites →
                </button>
                <button onClick={handleGenerateCoverLetter} disabled={generatingLetter} className="btn-secondary">
                  {generatingLetter ? <span className="spinner" /> : 'Draft Cover Letter'}
                </button>
                <button onClick={() => handleExport('docx')} disabled={!!exportingFormat} className="btn-secondary">
                  {exportingFormat === 'docx' ? 'Exporting DOCX...' : '📥 Export DOCX'}
                </button>
                <button onClick={() => handleExport('pdf')} disabled={!!exportingFormat} className="btn-secondary">
                  {exportingFormat === 'pdf' ? 'Exporting PDF...' : '📥 Export PDF'}
                </button>
              </div>
            </div>
          )}
        </div>
      )}

      {/* TAB 4: TAILOR & REWRITE BULLETS (FR-RES-9, 10, UI-4, FR-RES-14) */}
      {activeSubTab === 'tailor' && (() => {
        const activeTailorResume = (editingResume && editingResume.id === selectedResumeId) ? editingResume : currentResumeObj;
        const expList = activeTailorResume?.parsed?.experience || [];
        return (
        <div>
          {/* Resume & Target Context Bar + Direct Export */}
          <div className="card" style={{ marginBottom: 20, display: 'flex', gap: 16, alignItems: 'flex-end', flexWrap: 'wrap' }}>
            <div style={{ flex: 1, minWidth: 200 }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Active Resume</label>
              <select value={selectedResumeId} onChange={(e) => setSelectedResumeId(e.target.value)}>
                {resumes.map(r => <option key={r.id} value={r.id}>{r.label} (v{r.version})</option>)}
              </select>
            </div>
            <div style={{ flex: 1, minWidth: 200 }}>
              <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 4 }}>Target Job Context</label>
              <select value={selectedJdId} onChange={(e) => setSelectedJdId(e.target.value)}>
                {jds.map(j => <option key={j.id} value={j.id}>{j.company} – {j.title}</option>)}
              </select>
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <button onClick={() => handleExport('docx')} disabled={!activeTailorResume || !!exportingFormat} className="btn-secondary">
                {exportingFormat === 'docx' ? 'Exporting...' : '📥 Export DOCX'}
              </button>
              <button onClick={() => handleExport('pdf')} disabled={!activeTailorResume || !!exportingFormat} className="btn-secondary">
                {exportingFormat === 'pdf' ? 'Exporting...' : '📥 Export PDF'}
              </button>
            </div>
          </div>

          {exportError && (
            <div style={{ padding: '10px 14px', background: 'var(--danger-bg)', color: 'var(--danger)', borderRadius: 6, fontSize: '0.85rem', marginBottom: 16 }}>
              {exportError}
            </div>
          )}

          <div className="grid-cols-2">
            {/* Bullet Selector */}
            <div className="card">
              <h3 style={{ fontSize: '1.1rem', fontWeight: 700, marginBottom: 8 }}>
                Select a Bullet to Enhance
              </h3>
              <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 14 }}>
                Click any bullet from your experience to generate strong action-verb rephrasings guarded by our truthfulness validator.
              </p>

              {expList.length === 0 ? (
                <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)', marginBottom: 14 }}>
                  No experience bullets parsed for this resume yet. Paste or type any bullet below to rewrite it, or edit your resume in Tab 1.
                </p>
              ) : (
                expList.map((exp, eIdx) => (
                  <div key={eIdx} style={{ marginBottom: 12 }}>
                    <div style={{ fontSize: '0.85rem', fontWeight: 700, color: 'var(--text-primary)', marginBottom: 4 }}>
                      {exp.title}{exp.organisation ? ` (${exp.organisation})` : ''}
                    </div>
                    {(exp.bullets || []).length === 0 && (
                      <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)', fontStyle: 'italic' }}>No bullets under this role.</div>
                    )}
                    {exp.bullets?.map((b, bIdx) => (
                      <div
                        key={bIdx}
                        onClick={() => handleRequestRewrite(b)}
                        style={{
                          padding: 8,
                          marginBottom: 6,
                          borderRadius: 6,
                          border: selectedBullet === b ? '2px solid var(--primary)' : '1px solid var(--border-color)',
                          backgroundColor: selectedBullet === b ? 'var(--primary-light)' : 'var(--bg-surface)',
                          cursor: 'pointer',
                          fontSize: '0.82rem'
                        }}
                      >
                        • {b}
                      </div>
                    ))}
                  </div>
                ))
              )}

              {/* Custom / Manual Bullet Input */}
              <div style={{ marginTop: 16, borderTop: '1px solid var(--border-color)', paddingTop: 12 }}>
                <label style={{ display: 'block', fontSize: '0.8rem', fontWeight: 600, marginBottom: 6 }}>
                  Or Enter Any Bullet to Rewrite
                </label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    type="text"
                    placeholder="e.g. Built FastAPI endpoints for payment processing..."
                    value={customBullet}
                    onChange={(e) => setCustomBullet(e.target.value)}
                  />
                  <button
                    onClick={() => handleRequestRewrite(customBullet)}
                    disabled={!customBullet.trim() || rewriting}
                    className="btn-primary"
                    style={{ whiteSpace: 'nowrap' }}
                  >
                    Rewrite
                  </button>
                </div>
              </div>
            </div>

            {/* Rewrite Suggestions Panel (UI-4: Never auto-applied) */}
            <div className="card">
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}>
                <h3 style={{ fontSize: '1.1rem', fontWeight: 700 }}>
                  Rewrite Suggestions (Truthfulness Guarded)
                </h3>
                <span className="badge badge-green">Truthfulness Verified</span>
              </div>

              {rewriteError && (
                <div style={{ padding: '8px 12px', background: 'var(--danger-bg)', color: 'var(--danger)', borderRadius: 6, fontSize: '0.85rem', marginBottom: 12 }}>
                  {rewriteError}
                </div>
              )}

              {rewriteSuccess && (
                <div style={{ padding: '8px 12px', background: 'var(--success-bg)', color: 'var(--success)', borderRadius: 6, fontSize: '0.85rem', marginBottom: 12, fontWeight: 600 }}>
                  ✅ {rewriteSuccess}
                </div>
              )}

              {rewriting && (
                <div style={{ textAlign: 'center', padding: '30px 0' }}>
                  <div className="spinner" style={{ margin: '0 auto 10px', borderColor: 'var(--primary)', borderTopColor: 'transparent' }} />
                  <p style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>Generating impactful rewrites without hallucinated numbers or tech...</p>
                </div>
              )}

              {rewrites && !rewriting && (
                <div style={{ display: 'flex', flexDirection: 'column', gap: 14 }}>
                  <div style={{ padding: 10, background: 'var(--bg-elevated)', borderRadius: 6, fontSize: '0.82rem' }}>
                    <strong>Original:</strong> {rewrites.original_bullet}
                  </div>

                  <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)' }}>
                    Accept a variant below to apply and save it to your tailored resume:
                  </div>

                  {rewrites.variants?.map((v, vIdx) => (
                    <div key={vIdx} style={{
                      padding: 12,
                      border: '1px solid var(--border-color)',
                      borderRadius: 8,
                      backgroundColor: 'var(--bg-surface)'
                    }}>
                      <p style={{ fontSize: '0.88rem', marginBottom: 10, lineHeight: 1.4 }}>{v}</p>
                      <button
                        onClick={() => handleAcceptRewrite(v)}
                        className="btn-primary"
                        style={{ fontSize: '0.78rem', padding: '5px 12px' }}
                      >
                        ✓ Accept Variant #{vIdx + 1}
                      </button>
                    </div>
                  ))}
                </div>
              )}

              {/* Diff Preview (FR-RES-14) */}
              {diffOriginal && (
                <div style={{ marginTop: 14, borderTop: '1px solid var(--border-color)', paddingTop: 12 }}>
                  <div style={{ fontSize: '0.82rem', fontWeight: 700, marginBottom: 6 }}>Side-by-Side Diff (Last Accepted)</div>
                  <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, fontSize: '0.75rem' }}>
                    <div style={{ padding: 6, background: 'var(--danger-bg)', borderRadius: 4 }}>
                      <strong style={{ color: 'var(--danger)' }}>Before:</strong> {diffOriginal}
                    </div>
                    <div style={{ padding: 6, background: 'var(--success-bg)', borderRadius: 4 }}>
                      <strong style={{ color: 'var(--success)' }}>After:</strong> {diffTailored}
                    </div>
                  </div>
                </div>
              )}

              {!rewrites && !rewriting && !diffOriginal && (
                <p style={{ color: 'var(--text-muted)', fontSize: '0.85rem' }}>
                  Select a bullet from the left to view suggestions.
                </p>
              )}
            </div>
          </div>
        </div>
        );
      })()}

      {/* TAB 5: COVER LETTER (FR-RES-12) */}
      {activeSubTab === 'cover_letter' && (
        <div className="card" style={{ maxWidth: 800, margin: '0 auto' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 8 }}>
            <h3 style={{ fontSize: '1.2rem', fontWeight: 700 }}>
              Draft Cover Letter (Max 300 words)
            </h3>
            {coverLetter && (
              <button onClick={handleGenerateCoverLetter} disabled={generatingLetter} className="btn-secondary" style={{ fontSize: '0.8rem' }}>
                {generatingLetter ? 'Regenerating...' : '🔄 Regenerate'}
              </button>
            )}
          </div>
          <p style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: 12 }}>
            Grounded strictly in your resume facts, concrete experience bullets, and target company JD.
          </p>

          {coverLetter?.matched_skills?.length > 0 && (
            <div style={{ marginBottom: 14, display: 'flex', flexWrap: 'wrap', gap: 6, alignItems: 'center' }}>
              <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)' }}>Aligned Skills Highlighted:</span>
              {coverLetter.matched_skills.map((s, i) => (
                <span key={i} className="badge badge-blue" style={{ fontSize: '0.72rem' }}>{s}</span>
              ))}
            </div>
          )}

          {coverLetter ? (
            <div>
              <textarea
                rows={13}
                value={coverLetter.letter}
                onChange={(e) => setCoverLetter({ ...coverLetter, letter: e.target.value })}
                style={{ fontFamily: 'Georgia, serif', lineHeight: 1.6, fontSize: '0.95rem' }}
              />
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 12 }}>
                {(() => {
                  const wc = coverLetter.letter.split(/\s+/).filter(Boolean).length;
                  return (
                    <span style={{ fontSize: '0.8rem', color: wc > 300 ? 'var(--danger)' : 'var(--text-muted)', fontWeight: wc > 300 ? 600 : 400 }}>
                      Word count: {wc} / 300
                    </span>
                  );
                })()}
                <button
                  onClick={() => {
                    navigator.clipboard.writeText(coverLetter.letter);
                    alert('Cover letter copied to clipboard!');
                  }}
                  className="btn-primary"
                >
                  📋 Copy to Clipboard
                </button>
              </div>
            </div>
          ) : (
            <div style={{ textAlign: 'center', padding: '30px 0' }}>
              <button onClick={handleGenerateCoverLetter} disabled={generatingLetter} className="btn-primary">
                {generatingLetter ? <span className="spinner" /> : 'Generate Cover Letter'}
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

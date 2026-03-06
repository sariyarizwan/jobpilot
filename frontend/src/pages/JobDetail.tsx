import { useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { jobs as jobsApi, scoring, contacts, outreach } from '../api/client'

const USER_RESUME_ID = localStorage.getItem('resume_id') || ''
const SCORE_COLOR = (s: number) => s >= 70 ? 'var(--success)' : s >= 45 ? 'var(--warning)' : 'var(--danger)'

function ScoreBar({ label, value }: { label: string; value: number }) {
    return (
        <div className="score-bar-wrap">
            <div className="score-bar-label">
                <span className="text-xs text-muted">{label}</span>
                <span className="text-xs" style={{ color: SCORE_COLOR(value) }}>{value.toFixed(0)}</span>
            </div>
            <div className="score-bar-track">
                <div className="score-bar-fill" style={{ width: `${value}%`, background: SCORE_COLOR(value) }} />
            </div>
        </div>
    )
}

export default function JobDetail() {
    const { id } = useParams<{ id: string }>()
    const qc = useQueryClient()
    const [resumeId, setResumeId] = useState(USER_RESUME_ID)
    const [tone, setTone] = useState('balanced')
    const [outreachTone, setOutreachTone] = useState('warm')
    const [activeTab, setActiveTab] = useState<'jd' | 'score' | 'tailor' | 'contacts' | 'outreach'>('jd')

    const { data: job } = useQuery({ queryKey: ['job', id], queryFn: () => jobsApi.get(id!).then(r => r.data) })
    const { data: scores } = useQuery({ queryKey: ['scores', id], queryFn: () => scoring.getScores(id!).then(r => r.data) })
    const { data: contactList } = useQuery({ queryKey: ['contacts', id], queryFn: () => contacts.list(id!).then(r => r.data) })
    const { data: drafts } = useQuery({ queryKey: ['outreach', id], queryFn: () => outreach.list(id!).then(r => r.data) })
    const { data: diff } = useQuery({ queryKey: ['diff', id], queryFn: () => jobsApi.getDiff(id!).then(r => r.data), enabled: activeTab === 'tailor' })

    const parseJob = useMutation({ mutationFn: () => jobsApi.parse(id!), onSuccess: () => qc.invalidateQueries({ queryKey: ['job', id] }) })
    const scoreJob = useMutation({ mutationFn: () => scoring.score(id!, { resume_id: resumeId }), onSuccess: () => qc.invalidateQueries({ queryKey: ['scores', id] }) })
    const tailorMutation = useMutation({ mutationFn: () => jobsApi.tailorResume(id!, { resume_id: resumeId, tone }), onSuccess: () => qc.invalidateQueries({ queryKey: ['diff', id] }) })
    const discoverContacts = useMutation({ mutationFn: () => contacts.discover(id!, { company: job?.company }), onSuccess: () => qc.invalidateQueries({ queryKey: ['contacts', id] }) })
    const generateOutreach = useMutation({
        mutationFn: () => outreach.generate(id!, { resume_id: resumeId, draft_types: ['linkedin_connection', 'recruiter_followup', 'hiring_manager_intro'], tone: outreachTone }),
        onSuccess: () => qc.invalidateQueries({ queryKey: ['outreach', id] }),
    })
    const approveJob = useMutation({ mutationFn: () => jobsApi.approve(id!), onSuccess: () => qc.invalidateQueries({ queryKey: ['job', id] }) })

    const latestScore = scores?.[scores.length - 1]

    if (!job) return <div className="text-muted">Loading…</div>

    const TABS = [
        { key: 'jd', label: '📋 Job Description' },
        { key: 'score', label: '📊 Score' },
        { key: 'tailor', label: '✍️ Tailor Resume' },
        { key: 'contacts', label: '🤝 Contacts' },
        { key: 'outreach', label: '📩 Outreach Drafts' },
    ] as const

    return (
        <div>
            {/* Header */}
            <div className="card mb-4">
                <div className="flex justify-between items-center">
                    <div>
                        <h1 className="page-title">{job.title}</h1>
                        <div className="flex gap-4 text-sm text-muted mt-1" style={{ flexWrap: 'wrap' }}>
                            <span>🏢 {job.company}</span>
                            {job.location && <span>📍 {job.location}</span>}
                            {job.remote_type && <span>🌐 {job.remote_type}</span>}
                            {job.seniority && <span>🎯 {job.seniority}</span>}
                        </div>
                        {job.visa_sponsorship_note && <div className="text-xs" style={{ color: 'var(--warning)', marginTop: 6 }}>📋 {job.visa_sponsorship_note}</div>}
                    </div>
                    <div className="flex flex-col gap-2 items-center">
                        {latestScore && (
                            <div style={{ textAlign: 'center' }}>
                                <div style={{ fontSize: '1.8rem', fontWeight: 700, color: SCORE_COLOR(latestScore.total_score) }}>
                                    {latestScore.total_score.toFixed(0)}
                                </div>
                                <div className="text-xs text-muted">est. match</div>
                            </div>
                        )}
                        <button className="btn btn-primary btn-sm" onClick={() => approveJob.mutate()}>✅ Approve</button>
                    </div>
                </div>
            </div>

            {/* Tabs */}
            <div className="flex gap-2 mb-6" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 0 }}>
                {TABS.map(t => (
                    <button
                        key={t.key}
                        className="btn btn-ghost btn-sm"
                        style={{ borderRadius: '6px 6px 0 0', borderBottom: activeTab === t.key ? `2px solid var(--accent)` : '2px solid transparent', color: activeTab === t.key ? 'var(--accent)' : undefined }}
                        onClick={() => setActiveTab(t.key as any)}
                    >
                        {t.label}
                    </button>
                ))}
            </div>

            {/* JD tab */}
            {activeTab === 'jd' && (
                <div>
                    <div className="flex gap-2 mb-4">
                        <button className="btn btn-outline btn-sm" onClick={() => parseJob.mutate()} disabled={parseJob.isPending}>
                            {parseJob.isPending ? 'Parsing…' : '🧠 Parse JD'}
                        </button>
                        <a href={job.url} target="_blank" rel="noopener noreferrer" className="btn btn-ghost btn-sm">🔗 Open Posting</a>
                    </div>
                    {job.parsing_result && (
                        <div className="grid-2 gap-4 mb-4">
                            {[
                                ['Required Skills', job.parsing_result.required_skills],
                                ['Tools', job.parsing_result.tools],
                                ['Cloud', job.parsing_result.cloud_platforms],
                                ['Languages', job.parsing_result.programming_languages],
                            ].map(([label, items]: any) => items?.length > 0 && (
                                <div key={label as string} className="card">
                                    <div className="text-xs text-muted mb-4" style={{ marginBottom: 8 }}>{label}</div>
                                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                                        {items.map((s: string) => <span key={s} className="tag">{s}</span>)}
                                    </div>
                                </div>
                            ))}
                        </div>
                    )}
                    <div className="card">
                        <pre style={{ whiteSpace: 'pre-wrap', fontSize: '0.82rem', color: 'var(--text-secondary)', maxHeight: 400, overflow: 'auto' }}>
                            {job.description_parsed || job.description_raw || 'No description available'}
                        </pre>
                    </div>
                </div>
            )}

            {/* Score tab */}
            {activeTab === 'score' && (
                <div>
                    <div className="compliance-banner mb-6">
                        ⚠️ This is an <strong>estimated match score</strong> — not an official ATS result. It reflects keyword and semantic overlap only.
                    </div>
                    <div className="form-group mb-4" style={{ maxWidth: 320 }}>
                        <label className="form-label">Resume ID</label>
                        <input className="form-input" value={resumeId} onChange={e => setResumeId(e.target.value)} placeholder="Paste resume ID from Resume page" />
                    </div>
                    <button className="btn btn-primary mb-6" onClick={() => scoreJob.mutate()} disabled={!resumeId || scoreJob.isPending}>
                        {scoreJob.isPending ? 'Scoring…' : '📊 Compute Score'}
                    </button>
                    {latestScore && (
                        <div className="card">
                            <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 24 }}>
                                <div style={{ fontSize: '3rem', fontWeight: 700, color: SCORE_COLOR(latestScore.total_score) }}>
                                    {latestScore.total_score.toFixed(0)}<span className="text-muted" style={{ fontSize: '1rem' }}>/100</span>
                                </div>
                            </div>
                            <div style={{ display: 'flex', flexDirection: 'column', gap: 10, marginBottom: 24 }}>
                                {Object.entries(latestScore.component_scores).map(([k, v]: any) => (
                                    <ScoreBar key={k} label={k} value={v} />
                                ))}
                            </div>
                            {latestScore.missing_required?.length > 0 && (
                                <div>
                                    <div className="text-xs text-muted mb-4" style={{ marginBottom: 8 }}>MISSING REQUIRED</div>
                                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                                        {latestScore.missing_required.map((s: string) => <span key={s} className="badge badge-red">{s}</span>)}
                                    </div>
                                </div>
                            )}
                            {latestScore.suggestions?.length > 0 && (
                                <div style={{ marginTop: 16 }}>
                                    <div className="text-xs text-muted" style={{ marginBottom: 8 }}>SUGGESTIONS</div>
                                    {latestScore.suggestions.map((s: string, i: number) => (
                                        <div key={i} className="text-sm" style={{ marginBottom: 4, color: 'var(--text-secondary)' }}>• {s}</div>
                                    ))}
                                </div>
                            )}
                        </div>
                    )}
                </div>
            )}

            {/* Tailor tab */}
            {activeTab === 'tailor' && (
                <div>
                    <div className="flex gap-4 mb-6 items-end">
                        <div className="form-group" style={{ flex: 1, maxWidth: 320 }}>
                            <label className="form-label">Resume ID</label>
                            <input className="form-input" value={resumeId} onChange={e => setResumeId(e.target.value)} />
                        </div>
                        <div className="form-group">
                            <label className="form-label">Tone</label>
                            <select className="form-input form-select" value={tone} onChange={e => setTone(e.target.value)} style={{ width: 160 }}>
                                <option value="conservative">Conservative</option>
                                <option value="balanced">Balanced</option>
                                <option value="aggressive">Aggressive (truthful)</option>
                            </select>
                        </div>
                        <button className="btn btn-primary" onClick={() => tailorMutation.mutate()} disabled={!resumeId || tailorMutation.isPending}>
                            {tailorMutation.isPending ? 'Tailoring…' : '✍️ Generate Tailored Resume'}
                        </button>
                    </div>

                    {diff && (
                        <div className="grid-2 gap-4">
                            <div className="card">
                                <div className="card-title mb-4">Summary Changes</div>
                                {diff.diff.summary?.map((line: string, i: number) => (
                                    <div key={i} className={`diff-line ${line.startsWith('+') ? 'added' : line.startsWith('-') ? 'removed' : 'unchanged'}`}>{line || ' '}</div>
                                ))}
                            </div>
                            <div className="card">
                                <div className="card-title mb-4">Changelog</div>
                                {diff.changelog?.map((entry: any, i: number) => (
                                    <div key={i} style={{ marginBottom: 12, paddingBottom: 12, borderBottom: '1px solid var(--border)' }}>
                                        <div className="text-xs text-muted">{entry.field}</div>
                                        <div className="text-sm">{entry.reason}</div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            )}

            {/* Contacts tab */}
            {activeTab === 'contacts' && (
                <div>
                    <div className="compliance-banner mb-6">
                        ⚠️ Only public pages are searched. Emails marked "not publicly found" means no public source was found.
                    </div>
                    <button className="btn btn-outline mb-6" onClick={() => discoverContacts.mutate()} disabled={discoverContacts.isPending}>
                        {discoverContacts.isPending ? 'Searching…' : '🔎 Discover Public Contacts'}
                    </button>
                    {contactList?.length === 0 && <div className="text-muted text-sm">No contacts discovered yet.</div>}
                    {contactList?.map((c: any) => (
                        <div key={c.id} className="card mb-4">
                            <div className="flex justify-between items-start">
                                <div>
                                    <div className="card-title">{c.name || 'Unknown Name'}</div>
                                    <div className="card-subtitle">{c.role} @ {c.company}</div>
                                    {c.linkedin_url && <a href={c.linkedin_url} target="_blank" rel="noopener noreferrer" className="text-sm text-accent" style={{ marginTop: 6, display: 'block' }}>🔗 LinkedIn</a>}
                                    <div className="text-xs text-muted" style={{ marginTop: 6 }}>Email: {c.email}</div>
                                </div>
                                <span className={`badge ${c.confidence === 'high' ? 'badge-green' : c.confidence === 'medium' ? 'badge-yellow' : 'badge-gray'}`}>{c.confidence} confidence</span>
                            </div>
                            {c.data_quality_notes && <div className="text-xs text-muted" style={{ marginTop: 8 }}>📌 {c.data_quality_notes}</div>}
                        </div>
                    ))}
                </div>
            )}

            {/* Outreach tab */}
            {activeTab === 'outreach' && (
                <div>
                    <div className="compliance-banner mb-6">
                        ⚠️ All drafts must be reviewed and sent <strong>manually</strong>. JobPilot never auto-sends.
                    </div>
                    <div className="flex gap-4 mb-6 items-end">
                        <div className="form-group">
                            <label className="form-label">Tone</label>
                            <select className="form-input form-select" value={outreachTone} onChange={e => setOutreachTone(e.target.value)} style={{ width: 160 }}>
                                <option value="concise">Concise</option>
                                <option value="warm">Warm</option>
                                <option value="technical">Technical</option>
                                <option value="professional">Professional</option>
                            </select>
                        </div>
                        <button className="btn btn-primary" onClick={() => generateOutreach.mutate()} disabled={!resumeId || generateOutreach.isPending}>
                            {generateOutreach.isPending ? 'Generating…' : '📩 Generate Drafts'}
                        </button>
                    </div>
                    {drafts?.map((d: any) => (
                        <div key={d.id} className="card mb-4">
                            <div className="flex justify-between items-center mb-4">
                                <div>
                                    <span className="badge badge-blue">{d.draft_type}</span>
                                    <span className="badge badge-gray" style={{ marginLeft: 6 }}>{d.tone}</span>
                                </div>
                                <span className={`badge ${d.status === 'approved' ? 'badge-green' : 'badge-yellow'}`}>{d.status}</span>
                            </div>
                            {d.subject && <div className="text-sm text-muted mb-4" style={{ marginBottom: 8 }}>Subject: {d.subject}</div>}
                            <pre style={{ whiteSpace: 'pre-wrap', fontSize: '0.82rem', color: 'var(--text-secondary)', background: 'var(--bg-surface)', padding: '12px', borderRadius: 'var(--radius-sm)' }}>
                                {d.content}
                            </pre>
                            {d.placeholders?.length > 0 && (
                                <div className="text-xs" style={{ color: 'var(--warning)', marginTop: 8 }}>
                                    ✏️ Fill in: {d.placeholders.join(', ')}
                                </div>
                            )}
                        </div>
                    ))}
                </div>
            )}
        </div>
    )
}

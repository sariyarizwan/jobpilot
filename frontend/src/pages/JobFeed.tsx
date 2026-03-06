import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { jobs as jobsApi } from '../api/client'

const STATE_COLORS: Record<string, string> = {
    discovered: 'badge-blue',
    shortlisted: 'badge-yellow',
    tailored: 'badge-green',
    reviewed: 'badge-green',
    approved: 'badge-green',
    exported: 'badge-green',
    outreach_drafted: 'badge-blue',
    archived: 'badge-gray',
}

const AGO = (dateStr: string) => {
    const diff = Date.now() - new Date(dateStr).getTime()
    const days = Math.floor(diff / 86400000)
    if (days === 0) return 'Today'
    if (days === 1) return 'Yesterday'
    return `${days}d ago`
}

export default function JobFeed() {
    const nav = useNavigate()
    const [filter, setFilter] = useState('')
    const [stateFilter, setStateFilter] = useState('')

    const { data: jobList, isLoading, refetch } = useQuery({
        queryKey: ['jobs', stateFilter],
        queryFn: () => jobsApi.list(stateFilter ? { workflow_state: stateFilter, limit: 100 } : { limit: 100 }).then(r => r.data),
    })

    const filtered = jobList?.filter((j: any) =>
        !filter || j.title.toLowerCase().includes(filter.toLowerCase()) || j.company.toLowerCase().includes(filter.toLowerCase())
    )

    return (
        <div>
            <div className="flex justify-between items-center mb-4">
                <div>
                    <h1 className="page-title">Job Feed</h1>
                    <p className="page-subtitle">Discovered jobs from your configured sources</p>
                </div>
                <button className="btn btn-outline" onClick={() => refetch()}>↻ Refresh</button>
            </div>

            {/* Filters */}
            <div className="flex gap-4 mb-6">
                <input
                    className="form-input"
                    style={{ flex: 1 }}
                    placeholder="Filter by title or company…"
                    value={filter}
                    onChange={e => setFilter(e.target.value)}
                />
                <select
                    className="form-input form-select"
                    style={{ width: 180 }}
                    value={stateFilter}
                    onChange={e => setStateFilter(e.target.value)}
                >
                    <option value="">All states</option>
                    <option value="discovered">Discovered</option>
                    <option value="shortlisted">Shortlisted</option>
                    <option value="tailored">Tailored</option>
                    <option value="approved">Approved</option>
                    <option value="exported">Exported</option>
                    <option value="archived">Archived</option>
                </select>
            </div>

            {isLoading && <div className="text-muted text-sm">Loading jobs…</div>}

            {!isLoading && filtered?.length === 0 && (
                <div className="empty-state">
                    <div className="icon">🔍</div>
                    <div>No jobs found. Go to <a href="/sources">Sources</a> to trigger discovery.</div>
                </div>
            )}

            <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                {filtered?.map((job: any) => (
                    <div key={job.id} className="job-card" onClick={() => nav(`/jobs/${job.id}`)}>
                        <div className="job-card-body">
                            <div className="job-card-title">{job.title}</div>
                            <div className="job-card-meta">
                                <span>🏢 {job.company}</span>
                                {job.location && <span>📍 {job.location}</span>}
                                {job.remote_type && <span>🌐 {job.remote_type}</span>}
                                {job.seniority && <span>🎯 {job.seniority}</span>}
                                <span>🕐 {AGO(job.fetched_at)}</span>
                            </div>
                            {job.visa_sponsorship_note && (
                                <div className="text-xs" style={{ color: 'var(--warning)' }}>
                                    📋 {job.visa_sponsorship_note.slice(0, 100)}
                                </div>
                            )}
                        </div>
                        <div className="job-card-actions">
                            <span className={`badge ${STATE_COLORS[job.workflow_state] || 'badge-gray'}`}>
                                {job.workflow_state}
                            </span>
                            <button className="btn btn-ghost btn-sm">View →</button>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    )
}

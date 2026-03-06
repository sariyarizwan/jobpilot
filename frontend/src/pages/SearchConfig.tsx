import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { sources, jobs as jobsApi } from '../api/client'

const DEFAULT_KEYWORDS = [
    'data engineer', 'business intelligence engineer', 'analytics engineer',
    'machine learning engineer', 'AI engineer', 'data scientist',
]

export default function SearchConfig() {
    const qc = useQueryClient()
    const [name, setName] = useState('')
    const [url, setUrl] = useState('')
    const [type, setType] = useState('rss')
    const [fetching, setFetching] = useState(false)
    const [fetchStatus, setFetchStatus] = useState('')

    const { data: sourceList, isLoading } = useQuery({
        queryKey: ['sources'],
        queryFn: () => sources.list().then(r => r.data),
    })

    const addSource = useMutation({
        mutationFn: () => sources.create({ name, url, source_type: type, enabled: true }),
        onSuccess: () => { qc.invalidateQueries({ queryKey: ['sources'] }); setName(''); setUrl('') },
    })

    const triggerFetch = async () => {
        setFetching(true)
        setFetchStatus('')
        try {
            const res = await jobsApi.fetch({})
            setFetchStatus(`✅ Discovered ${res.data.new_jobs_discovered} new jobs`)
        } catch { setFetchStatus('❌ Fetch failed — check that the backend is running') }
        setFetching(false)
    }

    return (
        <div>
            <h1 className="page-title">Search Configuration</h1>
            <p className="page-subtitle">Configure job sources and trigger discovery. Only public RSS feeds and allowed pages are supported.</p>

            {/* Default keywords */}
            <div className="card mb-6">
                <div className="card-title mb-4">Active Keywords</div>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                    {DEFAULT_KEYWORDS.map(kw => <span key={kw} className="tag">{kw}</span>)}
                </div>
                <div className="text-xs text-muted" style={{ marginTop: 10 }}>
                    Edit DEFAULT_KEYWORDS in your .env file to customize.
                </div>
            </div>

            {/* Trigger fetch */}
            <div className="card mb-6">
                <div className="flex justify-between items-center">
                    <div>
                        <div className="card-title">Fetch Jobs Now</div>
                        <div className="card-subtitle">Manually trigger job discovery from all enabled sources</div>
                    </div>
                    <button className="btn btn-primary" onClick={triggerFetch} disabled={fetching}>
                        {fetching ? <><span className="spinner" style={{ width: 14, height: 14 }} /> Fetching…</> : '🔄 Fetch Now'}
                    </button>
                </div>
                {fetchStatus && <div className="text-sm" style={{ marginTop: 12, color: fetchStatus.startsWith('✅') ? 'var(--success)' : 'var(--danger)' }}>{fetchStatus}</div>}
            </div>

            {/* Add source */}
            <div className="card mb-6">
                <div className="card-title mb-4">Add Job Source</div>
                <div className="grid-2 gap-4 mb-4">
                    <div className="form-group">
                        <label className="form-label">Name</label>
                        <input className="form-input" placeholder="RemoteOK Data" value={name} onChange={e => setName(e.target.value)} />
                    </div>
                    <div className="form-group">
                        <label className="form-label">Type</label>
                        <select className="form-input form-select" value={type} onChange={e => setType(e.target.value)}>
                            <option value="rss">RSS Feed</option>
                            <option value="html">HTML Page</option>
                        </select>
                    </div>
                </div>
                <div className="form-group mb-4">
                    <label className="form-label">URL</label>
                    <input className="form-input" placeholder="https://remoteok.com/remote-data-jobs.rss" value={url} onChange={e => setUrl(e.target.value)} />
                </div>
                <button className="btn btn-primary" onClick={() => addSource.mutate()} disabled={!name || !url}>
                    ➕ Add Source
                </button>
            </div>

            {/* Source list */}
            <div className="card">
                <div className="card-title mb-4">Configured Sources ({isLoading ? '…' : sourceList?.length ?? 0})</div>
                {isLoading && <div className="text-muted text-sm">Loading…</div>}
                {sourceList?.length === 0 && <div className="text-muted text-sm">No sources yet. Add one above or use the defaults (RSS feeds in discovery.py).</div>}
                {sourceList?.map((s: any) => (
                    <div key={s.id} className="flex justify-between items-center" style={{ padding: '10px 0', borderBottom: '1px solid var(--border)' }}>
                        <div>
                            <div className="text-sm" style={{ fontWeight: 500 }}>{s.name}</div>
                            <div className="text-xs text-muted">{s.url}</div>
                        </div>
                        <div className="flex gap-2 items-center">
                            <span className="badge badge-blue">{s.source_type}</span>
                            <span className={`badge ${s.enabled ? 'badge-green' : 'badge-gray'}`}>{s.enabled ? 'enabled' : 'disabled'}</span>
                        </div>
                    </div>
                ))}
            </div>
        </div>
    )
}

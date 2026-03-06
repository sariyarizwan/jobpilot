import { useState, useRef } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { resume as resumeApi } from '../api/client'

const USER_ID = 'local-user-1'

export default function ResumeImport() {
    const qc = useQueryClient()
    const fileRef = useRef<HTMLInputElement>(null)
    const [status, setStatus] = useState('')
    const [error, setError] = useState('')

    const { data: resumes, isLoading } = useQuery({
        queryKey: ['resumes', USER_ID],
        queryFn: () => resumeApi.list(USER_ID).then(r => r.data),
    })

    const upload = useMutation({
        mutationFn: (file: File) => {
            const fd = new FormData()
            fd.append('file', file)
            fd.append('user_id', USER_ID)
            return resumeApi.upload(fd)
        },
        onSuccess: () => {
            setStatus('✅ Resume uploaded and parsed successfully!')
            setError('')
            qc.invalidateQueries({ queryKey: ['resumes'] })
        },
        onError: (e: any) => {
            setError(e.response?.data?.detail || 'Upload failed')
            setStatus('')
        },
    })

    const handleDrop = (e: React.DragEvent) => {
        e.preventDefault()
        const file = e.dataTransfer.files[0]
        if (file) upload.mutate(file)
    }

    return (
        <div>
            <h1 className="page-title">Master Resume</h1>
            <p className="page-subtitle">Upload your base resume. All tailoring uses only your provided content — nothing is invented.</p>

            {/* Upload zone */}
            <div
                className="card mb-6"
                onDrop={handleDrop}
                onDragOver={e => e.preventDefault()}
                style={{ textAlign: 'center', cursor: 'pointer', borderStyle: 'dashed' }}
                onClick={() => fileRef.current?.click()}
            >
                <div style={{ fontSize: '2.5rem', marginBottom: 12 }}>📄</div>
                <div className="card-title mb-4">Drop your resume here or click to browse</div>
                <div className="text-sm text-muted">Supports DOCX and PDF</div>
                {upload.isPending && <div className="spinner" style={{ margin: '16px auto 0' }} />}
                {status && <div style={{ color: 'var(--success)', marginTop: 12 }}>{status}</div>}
                {error && <div style={{ color: 'var(--danger)', marginTop: 12 }}>{error}</div>}
                <input ref={fileRef} type="file" accept=".docx,.pdf" style={{ display: 'none' }}
                    onChange={e => { if (e.target.files?.[0]) upload.mutate(e.target.files[0]) }} />
            </div>

            {/* Existing resumes */}
            {isLoading && <div className="text-muted text-sm">Loading resumes…</div>}
            {resumes?.map((r: any) => (
                <div key={r.id} className="card mb-4">
                    <div className="flex justify-between items-center mb-4">
                        <div>
                            <div className="card-title">{r.file_path.split('/').pop()}</div>
                            <div className="card-subtitle">Uploaded {new Date(r.created_at).toLocaleDateString()}</div>
                        </div>
                        <span className="badge badge-green">Active</span>
                    </div>
                    <div className="grid-2 gap-4">
                        <div>
                            <div className="text-xs text-muted mb-4" style={{ marginBottom: 6 }}>SKILLS</div>
                            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 6 }}>
                                {r.parsed_json?.skills?.slice(0, 12).map((s: string) => (
                                    <span key={s} className="tag">{s}</span>
                                ))}
                            </div>
                        </div>
                        <div>
                            <div className="text-xs text-muted mb-4" style={{ marginBottom: 6 }}>EXPERIENCE</div>
                            {r.parsed_json?.experience?.slice(0, 3).map((e: any, i: number) => (
                                <div key={i} className="text-sm text-muted" style={{ marginBottom: 4 }}>
                                    {e.title} @ {e.company}
                                </div>
                            ))}
                        </div>
                    </div>
                    {r.parsed_json?.summary && (
                        <div style={{ marginTop: 16, padding: '12px 14px', background: 'var(--bg-surface)', borderRadius: 'var(--radius-sm)' }}>
                            <div className="text-xs text-muted" style={{ marginBottom: 6 }}>SUMMARY</div>
                            <div className="text-sm">{r.parsed_json.summary}</div>
                        </div>
                    )}
                </div>
            ))}
        </div>
    )
}

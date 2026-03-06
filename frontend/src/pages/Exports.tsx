export default function Exports() {
    return (
        <div>
            <h1 className="page-title">Exports & History</h1>
            <p className="page-subtitle">Export packets are saved to your local <code style={{ color: 'var(--accent)', fontFamily: 'var(--font-mono)', fontSize: '0.85em' }}>./exports/</code> directory.</p>

            <div className="compliance-banner mb-6">
                ⚠️ Exports are for personal review only. All outreach must be sent manually. JobPilot does not auto-submit applications or messages.
            </div>

            <div className="card">
                <div className="card-title mb-4">How to Export a Job Packet</div>
                <ol style={{ paddingLeft: 20, lineHeight: 2, color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                    <li>Go to <a href="/jobs">Job Feed</a> and open a job</li>
                    <li>Run <strong>Parse JD</strong> to extract skills and keywords</li>
                    <li>Run <strong>Compute Score</strong> to see your estimated match</li>
                    <li>Run <strong>Generate Tailored Resume</strong> to produce a tailored DOCX</li>
                    <li>Click <strong>Approve</strong> to mark the job ready for export</li>
                    <li>Use the API endpoint <code className="font-mono" style={{ color: 'var(--accent)' }}>POST /jobs/&#123;id&#125;/export</code> or the CLI script:</li>
                </ol>
                <pre style={{ background: 'var(--bg-surface)', padding: '12px 16px', borderRadius: 'var(--radius-sm)', marginTop: 12, fontSize: '0.82rem', color: 'var(--accent)' }}>
                    python scripts/export_job_packet.py --job-id JOB_ID --resume-id RESUME_ID
                </pre>
            </div>

            <div className="card" style={{ marginTop: 20 }}>
                <div className="card-title mb-4">Export Packet Contents</div>
                <div className="table-wrap">
                    <table>
                        <thead><tr><th>File</th><th>Description</th></tr></thead>
                        <tbody>
                            {[
                                ['tailored_resume.docx', 'ATS-safe single-column tailored resume'],
                                ['tailored_resume.txt', 'Plain-text ATS version'],
                                ['job_summary.md', 'Job overview with match score summary'],
                                ['scoring_report.json', 'Full scoring breakdown with weights'],
                                ['outreach_drafts.md', 'All draft outreach messages (review before use)'],
                                ['source_links.json', 'Job URL and source attribution'],
                            ].map(([f, d]) => (
                                <tr key={f as string}>
                                    <td><code className="font-mono" style={{ fontSize: '0.82rem', color: 'var(--accent)' }}>{f}</code></td>
                                    <td className="text-sm text-muted">{d}</td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    )
}

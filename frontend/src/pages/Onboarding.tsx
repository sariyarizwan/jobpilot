export default function Onboarding() {
    return (
        <div>
            <h1 className="page-title">Welcome to JobPilot ✈️</h1>
            <p className="page-subtitle">Your local, private job search assistant. All data stays on your machine.</p>

            <div className="compliance-banner mb-6">
                ⚠️ JobPilot prepares materials for <strong>your review</strong>. It never auto-applies, never auto-sends outreach, and never bypasses platform restrictions.
            </div>

            <div className="grid-3 mb-6">
                {[
                    { icon: '📄', title: 'Import Resume', desc: 'Upload your master DOCX or PDF resume. We parse it into a structured profile you control.', link: '/resume' },
                    { icon: '⚙️', title: 'Configure Sources', desc: 'Add RSS feeds and public career pages you want to monitor for new job postings.', link: '/sources' },
                    { icon: '🔍', title: 'Discover Jobs', desc: 'Fetch new postings, parse JDs, score matches, and tailor applications — all locally.', link: '/jobs' },
                ].map(step => (
                    <a key={step.title} href={step.link} className="card" style={{ textDecoration: 'none', display: 'block' }}>
                        <div style={{ fontSize: '2rem', marginBottom: 12 }}>{step.icon}</div>
                        <div className="card-title">{step.title}</div>
                        <p className="text-sm text-muted" style={{ marginTop: 6 }}>{step.desc}</p>
                    </a>
                ))}
            </div>

            <div className="card">
                <div className="card-title mb-4">What JobPilot Does</div>
                <div className="grid-2 gap-4">
                    {[
                        ['🔍 Job Discovery', 'Fetches new postings from RSS feeds and public career pages. Deduplicates by URL hash.'],
                        ['🧠 JD Parsing', 'Extracts required skills, tools, cloud platforms, seniority, and role family using NLP.'],
                        ['📊 Match Scoring', 'Generates a transparent estimated match score (0–100) with a per-component breakdown. Not an ATS guarantee.'],
                        ['✍️ Resume Tailoring', 'Re-ranks your skills and suggests bullet emphasis based on the job. Never fabricates experience.'],
                        ['🤝 Contact Discovery', 'Searches public pages only for recruiter / team lead contacts. Labels confidence levels.'],
                        ['📩 Outreach Drafts', 'Creates draft messages for your review. You decide if and how to send them manually.'],
                    ].map(([title, desc]) => (
                        <div key={title as string} style={{ padding: '12px 0', borderBottom: '1px solid var(--border)' }}>
                            <div className="text-sm" style={{ fontWeight: 600, marginBottom: 4 }}>{title}</div>
                            <div className="text-xs text-muted">{desc}</div>
                        </div>
                    ))}
                </div>
            </div>
        </div>
    )
}

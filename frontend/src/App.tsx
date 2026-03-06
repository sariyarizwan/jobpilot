import { BrowserRouter, Routes, Route, NavLink } from 'react-router-dom'
import JobFeed from './pages/JobFeed'
import JobDetail from './pages/JobDetail'
import ResumeImport from './pages/ResumeImport'
import SearchConfig from './pages/SearchConfig'
import Exports from './pages/Exports'
import Onboarding from './pages/Onboarding'

const COMPLIANCE = "This tool prepares job materials and contact drafts for review. It does not guarantee ATS outcomes, auto-send outreach, or bypass platform restrictions."

const NAV = [
    { to: '/', icon: '🏠', label: 'Home' },
    { to: '/resume', icon: '📄', label: 'My Resume' },
    { to: '/sources', icon: '⚙️', label: 'Sources' },
    { to: '/jobs', icon: '🔍', label: 'Job Feed' },
    { to: '/exports', icon: '📦', label: 'Exports' },
]

export default function App() {
    return (
        <BrowserRouter>
            <div className="app-shell">
                {/* Sidebar */}
                <nav className="sidebar">
                    <div className="sidebar-logo">
                        <h1>✈️ JobPilot</h1>
                        <span>Local · Private · Ethical</span>
                    </div>
                    {NAV.map(n => (
                        <NavLink
                            key={n.to}
                            to={n.to}
                            end={n.to === '/'}
                            className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
                        >
                            <span>{n.icon}</span>
                            <span>{n.label}</span>
                        </NavLink>
                    ))}
                </nav>

                {/* Main content */}
                <main className="main-content" style={{ paddingBottom: 56 }}>
                    <Routes>
                        <Route path="/" element={<Onboarding />} />
                        <Route path="/resume" element={<ResumeImport />} />
                        <Route path="/sources" element={<SearchConfig />} />
                        <Route path="/jobs" element={<JobFeed />} />
                        <Route path="/jobs/:id" element={<JobDetail />} />
                        <Route path="/exports" element={<Exports />} />
                    </Routes>
                </main>
            </div>

            {/* Sticky compliance footer */}
            <div className="compliance-footer">
                ⚠️ {COMPLIANCE}
            </div>
        </BrowserRouter>
    )
}

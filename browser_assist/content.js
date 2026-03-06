/**
 * JobPilot Browser Assist — Content Script
 * Reads the current public job page text and sends to local backend.
 * No login bypass, no private data access.
 */

; (function () {
    // Only inject our button on pages that look like job postings
    const isJobPage = () => {
        const text = document.body.innerText.toLowerCase()
        const keywords = ['apply', 'job description', 'requirements', 'qualifications', 'responsibilities']
        return keywords.filter(k => text.includes(k)).length >= 2
    }

    if (!isJobPage()) return

    // Create floating button
    const btn = document.createElement('button')
    btn.id = 'jobpilot-assist-btn'
    btn.textContent = '✈️ Analyze with JobPilot'
    btn.style.cssText = `
    position: fixed; bottom: 24px; right: 24px; z-index: 999999;
    background: #4f9cf9; color: white; border: none; border-radius: 8px;
    padding: 10px 18px; font-size: 14px; font-weight: 600;
    cursor: pointer; box-shadow: 0 4px 16px rgba(0,0,0,0.3);
    font-family: -apple-system, sans-serif;
  `

    let panel = null

    btn.addEventListener('click', async () => {
        btn.textContent = '⏳ Analyzing…'
        btn.disabled = true

        const resumeId = localStorage.getItem('jobpilot_resume_id') || ''
        const pageText = document.body.innerText.slice(0, 8000) // cap at 8k chars
        const pageUrl = window.location.href

        try {
            const res = await fetch('http://localhost:8000/browser-assist/analyze', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ page_text: pageText, page_url: pageUrl, resume_id: resumeId || null }),
            })

            if (!res.ok) throw new Error(`Backend error: ${res.status}`)
            const data = await res.json()
            showPanel(data)
        } catch (e) {
            showError(e)
        }

        btn.textContent = '✈️ JobPilot'
        btn.disabled = false
    })

    function showPanel(data) {
        if (panel) panel.remove()

        panel = document.createElement('div')
        panel.style.cssText = `
      position: fixed; bottom: 80px; right: 24px; z-index: 999998;
      background: #13161e; color: #f0f4ff; border: 1px solid rgba(255,255,255,0.1);
      border-radius: 12px; padding: 20px; width: 340px; max-height: 500px;
      overflow-y: auto; font-family: -apple-system, sans-serif; font-size: 13px;
      box-shadow: 0 8px 32px rgba(0,0,0,0.6);
    `

        const score = data.estimated_match_score
        const keywords = data.parsed_keywords

        panel.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;">
        <strong style="font-size:15px;">✈️ JobPilot Analysis</strong>
        <button onclick="this.parentElement.parentElement.remove()" style="background:none;border:none;color:#8a94b2;font-size:18px;cursor:pointer;">×</button>
      </div>
      ${score ? `
        <div style="background:#1a1e28;border-radius:8px;padding:12px;margin-bottom:12px;text-align:center;">
          <div style="font-size:2rem;font-weight:700;color:${score.total > 70 ? '#34d399' : score.total > 45 ? '#fbbf24' : '#f87171'}">${score.total.toFixed(0)}</div>
          <div style="color:#8a94b2;font-size:11px;margin-top:4px;">Estimated Match Score (not official ATS)</div>
        </div>
      ` : '<div style="color:#8a94b2;font-size:12px;margin-bottom:12px;">Add a resume_id in localStorage to see your match score</div>'}

      <div style="margin-bottom:12px;">
        <div style="color:#4f9cf9;font-size:11px;margin-bottom:6px;text-transform:uppercase;letter-spacing:0.08em;">Required Skills Detected</div>
        <div style="display:flex;flex-wrap:wrap;gap:4px;">
          ${(keywords?.required_skills || []).slice(0, 12).map(s =>
            `<span style="background:rgba(79,156,249,0.15);color:#4f9cf9;padding:2px 6px;border-radius:4px;font-size:11px;font-family:monospace">${s}</span>`
        ).join('')}
        </div>
      </div>

      ${score?.missing_required?.length ? `
        <div style="margin-bottom:12px;">
          <div style="color:#f87171;font-size:11px;margin-bottom:6px;text-transform:uppercase;letter-spacing:0.08em;">Missing Required</div>
          <div style="display:flex;flex-wrap:wrap;gap:4px;">
            ${score.missing_required.map(s =>
            `<span style="background:rgba(248,113,113,0.15);color:#f87171;padding:2px 6px;border-radius:4px;font-size:11px">${s}</span>`
        ).join('')}
          </div>
        </div>
      ` : ''}

      <div style="margin-top:14px;padding:10px;background:#1a1e28;border-radius:6px;font-size:11px;color:#8a94b2;border-top:1px solid rgba(255,255,255,0.07);">
        ⚠️ ${data.compliance_notice}
      </div>
    `

        document.body.appendChild(panel)
    }

    function showError(e) {
        alert(`JobPilot: Could not connect to local backend.\n\nMake sure uvicorn is running at http://localhost:8000\n\n${e.message}`)
    }

    document.body.appendChild(btn)
})()

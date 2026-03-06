# ✈️ JobPilot

> **Local-first job hunting assistant for data engineers, BI engineers, and AI/ML professionals.**

JobPilot helps you discover new jobs, analyze JDs against your resume, generate tailored resume drafts, produce transparent match scores, find public contacts, and draft outreach messages — all running locally on your machine.

**Compliance-first:** No auto-applying. No auto-sending. No private data harvesting. No CAPTCHA bypass. No fabricated experience. Full audit trail.

---

## Features

| Feature | Description |
|---------|-------------|
| 🔍 **Job Discovery** | RSS feeds + public HTML pages with robots.txt compliance and rate limiting |
| 🧠 **JD Parsing** | spaCy/regex skill extraction, seniority inference, visa note detection |
| 📊 **Match Scoring** | Transparent 7-component estimated score (NOT an ATS guarantee) |
| ✍️ **Resume Tailoring** | Reorder skills, rewrite summary, emphasize relevant bullets — no fabrication |
| 🤝 **Contact Discovery** | Public pages only, confidence-labeled, email = "not publicly found" by default |
| 📩 **Outreach Drafts** | Jinja2 templates, draft-only, manual review required before any sending |
| 📦 **Export Packets** | DOCX + TXT resume, scoring JSON, job summary MD, outreach drafts |
| ⏰ **Scheduler** | APScheduler with rate limiting, backoff, weekday-only mode |
| 🔌 **Browser Assist** | Chrome extension reads public job pages → sends to local backend |

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+ (for frontend)
- Git

### 1. Clone & Setup

```bash
git clone <your-repo>
cd jobpilot

# Create virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env as needed — defaults work fine for local development
```

### 3. Initialize Database

```bash
# Auto-create tables (no migrations needed for first run)
python -c "import asyncio; from app.db.base import create_all_tables; asyncio.run(create_all_tables())"

# Or use Alembic for proper migrations:
alembic upgrade head
```

### 4. Bootstrap Sample Data

```bash
python scripts/bootstrap_sample_data.py
```

This creates a demo user, a sample job source, and 5 realistic job postings.

### 5. Run the Backend

```bash
uvicorn app.main:app --reload --port 8000
```

- API docs: **http://localhost:8000/docs**
- Health check: **http://localhost:8000/health**

### 6. Run the Frontend

```bash
cd frontend
npm install
npm run dev
```

- Dashboard: **http://localhost:5173**

---

## Using JobPilot

### Workflow

```
Upload Resume → Configure Sources → Discover Jobs → Parse JD → Score Match → Tailor Resume → Export Packet
```

### Step-by-step

1. **Import Resume** — Drag-and-drop your DOCX or PDF at `/resume`
2. **Configure Sources** — Add RSS feeds at `/sources`, then click "Fetch Now"
3. **Job Feed** — Browse discovered jobs at `/jobs`
4. **Job Detail** — Click any job to:
   - Parse the JD (extract keywords and skills)
   - Compute your estimated match score
   - Generate a tailored resume with diff
   - Discover public contacts
   - Generate outreach message drafts
5. **Export** — Once approved, export the full packet

### API Reference

Full interactive docs at `http://localhost:8000/docs`. Key endpoints:

```
POST  /resume/upload              Upload master resume
GET   /resume                     List resumes
POST  /jobs/fetch                 Trigger job discovery
GET   /jobs                       List jobs (filterable)
GET   /jobs/{id}                  Job detail + parsed JD
POST  /jobs/{id}/parse            Run NLP parsing
POST  /jobs/{id}/score            Compute match score
POST  /jobs/{id}/tailor-resume    Generate tailored resume
GET   /jobs/{id}/resume/diff      View resume diff
POST  /jobs/{id}/contacts/discover Search public contacts
POST  /jobs/{id}/outreach/generate Generate outreach drafts
POST  /jobs/{id}/approve          Approve for export
POST  /jobs/{id}/export           Build export packet
POST  /browser-assist/analyze     Browser extension endpoint
```

---

## Scoring System

| Component | Default Weight | What it measures |
|-----------|---------------|-----------------|
| Keyword match | 30% | Exact required skills found in resume text |
| Semantic similarity | 20% | TF-IDF cosine (or sentence-transformers if enabled) |
| Skills alignment | 15% | Skills section overlap with JD requirements |
| Bullet alignment | 15% | Experience bullets containing JD keywords |
| Title/seniority | 10% | Your experience titles vs job title |
| Education/certs | 5% | Degree and cert matches |
| Preferred quals | 5% | Preferred/nice-to-have coverage |

> ⚠️ **Important**: The score is labeled "Estimated Match Score" — it is **not** an official ATS result, not a guarantee of any interview or selection outcome, and should be used purely as a relative comparison tool.

Adjust weights in `.env`:
```env
WEIGHT_KEYWORD=0.30
WEIGHT_SEMANTIC=0.20
...
```

---

## Optional: Semantic Similarity

For richer scoring using sentence embeddings:

```bash
pip install sentence-transformers
```

Then in `.env`:
```env
ENABLE_SEMANTIC_SIMILARITY=true
SENTENCE_TRANSFORMERS_MODEL=all-MiniLM-L6-v2
```

The app falls back to TF-IDF if not installed.

---

## Browser Assist Extension

Load the unpacked extension in Chrome:

1. Go to `chrome://extensions/`
2. Enable **Developer Mode**
3. Click **Load unpacked** → select `browser_assist/` folder
4. Navigate to any public job posting
5. Click **✈️ Analyze with JobPilot**

The extension reads the page text and sends it to `http://localhost:8000/browser-assist/analyze`. Backend must be running.

To enable match scoring in the extension, set your resume ID in the browser console:
```js
localStorage.setItem('jobpilot_resume_id', 'your-resume-id-here')
```

---

## Docker

```bash
cp .env.example .env
docker-compose up --build
```

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`

---

## Testing

```bash
pip install -r requirements-dev.txt
pytest tests/ -v --tb=short
```

Test coverage:
- `tests/unit/test_parser.py` — JD parsing with 5+ fixture JDs
- `tests/unit/test_scoring.py` — Score formula, weights, gaps
- `tests/unit/test_dedup.py` — Hash deduplication
- `tests/unit/test_compliance.py` — Blocklist and auto-send guard

---

## Scripts

```bash
# Bootstrap sample data
python scripts/bootstrap_sample_data.py

# Export a job packet
python scripts/export_job_packet.py --job-id JOB_ID --resume-id RESUME_ID
```

---

## Compliance & Safety

JobPilot is built compliance-first:

- ✅ Respects `robots.txt` before any scrape
- ✅ Per-domain rate limiting (configurable)
- ✅ Source blocklist for known gated/protected sites
- ✅ Email = "not publicly found" unless on a public official page
- ✅ All contact leads have confidence labels (high/medium/low)
- ✅ All outreach is draft-only by default (`status=draft`)
- ✅ `AUTO_SEND_OUTREACH=false` is a hard default — changing it raises an error
- ✅ Full compliance event log in the database
- ✅ All inferred data is labeled as inferred

> **This tool does not guarantee selection, interview invites, or ATS compliance.**
> It is a preparation and organization tool for the job seeker's personal use.

---

## Project Structure

```
/jobpilot
├── app/
│   ├── api/              FastAPI routers
│   ├── core/             Config, logging, startup
│   ├── db/               Engine, session
│   ├── models/           SQLAlchemy ORM models
│   ├── schemas/          Pydantic schemas
│   ├── services/
│   │   ├── jobs/         Discovery, parser, dedup
│   │   ├── resume/       Ingestion, tailoring, generator
│   │   ├── scoring/      Match scoring engine
│   │   ├── contacts/     Public contact discovery
│   │   ├── messaging/    Outreach draft generator
│   │   ├── compliance/   Rate limiting, guardrails
│   │   └── scheduler/    APScheduler
│   ├── templates/        Jinja2 resume + outreach templates
│   ├── utils/            Text, hashing, export
│   └── main.py           FastAPI entry point
├── frontend/             React 18 + Vite dashboard
├── browser_assist/       Chrome extension (Manifest V3)
├── tests/                Unit + compliance tests
├── scripts/              Bootstrap + export CLI
├── .env.example
├── docker-compose.yml
└── README.md
```

---

## Future Improvements

- [ ] LinkedIn public search integration (RSS or public API where available)
- [ ] PDF export for tailored resumes (via WeasyPrint or reportlab)
- [ ] LLM-powered NLP tailoring (OpenAI / local Ollama) when API key provided
- [ ] Email integration for recruiter follow-up tracking
- [ ] Application tracking dashboard with status timeline
- [ ] Multi-user support with auth
- [ ] Postgres migration (just change `DATABASE_URL` in `.env`)
- [ ] Slack / email notifications for new job matches above threshold
- [ ] GitHub Actions CI for test suite

---

## License

MIT — personal and commercial use allowed.

> **This software is provided as-is. The authors make no guarantees about job outcomes, ATS compatibility, or interview selection. Use responsibly.**

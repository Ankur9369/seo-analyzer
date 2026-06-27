# ⚡ SEO Analyzer — Woorank-like SEO Audit Tool

A full-featured SEO analysis engine built with **FastAPI (Python)** and plain **HTML/CSS/JS**.
No paid APIs. No Woorank APIs. 100% custom-built.

---

## 📸 Features

| Category | What's Analyzed |
|---|---|
| **SEO Audit** | Meta title, meta description, H1–H6 headings, image alt tags, URL structure, internal/external links |
| **Technical SEO** | HTTPS/SSL, robots.txt, sitemap.xml, canonical tags, indexability, mobile friendliness, redirect chain, structured data |
| **Performance** | Response time, HTML size, blocking scripts, resource hints, lazy loading, compression |
| **Content Analysis** | Word count, readability (Flesch, Kincaid, Fog), keyword density, heading hierarchy |
| **Social/Trust** | Open Graph tags, Twitter Card tags, favicon, language attribute |
| **SEO Scoring** | 0–100 score per category + weighted overall score + letter grade |

---

## 🗂️ Project Structure

```
seo-analyzer/
├── backend/
│   ├── main.py              # FastAPI app entry point
│   ├── requirements.txt
│   ├── api/
│   │   └── routes.py        # POST /api/analyze, GET /api/results/:id
│   ├── core/
│   │   ├── analyzer.py      # Orchestrator
│   │   ├── crawler.py       # Async HTTP crawler
│   │   ├── seo_audit.py     # On-page SEO checks
│   │   ├── technical_seo.py # Technical SEO checks
│   │   ├── content_analysis.py
│   │   ├── performance.py
│   │   ├── social_meta.py
│   │   └── scoring.py       # Scoring engine
│   └── models/
│       └── database.py      # SQLite async job storage
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   └── js/app.js
├── start.sh
├── seo-analyzer.service     # systemd service
└── nginx.conf               # Nginx reverse proxy config
```

---

## 🚀 Quick Start (Local)

### 1. Clone the repo
```bash
git clone https://github.com/yourusername/seo-analyzer.git
cd seo-analyzer
```

### 2. Install dependencies
```bash
cd backend
pip install -r requirements.txt
```

### 3. Run the server
```bash
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### 4. Open in browser
```
http://localhost:8000
```

---

## 🖥️ VPS Deployment

### Step 1 — Upload files
```bash
scp -r seo-analyzer/ user@yourserver:/var/www/seo-analyzer
```

### Step 2 — Install dependencies on server
```bash
cd /var/www/seo-analyzer/backend
pip install -r requirements.txt
```

### Step 3 — Set up systemd service
```bash
sudo cp /var/www/seo-analyzer/seo-analyzer.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable seo-analyzer
sudo systemctl start seo-analyzer
```

### Step 4 — Set up Nginx
```bash
# Edit nginx.conf to replace 'yourdomain.com' with your actual domain
sudo cp /var/www/seo-analyzer/nginx.conf /etc/nginx/sites-available/seo-analyzer
sudo ln -s /etc/nginx/sites-available/seo-analyzer /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

### Step 5 — SSL with Let's Encrypt
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

---

## 📡 API Documentation

### POST `/api/analyze`
Start an SEO analysis job.

**Request:**
```json
{ "url": "https://example.com" }
```

**Response:**
```json
{
  "job_id": "uuid-here",
  "status": "pending",
  "url": "https://example.com",
  "message": "Analysis started. Poll /api/results/{job_id} for results."
}
```

---

### GET `/api/results/{job_id}`
Get job status and results.

**Response (pending):**
```json
{ "job_id": "...", "status": "pending", "url": "...", "result": null }
```

**Response (completed):**
```json
{
  "job_id": "...",
  "status": "completed",
  "url": "https://example.com",
  "result": {
    "scores": {
      "overall_score": 74,
      "grade": "B",
      "technical_seo_score": 80,
      "onpage_seo_score": 70,
      "performance_score": 65,
      "content_quality_score": 75
    },
    "seo_audit": { ... },
    "technical_seo": { ... },
    "performance": { ... },
    "content_analysis": { ... },
    "social_meta": { ... },
    "priority_recommendations": [ ... ]
  }
}
```

---

## 📊 SEO Scoring Explanation

### Philosophy
Each category starts at 100 and points are **deducted** for issues found.

### Category Weights

| Category | Weight | Max Score |
|---|---|---|
| Technical SEO | 30% | 100 |
| On-Page SEO | 30% | 100 |
| Performance | 20% | 100 |
| Content Quality | 20% | 100 |

**Overall = (Tech × 0.30) + (OnPage × 0.30) + (Perf × 0.20) + (Content × 0.20)**

### Grade Scale

| Score | Grade |
|---|---|
| 85–100 | A |
| 70–84 | B |
| 55–69 | C |
| 40–54 | D |
| 0–39 | F |

### Technical SEO Deductions (30pts total possible)
- No HTTPS: -20
- Invalid SSL: -10
- No robots.txt: -5
- No sitemap.xml: -10
- No canonical tag: -10
- Page noindexed: -20
- No mobile viewport: -15
- No structured data: -10

### On-Page SEO Deductions
- Bad meta title: -20
- Bad meta description: -20
- H1 issue: -15
- >20% images missing alt: -15
- Dirty URL structure: -10
- Too few internal links: -10
- No OG tags: -5
- No favicon: -5

### Performance Deductions
- Response > 600ms: -30
- Response > 1500ms: -20
- >2 blocking scripts: -20
- No compression: -15
- No resource hints: -10
- No lazy loading: -5

### Content Quality Deductions
- <300 words: -20
- <900 words: -15
- Flesch < 60: -20
- Flesch < 30: -15
- Heading hierarchy issues: -20
- No lang attribute: -10

---

## 🔧 Backend Architecture

```
Request → FastAPI → Background Task → Analyzer Orchestrator
                                          ├── Crawler (aiohttp)
                                          ├── SEO Audit (BeautifulSoup)
                                          ├── Technical SEO (BS4 + aiohttp)
                                          ├── Content Analysis (textstat)
                                          ├── Performance (BS4 + headers)
                                          ├── Social Meta (BS4)
                                          └── Scoring Engine
                                                    ↓
                                            SQLite (aiosqlite)
                                                    ↓
                                       GET /api/results/:id → Response
```

- **Async throughout**: All I/O uses `asyncio` + `aiohttp` for non-blocking crawls
- **Background tasks**: FastAPI `BackgroundTasks` for async job processing
- **Job queue**: SQLite with aiosqlite for lightweight persistent job storage
- **No external SEO APIs**: Everything is computed from raw HTML + HTTP responses

---

## 📦 Tech Stack

| Component | Tech |
|---|---|
| Backend | Python 3.11+, FastAPI, uvicorn |
| Crawler | aiohttp, certifi |
| HTML Parsing | BeautifulSoup4, lxml |
| Readability | textstat |
| Job Storage | SQLite, aiosqlite |
| Frontend | Plain HTML5, CSS3, Vanilla JS |
| Web Server | Nginx (production) |
| Process Manager | systemd (production) |

---

## 📋 Requirements

- Python 3.11+
- pip
- Linux/macOS/Windows (WSL recommended for Windows)

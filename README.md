
# CareerScope

### Understand the Job Market. Improve Your Career Readiness.

CareerScope is a full-stack job market analytics and resume analysis platform that helps users explore hiring trends, evaluate their resumes against career roles, identify skill gaps, and improve their resume content.

<p align="center">
  <a href="https://careerscope-e9x.pages.dev">
    <strong>🚀 Live Demo</strong>
  </a>
  &nbsp; | &nbsp;
  <a href="https://github.com/prachi134-hash/CareerScope">
    <strong>Source Code</strong>
  </a>
</p>

---

## Overview

CareerScope combines job market analytics, resume matching, and AI-powered resume improvement in one platform.

Users can explore in-demand skills, analyze job market trends, compare their resumes against career roles, and receive suggestions to improve their resume bullet points.

## Features

### 📊 Job Market Analytics
- Explore insights from approximately 123,842 job postings.
- Identify in-demand technical skills.
- Explore job distribution across locations.
- Analyze hiring trends across career roles.

### 📄 Resume Analysis
- Upload PDF resumes for analysis.
- Generate role-based resume match scores.
- Identify matched and missing technical skills.
- Explore potential career roles based on resume skills.

### 🎯 Job Description Matching
- Compare resume skills against a specific job description.
- Identify relevant and missing skills.
- Understand areas that need improvement.

### ✨ AI-Powered Resume Coaching
- Generate suggestions for improving resume bullet points.
- Integrate Google Gemini for AI-generated recommendations.
- Validate generated suggestions before returning them.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React, Vite, React Router |
| Styling | Tailwind CSS |
| Charts | Recharts |
| Backend | Python, Flask |
| Database | TiDB Cloud (MySQL-compatible) |
| Matching | TF-IDF, Cosine Similarity, Skill Overlap |
| AI Integration | Google Gemini API |
| Frontend Hosting | Cloudflare Pages |
| Backend Hosting | Render |
| Version Control | Git, GitHub |

## Architecture

```text
             USER
               |
               v
       React + Vite Frontend
        (Cloudflare Pages)
               |
               v
          Flask REST API
             (Render)
               |
        +------+------+
        |             |
        v             v
     TiDB Cloud    Gemini API
   (Job Database) (AI Coaching)
```

## Performance and Engineering

- Optimized SQL queries for faster resume matching.
- Cached role requirements and matching data.
- Implemented response caching with database-version invalidation.
- Added frontend request caching and in-flight request deduplication.
- Implemented API usage limits.
- Added database connectivity checks and production configuration validation.

## Security and Privacy

- PDF resumes are processed in memory and are not permanently stored by CareerScope.
- Email addresses and phone numbers are redacted before resume text is sent to Gemini.
- AI processing is limited to 6,000 characters of resume text.
- Other personal details may remain in the text.
- Database connections use TLS.
- Environment variables are used for sensitive configuration.
- API usage limits help control resource consumption.

**Privacy note:** Avoid uploading sensitive personal information.

## Dataset

CareerScope uses approximately 123,842 job postings for its job market analytics and resume matching features.

The dataset supports:
- Skill-demand analysis.
- Location-based job insights.
- Career-role comparisons.
- Resume-to-role matching.

## Getting Started

### Prerequisites

- Python 3.13
- Node.js and npm
- MySQL 8 or a compatible TiDB instance
- Git

### 1. Clone the repository

```bash
git clone https://github.com/prachi134-hash/CareerScope.git
cd CareerScope
```

### 2. Backend setup

```powershell
cd backend

python -m venv venv
.\venv\Scripts\Activate.ps1

pip install -r requirements-runtime.txt
```

Create a `.env` file using `.env.example` and configure your database credentials and required environment variables.

Start the backend:

```powershell
python run.py
```

Backend URL:

`http://127.0.0.1:5000`

### 3. Frontend setup

Open another terminal:

```powershell
cd frontend
npm install
```

Create a `.env` file:

```env
VITE_API_URL=http://127.0.0.1:5000
VITE_GITHUB_URL=https://github.com/prachi134-hash/CareerScope
```

Start the frontend:

```powershell
npm run dev
```

Frontend URL:

`http://localhost:5173`

## Deployment

| Component | Platform |
|---|---|
| Frontend | Cloudflare Pages |
| Backend | Render |
| Database | TiDB Cloud |

**Live application:** https://careerscope-e9x.pages.dev

**Backend health check:** https://careerscope-backend.onrender.com/api/health

## Future Improvements

- Expand job market data coverage.
- Improve matching evaluation using labeled resume-role examples.
- Add automated CI checks for backend tests and frontend builds.
- Enhance dashboard filtering and data exploration.

## Author

**Prachi Manwar**

Computer Engineering Student | Full-Stack Developer

[GitHub Profile](https://github.com/prachi134-hash)

---

<p align="center">
  <strong>CareerScope — Make informed career decisions with data.</strong>
</p>


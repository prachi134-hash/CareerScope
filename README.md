\# CareerScope



\*\*Understand the job market. Improve your career readiness.\*\*



CareerScope is a job-market analytics and resume analysis platform that helps users explore hiring trends, evaluate their resumes, identify skill gaps, and discover potential career paths.



\## Features



\- \*\*Market Dashboard:\*\* Explore job demand, location trends, hiring patterns, and in-demand skills.

\- \*\*Resume Analysis:\*\* Upload a PDF resume and receive a role-based match score.

\- \*\*Skill Gap Analysis:\*\* Identify matching skills and skills that need improvement.

\- \*\*Role Recommendations:\*\* Discover potential job roles based on your resume.

\- \*\*Job Description Matching:\*\* Compare your resume against a pasted job description.

\- \*\*AI Career Coach:\*\* Get resume improvement suggestions, bullet-point rewrites, and project ideas.



\## Tech Stack



| Category | Technologies |

|---|---|

| Frontend | React, Vite, React Router, Recharts, Tailwind CSS |

| Backend | Python, Flask, Flask-CORS |

| Database | MySQL |

| Matching | TF-IDF, Cosine Similarity, Skill Extraction |

| AI Integration | LLM API Integration |



\## Dataset



CareerScope uses approximately \*\*123,842 job postings\*\* for job-market analytics and resume matching.



The dataset supports insights into job demand, locations, roles, and in-demand skills.



\## Project Structure



```text

CareerScope/

├── backend/

│   ├── app/

│   │   ├── routes/

│   │   └── services/

│   ├── data/

│   ├── evaluation/

│   ├── pipeline/

│   ├── tests/

│   ├── requirements.txt

│   └── run.py

│

├── frontend/

│   ├── public/

│   ├── src/

│   │   ├── components/

│   │   └── pages/

│   ├── package.json

│   └── vite.config.js

│

├── .gitignore

└── README.md

```



\## Run Locally



The project contains separate backend and frontend applications.



\### Prerequisites

\- Python

\- Node.js and npm

\- MySQL



\### Backend Setup



```powershell

cd backend

python -m venv venv

.\\venv\\Scripts\\Activate.ps1

pip install -r requirements.txt

```



Configure your environment variables and MySQL database, then start Flask:



```powershell

python run.py

```



\### Frontend Setup



Open another terminal:



```powershell

cd frontend

npm install

npm run dev

```



Open the local frontend URL displayed by Vite in your terminal.



\## Project Status



Core frontend, backend, database integration, market analytics, and resume analysis features are implemented.



Performance improvements and further enhancements are ongoing.



\---



\*\*CareerScope — Understand the job market. Improve your career readiness.\*\*


# 🚀 CareerPilot — AI-Powered Candidate Career Acceleration Platform

<p align="center">
  <img src="logo.png" alt="CareerPilot Logo" width="180" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Django-REST_Framework-092E20?style=for-the-badge&logo=django&logoColor=white" />
  <img src="https://img.shields.io/badge/React-19.2-61DAFB?style=for-the-badge&logo=react&logoColor=black" />
  <img src="https://img.shields.io/badge/Vite-7.2-646CFF?style=for-the-badge&logo=vite&logoColor=white" />
  <img src="https://img.shields.io/badge/Gemini_AI-Hybrid_RAG-8E75B2?style=for-the-badge&logo=google&logoColor=white" />
  <img src="https://img.shields.io/badge/FAISS-Vector_Search-00599C?style=for-the-badge" />
  <img src="https://img.shields.io/badge/KaTeX-Math_Rendering-329684?style=for-the-badge" />
  <img src="https://img.shields.io/badge/AWS-EC2_t3.small-232F3E?style=for-the-badge&logo=amazon-aws&logoColor=white" />
  <img src="https://img.shields.io/badge/License-MIT-green.svg?style=for-the-badge" />
</p>

---

<p align="center">
  <img src="home_hero_banner.png" alt="CareerPilot Hero Platform Suite" width="900" />
</p>

---

## 📖 Table of Contents
- [🌐 Project Overview](#-project-overview)
- [🔗 Live Production URLs & Quick Directory](#-live-production-urls--quick-directory)
- [🌟 Complete Feature Suite & UI Previews](#-complete-feature-suite--ui-previews)
- [🧠 Hybrid Study Notes RAG & KaTeX Pipeline](#-hybrid-study-notes-rag--katex-pipeline)
- [📸 Application UI Gallery](#-application-ui-gallery)
- [🎬 UI Animation & Visual Design Engine](#-ui-animation--visual-design-engine)
- [🏗 System Architecture & Modular Django Design](#-system-architecture--modular-django-design)
- [🛠 Technology Stack](#-technology-stack)
- [📂 Project Structure](#-project-structure)
- [💻 Local Development Setup](#-local-development-setup)
- [🧪 Verification & Test Commands](#-verification--test-commands)
- [☁️ AWS Production, DevOps & CI/CD Pipeline](#%EF%B8%8F-aws-production-devops--cicd-pipeline)
- [📜 License & Author](#-license--author)

---

## 🌐 Project Overview

**CareerPilot** is a full-stack **AI candidate preparation and career acceleration platform**. It unifies **ATS resume compatibility scoring**, **executive LaTeX PDF resume building**, **AI candidate voice interviews (CV-based and Topic-based)**, a **Hybrid Study Notes RAG Assistant with KaTeX formula rendering**, an **integrated LeetCode-style online compiler**, **CS core subject trackers**, **career roadmap generation**, and **real-time job discovery**.

Powered by **Google Gemini AI**, **FAISS (`IndexFlatIP`) + `scikit-learn` TF-IDF search**, **local Ollama fallback (`qwen2.5:1.5b`)**, **Django REST Framework**, and a **React 19.2 / Vite 7.2 / Tailwind CSS 4** frontend, CareerPilot runs seamlessly both in local development and live on AWS EC2.

---

## 🔗 Live Production URLs & Quick Directory

> [!IMPORTANT]
> CareerPilot is live on AWS EC2 (`t3.small`) behind Nginx with an Elastic IP (`51.21.136.193`).

- **Main Domain**: [https://careerpilot.website](https://careerpilot.website)
- **Direct Static IP Access**: [http://51.21.136.193](http://51.21.136.193)

### 📍 Web Application Page Directory

| Feature / Page Module | Production Web URL |
| :--- | :--- |
| **🏠 Home Landing Page** | [https://careerpilot.website/](https://careerpilot.website/) |
| **📊 ATS Resume Screener** | [https://careerpilot.website/upload](https://careerpilot.website/upload) |
| **📄 Executive LaTeX Resume Architect** | [https://careerpilot.website/app/builder/default](https://careerpilot.website/app/builder/default) |
| **🎙️ Preparation Hub (AI Interview, Study Notes, DSA, Mock Test)** | [https://careerpilot.website/preparation](https://careerpilot.website/preparation) |
| ├── **Operating Systems Theory** | [https://careerpilot.website/preparation/theory/OS](https://careerpilot.website/preparation/theory/OS) |
| ├── **DBMS Theory** | [https://careerpilot.website/preparation/theory/DBMS](https://careerpilot.website/preparation/theory/DBMS) |
| ├── **Computer Networks Theory** | [https://careerpilot.website/preparation/theory/CN](https://careerpilot.website/preparation/theory/CN) |
| ├── **System Design Theory** | [https://careerpilot.website/preparation/theory/SystemDesign](https://careerpilot.website/preparation/theory/SystemDesign) |
| ├── **OOPs Theory** | [https://careerpilot.website/preparation/theory/OOPs](https://careerpilot.website/preparation/theory/OOPs) |
| ├── **Mock Test Arena** | [https://careerpilot.website/preparation/mock-test](https://careerpilot.website/preparation/mock-test) |
| └── **DSA Online Compiler** | [https://careerpilot.website/compiler](https://careerpilot.website/compiler) |
| **💼 Real-Time Live Job Matcher** | [https://careerpilot.website/jobs](https://careerpilot.website/jobs) |
| **📈 Candidate Scorecard Dashboard** | [https://careerpilot.website/dashboard](https://careerpilot.website/dashboard) |
| **🔐 Login & Authentication** | [https://careerpilot.website/login](https://careerpilot.website/login) |

### 🛠️ Core Backend Endpoints
- **API Health Check**: [https://careerpilot.website/api/health](https://careerpilot.website/api/health)
- **Prometheus Metrics**: [https://careerpilot.website/metrics](https://careerpilot.website/metrics)
- **Django Admin Panel**: [https://careerpilot.website/admin/](https://careerpilot.website/admin/)

---

## 🌟 Complete Feature Suite & UI Previews

### 1. 📚 Study Notes Hybrid RAG Assistant & Summarizer (with KaTeX Math Rendering)
- **Multi-Format & Folder Upload**: Ingests single/multiple files or entire folders (`.pdf`, `.pptx`, `.ppt`, `.docx`, `.doc`, `.txt`, `.md`, `.csv`, `.json`) page-by-page and slide-by-slide.
- **Smart Query Correction & File-Type Routing**: Gemini query rewriting cleans informal queries, resolves conversation history follow-ups, and automatically scopes requests like *"what in the ppt"* to uploaded presentation slides while expanding shorthand terms (e.g. `tech` → `technology stack frameworks`).
- **Dual-Verified Grounded Q&A & Out-of-Context Gate**: Indexes normalized TF-IDF + lexical chunks in a persistent local **FAISS (`IndexFlatIP`)** workspace store (`backend/rag_vectordb/`), verifies context strictly with **Gemini** (primary) or local **Ollama (`qwen2.5:1.5b`)** (fallback), cites exact source pages/slides, and rejects unrelated questions with `"Context not present in the uploaded notes/documents."`
- **Multi-Topic Detailed Summaries & RL Feedback**: Generates structured study guides (**Overview & Objectives**, **Complete Topic-by-Topic Breakdown**, **Technologies, Tools & Stack**, **Key Takeaways & Future Scope**) or quick bullet notes inside a scrollable reader with `👍 Helpful` / `👎 Improve` reinforcement-style feedback tuning.
- **KaTeX Mathematical Formula Rendering**: Renders inline (`$...$`, `\(...\)`) and display block (`$$...$$`, `\[...\]`) math equations (e.g. $x_{\mathrm{sin}} = \sin(2\pi x / P)$, $R^2$, $\text{RMSE}$) cleanly without breaking currency literals or inline code.
- 📁 **Source Code**: [NotesRagTab.jsx](client/src/Components/NotesRagTab.jsx), [rag_service.py](backend/rag_service.py), [views.py](backend/api/views.py), [urls.py](backend/api/urls.py)

### 2. 🎙️ AI Candidate Voice Mock Interviews (CV-Based & Topic-Based)
- **Dual Interview Tracks**: Supports both **1. Technical Interview Round** (`70% Technical • 20% English • 10% Fluency`) and **2. HR & Behavioral Round** (`50% Behavioral • 30% Communication • 20% Leadership`).
- **Two Ways to Start**:
  1. **CV-Personalized Mode**: Upload a `PDF`, `DOCX`, or `TXT` resume to generate project- and skill-specific interview questions.
  2. **Practice by Topic Name (No CV Needed)**: Enter any topic/domain (e.g. `AI ML Interview`, `Data Science & NLP`, `React & Frontend`, `Python & Django`, `System Design`, `DevOps & Cloud`) to generate a structured 8-question interview immediately.
- **Calibrated Evaluation & Fallback**: Evaluates spoken/text responses with strict technical calibration, lenient JSON recovery, deterministic fallback scoring, and adaptive follow-up questions persisted to results history.
- 📁 **Source Code**: [Preparation.jsx](client/src/pages/Preparation.jsx), [ai_integration.py](backend/ai_integration.py), [MockTest.jsx](client/src/pages/MockTest.jsx)

<p align="center">
  <img src="mock_interview_preview.png" alt="AI Voice-Based CV Interview UI" width="850" />
</p>

### 3. 🎓 Computer Science Special, Top 260 DSA & Integrated Online Compiler
- **CSE Special Hub**: Dedicated preparation tracks covering Data Structures & Algorithms (DSA), OOPs, Operating Systems (OS), DBMS, Computer Networks (CN), and System Design with complexity reference cards.
- **Integrated LeetCode Workspace & Multi-Language Compiler**: Interactive problem workspace supporting Python 3, C++, Java, and JavaScript execution against test cases via Judge0 CE with local runtime fallback (`ListNode` / `TreeNode` harness included).
- 📁 **Source Code**: [LeetCodeWorkspace.jsx](client/src/Components/LeetCodeWorkspace.jsx), [OnlineCompiler.jsx](client/src/pages/OnlineCompiler.jsx), [judge0_service.py](backend/judge0_service.py), [OsTheory.jsx](client/src/pages/OsTheory.jsx), [DbmsTheory.jsx](client/src/pages/DbmsTheory.jsx), [CnTheory.jsx](client/src/pages/CnTheory.jsx), [SystemDesignTheory.jsx](client/src/pages/SystemDesignTheory.jsx), [OopsTheory.jsx](client/src/pages/OopsTheory.jsx)

<p align="center">
  <img src="cse_special_preview.png" alt="Computer Science Special Hub UI" width="850" />
</p>

<p align="center">
  <img src="dsa_masterclass_theory.png" alt="DSA Masterclass Theory UI" width="850" />
</p>

### 4. 📊 ATS Resume Screener & Skill Alignment Engine
- **Instant Match Scorecard (0–100%)**: Evaluates uploaded `PDF` and `DOCX` CVs against target job descriptions using `scikit-learn` TF-IDF cosine similarity and Gemini AI scoring (`model1.py`–`model4.py`).
- **ATS Parser Compatibility & Skill Booster**: Detects missing technical keywords, suggests stronger bullet rewrites, and highlights formatting improvements.
- 📁 **Source Code**: [Upload.jsx](client/src/pages/Upload.jsx), [Result.jsx](client/src/pages/Result.jsx), [model1.py](backend/model1.py), [views.py](backend/api/views.py)

<p align="center">
  <img src="ats_screener_preview.png" alt="ATS Resume Screener UI" width="850" />
</p>

### 5. 📄 Executive LaTeX Resume Architect & PDF Compiler
- **Dynamic Templates & Live Compilation**: Choose from curated LaTeX and visual templates with stream-specific skill suggestions, live code/form editing, PDF preview compilation, and DOCX export.
- 📁 **Source Code**: [ResumeBuilder.jsx](client/src/pages/ResumeBuilder.jsx), [Preview.jsx](client/src/pages/Preview.jsx), [MakerOptions.jsx](client/src/pages/MakerOptions.jsx)

<p align="center">
  <img src="latex_resume_builder.png" alt="LaTeX Resume Architect UI" width="850" />
</p>

### 6. 📈 Candidate Scorecard Dashboard, Task Tracker & Career Roadmap
- **Unified Dashboard & PDF Diagnostic Export**: Tracks historical ATS scans, saved resumes, mock test breakdowns, and interview evaluations with 1-click PDF report exports.
- **Preparation Task Tracker & Roadmaps**: Daily study task scheduling, streak tracking, overdue email reminders (`/api/interview/notify-overdue`), and personalized role roadmaps (`/api/interview/roadmap`).
- 📁 **Source Code**: [dashboard.jsx](client/src/pages/dashboard.jsx), [Preparation.jsx](client/src/pages/Preparation.jsx)

<p align="center">
  <img src="dashboard_preview.png" alt="Candidate Dashboard UI" width="850" />
</p>

<p align="center">
  <img src="preparation_task_tracker.png" alt="Preparation Task Tracker UI" width="850" />
</p>

<p align="center">
  <img src="career_roadmap_visualizer.png" alt="Career Roadmap Visualizer UI" width="850" />
</p>

### 7. 💼 Real-Time Live Job Matcher & Career Chatbot
- **Live Tech Jobs & Coaching**: Fetches live postings via Arbeitnow & RapidAPI JSearch with fresher/experience filters and connects candidates with an interactive resume/career assistant.
- 📁 **Source Code**: [Jobs.jsx](client/src/pages/Jobs.jsx), [Chatbot.jsx](client/src/pages/Chatbot.jsx)

---

## 🧠 Hybrid Study Notes RAG & KaTeX Pipeline

```mermaid
flowchart LR
    Upload["Upload Files / Folder\n(PDF, PPTX, DOCX, TXT, MD, CSV, JSON)"] --> Extract["Page & Slide Extractor\n(PyPDF2, pdfplumber, python-docx, python-pptx)"]
    Extract --> Chunk["Noise-Filtered Chunking\n(550 chars, 100 overlap)"]
    Chunk --> FAISS[("Local FAISS Vector DB\nIndexFlatIP + TF-IDF + chunks.json")]

    Query["User Question + Chat History"] --> Rewrite["Gemini Query Rewriter\n(Grammar fix, history resolution, file-type routing)"]
    Rewrite --> Gate{"Broad Overview\nor Specific Query?"}
    Gate -->|Specific Q&A| Search["Multi-Query Hybrid Search\n(FAISS + Lexical + Neighbor Expansion)"]
    Search --> Cutoff{"Relevance Check\nPassed?"}
    Cutoff -->|No| Reject["Context not present in\nuploaded notes/documents."]
    Cutoff -->|Yes| Synth["Gemini Grounded Synthesis\n(Local Ollama Fallback)"]
    Gate -->|Broad / File Overview| Sample["Even Chunk Sampling\n(Scoped to PPT/PDF/All Files)"] --> Synth
    Synth --> KaTeX["NotesRagTab Formatter\n(KaTeX Math + Markdown + Citations + RL Feedback)"]
```

- **Study Notes REST Endpoints** ([urls.py](backend/api/urls.py)):
  - `GET /api/notes-rag/status` — Loaded workspace files, chunk count, local model detection, and RL stats
  - `POST /api/notes-rag/upload` — Multi-file or folder ingestion into FAISS
  - `POST /api/notes-rag/ask` — Hybrid Gemini + FAISS RAG Q&A with history and strict out-of-context gating
  - `POST /api/notes-rag/summarize` — Structured multi-topic or bullet-point summary across all or scoped files
  - `POST /api/notes-rag/clear` — Clear workspace index or remove a single document
  - `POST /api/notes-rag/feedback` — Record `👍`/`👎` RL reward signals to adapt retrieval depth and length

---

## 📸 Application UI Gallery

| Feature Preview | Visual | Feature Preview | Visual |
| :--- | :---: | :--- | :---: |
| **ATS Resume Screener** | <img src="ats_screener_preview.png" alt="ATS Resume Screener" width="400" /> | **Candidate Dashboard** | <img src="dashboard_preview.png" alt="Candidate Dashboard" width="400" /> |
| **LaTeX Resume Architect** | <img src="latex_resume_builder.png" alt="LaTeX Resume Architect" width="400" /> | **AI Voice Mock Interview** | <img src="mock_interview_preview.png" alt="AI Voice Mock Interview" width="400" /> |
| **CSE Special Hub** | <img src="cse_special_preview.png" alt="CSE Special Hub" width="400" /> | **DSA Masterclass Theory** | <img src="dsa_masterclass_theory.png" alt="DSA Masterclass Theory" width="400" /> |

---

## 🎬 UI Animation & Visual Design Engine

The frontend ([Home.jsx](client/src/pages/Home.jsx), [home.css](client/src/css/home.css), [index.css](client/src/index.css)) combines rich motion and typography:
- **Framer Motion (`framer-motion`)** & **GSAP (`gsap`)**: Scroll-linked transforms and micro-interactions.
- **Lenis Smooth Scroll (`lenis`)**: Inertial momentum scrolling across landing and dashboard views.
- **Claude Amber Design System & Responsive Mobile Dock**: Light/dark themes paired with [`MobileBottomDock.jsx`](client/src/Components/MobileBottomDock.jsx) and KaTeX font isolation (`*:not(.katex):not(.katex *):not(code):not(pre)`).

---

## 🏗 System Architecture & Modular Django Design

CareerPilot uses a modular **Django REST backend** paired with a **React 19.2 / Vite 7.2 SPA** served behind **Nginx** on AWS EC2:

```mermaid
flowchart TD
    User([Candidate / Recruiter]) -->|HTTPS Traffic| Nginx[Nginx Reverse Proxy]

    subgraph AWS_EC2["AWS EC2 Server (t3.small / 2GB RAM / 20GB SSD)"]
        Nginx -->|Static Assets /assets/| Dist[Client Build /client/dist/]
        Nginx -->|Proxy Pass http://127.0.0.1:8000| Gunicorn[Gunicorn WSGI Application]

        subgraph Django_Backend["Django Domain Apps & Unified /api/ Router"]
            Gunicorn --> CoreAPI[api/: Unified REST, Study Notes RAG & Diagnostics]
            Gunicorn --> AuthApp[auth_app/: User Auth, Google SSO & Email OTP]
            Gunicorn --> ScreenerApp[screener_app/: ATS Resume Analyzer & Job Search]
            Gunicorn --> BuilderApp[builder_app/: LaTeX Builder, DOCX & Chatbot]
            Gunicorn --> InterviewApp[interview_app/: Topic/CV Voice Interview & Mock Tests]
            Gunicorn --> LearningApp[learning_app/: CS Theory & Stream Keywords]
            Gunicorn --> TrackerApp[tracker_app/: Dashboard, Resumes & Roadmap]
        end

        CoreAPI & AuthApp & ScreenerApp & BuilderApp & InterviewApp & LearningApp & TrackerApp --> DB[(SQLite / PostgreSQL via dj-database-url)]
        CoreAPI --> VectorDB[(FAISS IndexFlatIP + chunks.json)]
    end

    CoreAPI & ScreenerApp & InterviewApp & BuilderApp -->|AI Requests| Gemini[Google Gemini AI]
    CoreAPI -.->|Optional Local Fallback| Ollama[Ollama Local LLM :11434]
    ScreenerApp -->|Job Feeds| JobAPI[Arbeitnow / RapidAPI JSearch]
```

### 📦 Django Domain Apps & Route Prefixes

| App Name | Path | Responsibilities | Mounted Routes |
| :--- | :--- | :--- | :--- |
| **`api`** | [backend/api/](backend/api/) | Unified REST endpoints, Study Notes RAG, PDF reports, Prometheus metrics, health check | `/api/notes-rag/*`, `/api/health`, `/api/compiler/*` |
| **`auth_app`** | [backend/auth_app/](backend/auth_app/) | Registration, password auth, Google SSO, 6-digit Email OTP verification, profile updates | `/api/auth/register`, `/api/auth/login`, `/api/auth/verify-otp`, `/api/auth/google` |
| **`screener_app`** | [backend/screener_app/](backend/screener_app/) | ATS scoring (TF-IDF + Gemini), summaries, text enhancement, candidate ranking, live jobs | `/api/screener/analyze-resume`, `/api/screener/recommend-jobs`, `/api/screener/search-jobs` |
| **`builder_app`** | [backend/builder_app/](backend/builder_app/) | Resume JSON parsing, LaTeX/PDF generation, DOCX export, AI resume chatbot | `/api/builder/build-resume`, `/api/builder/download-docx`, `/api/builder/chatbot/questions` |
| **`interview_app`** | [backend/interview_app/](backend/interview_app/) | CV & Topic Voice AI Interviews, graded feedback, coding mock tests, results listing | `/api/interview/interview/start`, `/api/interview/interview/grade`, `/api/interview/mock-test/submit` |
| **`learning_app`** | [backend/learning_app/](backend/learning_app/) | Stream keyword suggestions and CS fundamentals support | `/api/learning/suggest-stream-keywords` |
| **`tracker_app`** | [backend/tracker_app/](backend/tracker_app/) | Dashboard analytics, saved resume CRUD, career roadmap, task reminders | `/api/tracker/dashboard`, `/api/tracker/resumes`, `/api/tracker/interview/roadmap` |

*(Note: All core routes are also accessible directly under `/api/...` via [backend/api/urls.py](backend/api/urls.py), which the React frontend consumes.)*

---

## 🛠 Technology Stack

| Layer | Technologies & Tools |
| :--- | :--- |
| **Frontend** | React 19.2, Vite 7.2, Tailwind CSS 4, KaTeX 0.19, Framer Motion, Lenis Smooth Scroll, GSAP, Lucide React |
| **Backend** | Python 3.12, Django, Django REST Framework, django-cors-headers, Gunicorn WSGI |
| **AI & RAG** | Google Gemini AI (`google-generativeai`), Local FAISS (`faiss-cpu` `IndexFlatIP`), `scikit-learn` TF-IDF, optional local Ollama (`qwen2.5:1.5b`) |
| **Document Parsers & Compilers** | `PyPDF2`, `pdfplumber`, `python-docx`, `python-pptx`, `fpdf2`, `pandas`, `numpy`, LaTeX compilation |
| **Database** | SQLite (`backend/resume_screener.db` local fallback) / PostgreSQL or MySQL via `dj-database-url`, `psycopg2-binary`, `pymysql` |
| **Cloud & DevOps** | AWS EC2 (`t3.small`, Static Elastic IP `51.21.136.193`), Nginx, Docker & Compose, Kubernetes (`k8s/`), Terraform (`terraform/`), Prometheus/Grafana (`monitoring/`), Jenkins, GitHub Actions |

---

## 📂 Project Structure

```text
Resume_Screener/
├── .github/workflows/deploy.yml   # GitHub Actions CI/CD (test, build, EC2 deploy)
├── backend/
│   ├── config/                    # Django settings, root URL routing, WSGI/ASGI
│   ├── api/                       # Primary REST API views, URLs, models, middleware
│   ├── auth_app/                  # Authentication & OTP domain app
│   ├── screener_app/              # ATS screening & job discovery domain app
│   ├── builder_app/               # Resume builder & PDF/DOCX export app
│   ├── interview_app/             # AI interview & mock test domain app
│   ├── learning_app/              # Learning & keyword recommendation domain app
│   ├── tracker_app/               # Dashboard & career roadmap domain app
│   ├── rag_service.py             # Hybrid Gemini + FAISS Study Notes RAG engine
│   ├── ai_integration.py          # Gemini interview, ATS, roadmap & fallback logic
│   ├── judge0_service.py          # Code execution & LeetCode driver wrapper
│   ├── model1.py ... model4.py    # ML/TF-IDF matching & NLP helpers
│   ├── test_notes_rag.py          # Multi-format Study Notes RAG verification suite
│   ├── requirements.txt           # Backend Python dependencies
│   └── .env.example               # Environment variable template
├── client/
│   ├── package.json               # React 19.2, Vite 7.2, Tailwind 4, KaTeX 0.19
│   └── src/
│       ├── App.jsx                # React Router routes
│       ├── index.css              # Theme tokens & KaTeX font isolation
│       ├── Components/
│       │   ├── NotesRagTab.jsx    # Study Notes UI & KaTeX equation renderer
│       │   ├── LeetCodeWorkspace.jsx
│       │   └── ...
│       └── pages/                 # Home, Upload, Result, Preparation, Jobs, etc.
├── docker/                        # Nginx reverse-proxy configs
├── k8s/                           # Kubernetes deployment, ingress, HPA manifests
├── monitoring/                    # Prometheus alerts & Grafana dashboards
├── terraform/                     # AWS VPC, EC2, S3, RDS IaC definitions
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
├── DEVOPS.md                      # Detailed DevOps & Cloud architecture guide
└── requirements.txt               # Root Python dependencies mirror for CI/Docker
```

---

## 💻 Local Development Setup

### 1. Clone Repository
```bash
git clone https://github.com/mukundkhandelwal463/careerpilot.git
cd careerpilot
```

### 2. Backend Setup (Django + RAG)
```bash
# Create Python virtual environment
python -m venv .venv

# Activate environment
source .venv/bin/activate  # On Windows PowerShell: .venv\Scripts\Activate.ps1

# Install dependencies (includes faiss-cpu and python-pptx)
pip install -r backend/requirements.txt

# Configure environment variables
cp backend/.env.example backend/.env
# Add GEMINI_API_KEY (and optional SMTP / Google OAuth keys) in backend/.env

# Run database migrations & start backend server
python backend/manage.py migrate
python backend/manage.py runserver 8000
```

*(Optional)* For offline local fallback in Study Notes RAG when Gemini is unavailable, install [Ollama](https://ollama.com/) and pull the default lightweight model:
```bash
ollama pull qwen2.5:1.5b
ollama serve
```

### 3. Frontend Setup (React / Vite)
```bash
cd client
npm install
npm run dev
```
Open [http://localhost:5173](http://localhost:5173) in your browser.

---

## 🧪 Verification & Test Commands

```bash
# 1. Django system & URL sanity check
python backend/manage.py check

# 2. Multi-format Study Notes RAG suite (PPTX/DOCX/TXT ingestion, FAISS Q&A, summary, guardrail)
cd backend
python -u test_notes_rag.py

# 3. Build frontend production bundle (verifies Vite + KaTeX assets)
cd ../client
npm run build
```

---

## ☁️ AWS Production, DevOps & CI/CD Pipeline

CareerPilot includes production deployment configs and full IaC documentation in [DEVOPS.md](DEVOPS.md):
- **Live Server**: AWS EC2 `t3.small` (2 GB RAM + 2 GB `/swapfile`, 20 GB SSD) bound to Elastic IP `51.21.136.193` ([ec2-userdata.sh](ec2-userdata.sh)).
- **WSGI & Proxy**: Gunicorn (`--workers 3 --threads 2 --timeout 120`) behind Nginx (`client_max_body_size 50M`, `proxy_read_timeout 120s`, immutable `/assets/` caching) managed by systemd.
- **GitHub Actions CI/CD** ([deploy.yml](.github/workflows/deploy.yml)): On every push to `main`, installs `requirements.txt`, validates `python backend/manage.py check`, builds `client/dist/` via Node 20, and deploys via SSH to EC2 (`git reset --hard origin/main`, `pip install`, `manage.py migrate`, `npm run build`, systemd reload).
- **Additional DevOps Manifests**: [docker-compose.yml](docker-compose.yml), [Dockerfile.backend](Dockerfile.backend), [Dockerfile.frontend](Dockerfile.frontend), [Jenkinsfile](Jenkinsfile), [k8s/](k8s/), [terraform/](terraform/), and [monitoring/](monitoring/).

---

## 📜 License & Author

Distributed under the **MIT License**.

**Author**: Mukund Khandelwal ([GitHub Profile](https://github.com/mukundkhandelwal463))  
**Repository**: [CareerPilot on GitHub](https://github.com/mukundkhandelwal463/careerpilot)

---

<p align="center">
  <b>Built with ❤️ for candidate career acceleration.</b>
</p>

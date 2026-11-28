# CivicSnap AI: Smart Civic Issue Reporting and Tracking

**SmartX Technologies | Ignite Showcase Executive Command Center**  
**Geographical Focus:** Mysuru, Karnataka, India  
**Architecture:** Monolithic Streamlit Web Application backed by SQLite and Local Storage  
**Design Aesthetic:** Dark Slate Command Center (Linear / Vercel / Palantir inspired)

---

## 🎨 Executive Design System & UI Architecture

The interface has been upgraded to a production-grade **Dark Slate Command Center**:
- **Design Tokens & Palette:** Deep Obsidian Canvas (`#090D16`), Glass Cards (`#111827` + `rgba(17, 24, 39, 0.75)` with `backdrop-filter: blur(12px)`), Subtle 1px borders (`rgba(148, 163, 184, 0.14)` with hover highlight `rgba(56, 189, 248, 0.4)`).
- **Brand Accents:** Civic Electric Blue (`#0EA5E9`) with glow and AI Indigo Pulse (`#6366F1`) for autonomous triage states.
- **Semantic Status Badges:**
  - Critical / High Urgency: Text `#FCA5A5`, Bg `rgba(239, 68, 68, 0.15)`, Border `rgba(239, 68, 68, 0.3)`
  - In Progress / Dispatched: Text `#FCD34D`, Bg `rgba(245, 158, 11, 0.15)`, Border `rgba(245, 158, 11, 0.3)`
  - Resolved / Verified: Text `#6EE7B7`, Bg `rgba(16, 185, 129, 0.15)`, Border `rgba(16, 185, 129, 0.3)`
- **Typography:** **Inter** for UI copy & body; **JetBrains Mono** with `font-variant-numeric: tabular-nums` for ticket IDs, geolocation coordinates (`12.3308° N, 76.6272° E`), timestamps, and KPI figures.
- **Bento Grid Layout:** Sticky Command Header with pulsing live indicator (`@keyframes pulseAnimation`), 4-Column KPI Summary Strip, and a 12-Column Main Workspace Split Grid (scannable Civic Issue Cards on left, AI Triage & Inspection Panel on right).

---

## 📋 Task Breakdown Implementation Summary

| Task ID | Task Name | Status | Description & Impacted Files |
| :--- | :--- | :---: | :--- |
| **T-01** | Database Schema | ✅ Complete | SQLite DDL script in `database.py` creating `reports` and `audit_logs` tables. |
| **T-02** | DB Connection & Utils | ✅ Complete | Connection helper with busy retry handling and CRUD utilities in `database.py`. |
| **T-03** | Intake Form UI | ✅ Complete | Streamlit citizen reporting form in `app.py` with glassmorphic framing and real-time triage. |
| **T-04** | Intake Validation | ✅ Complete | Mandatory field checks, image disk persistence to `uploads/`, and error banners in `app.py`. |
| **T-05** | TF-IDF Engine | ✅ Complete | scikit-learn `TfidfVectorizer` and cosine similarity duplicate detector in `duplication.py`. |
| **T-06** | Duplicate Warning | ✅ Complete | Warning banner triggered when similarity $\ge 0.75$, with 1-click upvote recommendation. |
| **T-07** | Priority Scorer | ✅ Complete | Deterministic rule-based scoring (0-100) and plain-language badge explanations in `scoring.py`. |
| **T-08** | Reviewer Dashboard | ✅ Complete | Executive Triage Command queue with multi-parameter filtering (Category, Priority, Status, Area). |
| **T-09** | Status Lifecycle | ✅ Complete | Status transitions (`Open` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved`) with immutable audit logging. |
| **T-10** | Citizen Tracking | ✅ Complete | Real-time tracking view displaying ID, urgency badge, photo, coordinates, and timestamps in `app.py`. |
| **T-11** | Citizen Upvoting | ✅ Complete | Upvoting button incrementing counter, recalculating score deterministically, and logging audits. |
| **T-12** | Seed Dataset | ✅ Complete | 10 realistic Mysuru civic complaint test cases and sample images in `seed.py`. |
| **T-13** | Pytest Test Suite | ✅ Complete | 13 comprehensive unit/integration test cases in `test_app.py` (100% passing). |
| **T-14** | E2E Verification | ✅ Complete | Automated full demonstration script `verify_e2e.py` verifying $<60$s NFR. |

---

## 🚀 How to Run the Application

### 1. Launch the Streamlit Portal
```powershell
streamlit run app.py
```
Open your browser at `http://localhost:8501`.

### 2. Run the Automated Test Suite (Pytest)
```powershell
pytest -v
```

### 3. Run the End-to-End Demonstration Verification
```powershell
python verify_e2e.py
```

### 4. Re-seed Demo Dataset Anytime
```powershell
python seed.py
```
*(Also accessible via the sidebar quick action in the web UI).*

---

## 🎯 Core Features & Logic

### 1. Deterministic Priority Scoring Formula (`scoring.py`)
- **Category Base Weights:**
  - `Open Manhole`: 40 pts
  - `Blocked Drainage`: 30 pts
  - `Road Pothole`: 25 pts
  - `Broken Streetlight`: 20 pts
  - `Overflowing Garbage Bin`: 15 pts
- **Hazard Keyword Bonuses:**
  - `'Open Manhole'`: +25 pts
  - `'Accident Risk'`: +25 pts
  - `'Blocking Traffic'`: +20 pts
  - `'Main Road'`: +15 pts
  - `'Waterlogging'`: +15 pts
  - `'Deep Pothole'`: +15 pts
  - `'Overflowing'`: +10 pts
- **Community Upvote Multipliers:**
  - $0$ upvotes: $+0$
  - $1-2$ upvotes: $+5$
  - $3-5$ upvotes: $+10$
  - $6-10$ upvotes: $+15$
  - $>10$ upvotes: $+20$
- **Ceiling:** Score is strictly bounded between $0$ and $100$.
- **Urgency Levels:** High ($70-100$), Medium ($40-69$), Low ($0-39$).

### 2. TF-IDF Duplicate Detection (`duplication.py`)
- Filters active issues in the same locality and category.
- Applies scikit-learn TF-IDF n-gram vectorizer and cosine similarity.
- Classifications:
  - $< 0.50$: Low similarity
  - $0.50 - 0.74$: Possible similarity
  - $\ge 0.75$: Potential duplicate (triggers interactive warning banner with 1-click upvote action).

### 3. Status Lifecycle Workflow (`database.py`)
- Valid transitions: `Open` $\rightarrow$ `In Progress` $\rightarrow$ `Resolved`.
- Every transition updates the `updated_at` timestamp and appends an immutable record into the `audit_logs` table.
- Upvotes are automatically disabled once a ticket is marked `Resolved`.

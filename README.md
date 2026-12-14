# 🇵🇰 PakSahulat AI (Sarkari Kaam Asaan)

**PakSahulat AI** is a bilingual, multi-agent Retrieval-Augmented Generation (RAG) citizen assistant built to simplify Pakistani public service procedures across (**NADRA, HEC, PECA (2016 & 2025), DGIP Passport**, and **FIA** / **NCCIA**). Powered by **LangGraph**, **ChromaDB**, **Google Gemini**, **SQLite**, and **Streamlit**, it delivers grounded, citation-backed answers in **English**, **Urdu script (`اردو`)**, and **Roman Urdu** while preventing hallucinations through a self-correcting **Writer–Critic** reflection loop.

---

## 🖥️ Live Demo

![PakSahulat AI answering an English question about HEC degree attestation](screenshots/Screenshot%202026-11-27%20153452.jpg)

---

## 🏗️ Multi-Agent Architecture
```mermaid
flowchart TD
    U["Citizen Query: English / Urdu / Roman Urdu"] --> R["Node 1: Router and Query Rewriter"]
    R -->|"Category, Version, Query"| RET["Node 2: Metadata-Filtered ChromaDB Retriever"]
    RET -->|"Top-K Grounded Chunks"| W["Node 3: Memory-Aware Writer Agent"]
    W -->|"Cited Draft Answer"| C["Node 4: Critic Fact-Checker Agent"]
    C -->|"Needs revision, under 2 passes"| W
    C -->|"APPROVED or Max Passes"| M["Node 5: SQLite Short and Long-Term Memory"]
    M --> OUT["Streamlit Civic UI + Multi-Agent Trace"]
```

---

## 📊 Automated Evaluation Results (`data/eval_report.json`)

Evaluated across 5 end-to-end test scenarios covering temporal comparison (`PECA 2016 vs. 2025`), `NADRA`, `HEC`, bilingual `Roman Urdu`, and `Out-of-Scope` hallucination prevention:

| Test Case | Routing Accuracy | Retrieval Accuracy | Faithfulness | Answer Relevancy | Citations Included |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **TC-01 (PECA Comparison)** | PASS | PASS | 5/5 | 5/5 | YES |
| **TC-02 (NADRA FRC)** | PASS | PASS | 5/5 | 5/5 | YES |
| **TC-03 (HEC Attestation)** | PASS | PASS | 5/5 | 5/5 | YES |
| **TC-04 (Bilingual Roman Urdu)** | PASS | PASS | 5/5 | 5/5 | YES |
| **TC-05 (Out-of-Scope Guardrail)** | PASS | PASS | N/A *(Refusal)* | N/A *(Refusal)* | YES |

### Key Engineering Highlights

* **100% Routing & Retrieval Precision (5/5)**: Combined `$and` metadata filtering (`category` + `version`) ensures every query hits the exact department and legal version.
* **5/5 In-Scope Faithfulness & Grounded Citations**: Every in-scope response achieved maximum faithfulness and relevancy backed by `[Document Title, p.X]` citations and Critic verification.
* **Resilient Multi-Model Fallback Chain**: Automatically fails over across multiple Gemini Flash / Flash-Lite quota pools (`with_fallbacks`) to prevent live rate-limit interruptions.
* **Strict Out-of-Scope Guardrails**: Queries outside NADRA, HEC, and PECA are intercepted by the Router and politely declined in the user's exact script without hallucination.
### Citizen Experience & Persistence Features

* **Citizen Accounts & Demo Guest Mode**: Supports zero-friction Demo Guest sessions alongside salted SHA-256 SQLite user registration (`users` table) with automatic session chat restoration (`chat_history`) across logins.
* **Actionable Checklist Downloads**: Every assistant response includes a **Download Checklist (`.txt`)** button so citizens can save offline document checklists for NADRA, HEC, PECA, DGIP Passport, and FIA/NCCIA procedures.
* **Closed-Loop Response Feedback**: Integrated **👍 / 👎** rating buttons on every answer log `(session_id, question, answer, rating)` into the SQLite `feedback` table for ongoing quality auditing.
* **1-Click Bilingual Demo Prompts**: Pre-configured quick-launch buttons in English, Urdu script, and Roman Urdu for rapid testing across all five departments.

---

## 🚀 Setup & Run

**1. Clone the project**
```bash
git clone https://github.com/shahibadshah987-star/PakSahulat-AI.git
cd PakSahulat-AI
```

**2. Create and activate a virtual environment**
```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate     # macOS / Linux
```

**3. Install dependencies**
```bash
pip install -r requirements.txt
```

**4. Add your Gemini API key**

Create a file named `.env` in the project's main folder with this one line, replacing the placeholder with your own key from [Google AI Studio](https://aistudio.google.com/apikey):
```
GEMINI_API_KEY=your_key_here
```

**5. Build the vector database** (run from the project's main folder)
```bash
python src/build_vector_db.py
```
This reads the policy documents in `data/raw/` and creates the `chroma_db/` folder. Running it again rebuilds the database from scratch.

**6. Launch the app**
```bash
streamlit run app.py
```

---

## 🔮 Future Work

* **Expanding Automated Evaluation (`data/eval_report.json`)**: Adding dedicated benchmark test cases for **DGIP Passport** and **FIA/NCCIA** alongside the existing NADRA, HEC, and PECA 2016/2025 suite.
* **Administrative Feedback Analytics Dashboard**: Surfacing SQLite `feedback` (`👍` / `👎`) trends and common citizen queries inside an admin evaluation view.
# AI-Powered Student Finance Analyzer — Resume Guide

**Your stack:** Python · Streamlit · LLM APIs · document parsing · in-memory RAG · **no database**

This document is written for **resume and interview prep**, not enterprise architecture. Use it to describe what you built, why you chose this shape, and how to demo it in 60 seconds.

---

## One-line pitch (resume / LinkedIn)

> Built an AI student finance analyzer in Python and Streamlit that ingests bank statements (CSV/PDF/image), extracts transactions via OCR and parsing, visualizes spending, and answers natural-language questions using RAG and LLM-generated insights—deployable without a backend database.

---

## What to put on your resume

### Project title
**AI-Powered Student Finance Analyzer** | Python, Streamlit, OpenAI, RAG

### Bullet examples (pick 3–4, tune numbers after you deploy)

- Designed a **document intelligence pipeline** (CSV, PDF text extraction, optional image OCR) to normalize student transactions into a structured in-memory model for analytics and Q&A.
- Implemented **prompt-engineered LLM workflows** for spending summaries, budget alerts, and actionable savings tips with a **demo fallback** when no API key is configured.
- Built a lightweight **RAG layer** (TF-IDF retrieval over transaction context) so users can ask questions like *“How much did I spend on food last month?”* in a Streamlit chat UI.
- Delivered **interactive analytics** (category breakdown, monthly trends, top merchants) with Plotly inside a single-page Streamlit app—**session-state persistence, no SQL database**.
- Containerized deployment path via **Streamlit Community Cloud** (or local `streamlit run`) for a shareable portfolio demo.

### Skills to tag (ATS-friendly)
`Python` · `Streamlit` · `OpenAI API` · `Prompt Engineering` · `RAG` · `OCR` · `Pandas` · `Plotly` · `PDF Parsing` · `NLP` · `Data Visualization`

---

## Architecture (what you say in interviews)

```mermaid
flowchart LR
  subgraph ingest [Document Ingestion]
    CSV[CSV Upload]
    PDF[PDF - pdfplumber]
    IMG[Image - OCR optional]
  end

  subgraph core [Processing - No DB]
    Parse[Transaction Parser]
    State[(Streamlit Session State)]
    Analytics[Analytics Engine]
  end

  subgraph ai [AI Layer]
    RAG[RAG - TF-IDF Retrieval]
    LLM[LLM Insights + Chat]
  end

  CSV --> Parse
  PDF --> Parse
  IMG --> Parse
  Parse --> State
  State --> Analytics
  State --> RAG
  RAG --> LLM
  Analytics --> UI[Streamlit UI]
  LLM --> UI
```

**Why no database?** For a portfolio project, persistence adds DevOps noise (migrations, hosting, PII storage) without improving the story. You intentionally use:

| Concern | Your approach |
|--------|----------------|
| Data storage | `st.session_state` for the session |
| RAG index | In-memory TF-IDF matrix rebuilt per upload |
| Secrets | `.env` / Streamlit secrets (never committed) |
| Demo reliability | Sample CSV + rule-based insights if API key missing |

That is a **valid engineering tradeoff** for a resume demo—not a weakness. Say: *“I scoped out the database until product requirements need multi-user history and compliance.”*

---

## LLM / AI talking points (map to your code)

| Resume keyword | What you actually did |
|----------------|------------------------|
| **Document intelligence** | Upload CSV/PDF/image → extract text → regex/CSV parser → normalized `Transaction` records |
| **OCR pipeline** | Optional Tesseract path for receipt/statement images; graceful skip if not installed |
| **Prompt engineering** | Centralized prompts in `src/prompts.py` for insights, chat system context, and structured tone |
| **RAG** | Chunk transaction summaries → TF-IDF → retrieve top-k → inject into LLM (or show retrieved context in demo mode) |
| **Analytics** | Pandas aggregations + Plotly charts (category pie, monthly bar, spending KPIs) |
| **LLM engineering** | OpenAI-compatible client with temperature control, token limits, and fallback templates |

---

## 60-second demo script (recruiter screen share)

1. **Open app** → show clean Streamlit layout and sidebar metrics.
2. **Upload** `data/sample_statement.csv` → instant dashboard (proves pipeline without API key).
3. **Dashboard tab** → category chart, monthly trend, “burn rate” KPI.
4. **AI Insights tab** → click Generate (works with or without API key).
5. **Ask Advisor tab** → ask: *“What are my top three spending categories?”* → show RAG context + answer.
6. **Close** → mention Streamlit Cloud deploy link on resume.

---

## Interview Q&A (short answers)

**Q: Why Streamlit?**  
A: Fastest path to a polished, data-centric UI for a solo portfolio project; Python-native, easy to deploy, ideal for ML/AI demos.

**Q: How does RAG work here?**  
A: I embed short text chunks built from each transaction (date, merchant, category, amount), retrieve the top matches for the user question with TF-IDF cosine similarity, and pass them as context to the LLM system prompt.

**Q: What if the LLM hallucinates?**  
A: Grounding: answers are instructed to use only retrieved transaction lines; demo mode surfaces retrieved chunks so reviewers can verify faithfulness.

**Q: How would you productionize this?**  
A: Add auth, encrypted storage (Postgres or object store), async job queue for large PDFs, observability (latency, retrieval quality), and PII redaction before sending text to external APIs.

**Q: What was hardest?**  
A: Normalizing messy bank/PDF text into consistent rows—handled with flexible CSV schema detection and regex patterns, plus clear user feedback on parse failures.

---

## GitHub README checklist (before you share the link)

- [ ] GIF or screenshot of Dashboard + AI chat
- [ ] “Try without API key” section (sample CSV)
- [ ] Environment variables: `OPENAI_API_KEY` (optional)
- [ ] Deploy badge (Streamlit Cloud)
- [ ] Architecture diagram (copy from this doc)
- [ ] Explicit note: *student portfolio project, not financial advice*

---

## Deployment (Streamlit Community Cloud)

1. Push repo to GitHub (no secrets in repo).
2. [share.streamlit.io](https://share.streamlit.io) → New app → select `app.py`.
3. Add `OPENAI_API_KEY` in app **Secrets** (optional).
4. Put live URL on resume: `https://your-app.streamlit.app`

---

## Folder map (for “walk me through the repo”)

```
finance_advisor/
├── app.py                 # Streamlit UI (tabs: Upload, Dashboard, Insights, Advisor)
├── src/
│   ├── ocr.py             # PDF + image text extraction
│   ├── parser.py          # CSV/PDF → transactions
│   ├── analytics.py       # KPIs + Plotly figures
│   ├── rag.py             # TF-IDF retrieval
│   ├── llm.py             # OpenAI client + demo fallback
│   └── prompts.py         # Prompt templates
├── data/sample_statement.csv
├── RESUME_GUIDE.md        # This file
└── requirements.txt
```

---

## Optional next steps (only if you want more resume depth)

1. **Embeddings upgrade:** swap TF-IDF for `sentence-transformers` (mention in resume: “evolved retrieval from lexical to semantic”).
2. **LangSmith / logging:** trace one prompt chain for an MLOps bullet.
3. **pytest:** 5–10 tests on parser + RAG retrieval (quality signal for hiring managers).
4. **Dockerfile:** one-line deploy anywhere.

Stop when the demo is live and readable—**a deployed simple app beats an unfinished complex one.**

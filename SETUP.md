# Thirukural AI Chatbot — Setup Guide

> Read this once. Then read YOUR guide file (e.g., `YASH_GUIDE.md`). Then start coding.

---

## 1. Clone the Repo

```bash
git clone https://github.com/Yash-7788/thirukural-ai.git
cd thirukural-ai
```

---

## 2. Create Your Branch (do this FIRST, before any code)

```bash
# Use your exact branch name
git checkout -b backend/yash       # Yash
git checkout -b backend/daksh      # Daksh
git checkout -b backend/jatin      # Jatin
git checkout -b frontend/gayatri   # Gayatri
git checkout -b frontend/sharanya  # Sharanya
```

---

## 3. Backend Setup (Yash, Daksh, Jatin)

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate it
# Windows:
.venv\Scripts\activate
# Mac/Linux:
source .venv/bin/activate

# Install all dependencies
pip install -r requirements.txt

# Copy env file and fill in values (get keys from Daksh)
cp .env.example .env

# Run dev server
uvicorn app.main:app --reload --port 8000
```

**Python version required:** 3.11+

### Backend Dependencies (`requirements.txt`)
| Package | Purpose |
|---------|---------|
| `fastapi` | API framework |
| `uvicorn` | ASGI server |
| `supabase` | DB client |
| `pgvector` | Vector search |
| `slowapi` | Rate limiting |
| `google-generativeai` | Gemini LLM fallback |
| `langdetect` | Language detection |
| `scikit-learn` | Intent classifier |
| `httpx` | Async HTTP client |
| `pydantic` + `pydantic-settings` | Data validation + env |
| `sentence-transformers` | Embedding fallback |
| `python-multipart` | File upload (voice) |
| `pillow` | Image processing |
| `pytest` + `pytest-asyncio` | Testing |

---

## 4. Frontend Setup (Gayatri, Sharanya)

```bash
cd frontend

# Install all dependencies
npm install

# Copy env file
cp .env.local.example .env.local
# Fill in values — get Supabase keys from Daksh

# Run dev server
npm run dev
# Opens at http://localhost:3000
```

**Node version required:** 18+

### Frontend Dependencies (`package.json`)
| Package | Purpose |
|---------|---------|
| `next` 14 | React framework (App Router) |
| `zustand` | State management |
| `@supabase/supabase-js` | DB + Auth client |
| `next-intl` | i18n (Tamil/English toggle) |
| `lucide-react` | Icons |
| `tailwindcss` | Styling |

**Google Fonts used (auto-loaded in layout.tsx):**
- `Noto Sans Tamil` — body text, minimum 18px
- `Noto Serif Tamil` — Kural display, 22px mobile / 28px desktop

---

## 5. Who Owns What

| File / Directory | Owner | Do Not Touch If You Are |
|-----------------|-------|------------------------|
| `backend/app/main.py` | **Yash** | Daksh, Jatin, Gayatri, Sharanya |
| `backend/app/config.py` | **Yash** | Anyone else |
| `backend/app/models/` | **Yash** | Anyone else |
| `backend/app/routers/chat.py` | **Yash** | Anyone else |
| `backend/app/routers/user.py` | **Yash** | Anyone else |
| `backend/app/services/security.py` | **Yash** | Anyone else |
| `backend/app/services/intent.py` | **Yash** | Anyone else |
| `backend/app/services/prompt.py` | **Yash** | Anyone else |
| `backend/app/services/validator.py` | **Yash** | Anyone else |
| `backend/requirements.txt` | **Yash** | Anyone else |
| `backend/Dockerfile` | **Yash** | Anyone else |
| `backend/app/db/` | **Daksh** | Yash, Jatin |
| `backend/app/routers/kural.py` | **Daksh** | Yash, Jatin |
| `backend/app/routers/voice.py` | **Daksh** | Yash, Jatin |
| `backend/app/services/sarvam.py` | **Daksh** | Yash, Jatin |
| `backend/scripts/seed_db.py` | **Daksh** | Yash, Jatin |
| `backend/.env.example` | **Daksh** | Anyone else |
| `backend/app/services/rag.py` | **Jatin** | Yash, Daksh |
| `backend/app/services/llm.py` | **Jatin** | Yash, Daksh |
| `backend/app/services/tts_cache.py` | **Jatin** | Yash, Daksh |
| `backend/scripts/generate_embeddings.py` | **Jatin** | Yash, Daksh |
| `backend/tests/` | **Jatin** | Yash, Daksh |
| `integration/` | **Jatin** | Anyone else |
| `frontend/app/layout.tsx` | **Gayatri** | Sharanya |
| `frontend/app/page.tsx` | **Gayatri** | Sharanya |
| `frontend/app/globals.css` | **Gayatri** | Sharanya |
| `frontend/components/ChatInterface.tsx` | **Gayatri** | Sharanya |
| `frontend/components/KuralCard.tsx` | **Gayatri** | Sharanya |
| `frontend/lib/api.ts` | **Gayatri** | Sharanya |
| `frontend/lib/mock-api.ts` | **Gayatri** | Sharanya |
| `frontend/store/chat.ts` | **Gayatri** | Sharanya |
| `frontend/types/index.ts` | **Gayatri** | Sharanya |
| `frontend/package.json` + config files | **Gayatri** | Sharanya |
| `frontend/app/browse/` | **Sharanya** | Gayatri |
| `frontend/app/kural/` | **Sharanya** | Gayatri |
| `frontend/app/profile/` | **Sharanya** | Gayatri |
| `frontend/app/quiz/` | **Sharanya** | Gayatri |
| `frontend/components/VoiceInput.tsx` | **Sharanya** | Gayatri |
| `frontend/components/AudioPlayer.tsx` | **Sharanya** | Gayatri |
| `frontend/components/AdhikaramBrowser.tsx` | **Sharanya** | Gayatri |
| `frontend/lib/supabase.ts` | **Sharanya** | Gayatri |

---

## 6. Week 5 Merge Order

```
Day 1: Daksh PR → main  (no deps)
Day 1: Jatin PR → main  (no deps)
Day 2: Yash PR → main   (wires Daksh + Jatin)
Day 2: Gayatri PR → main
Day 3: Sharanya PR → main
Day 3: BACKEND_URL=https://your-app.onrender.com bash integration/check_integration.sh
```

---

## 7. Critical Keys Handoff

| Key | Managed by | Who needs it |
|-----|------------|-------------|
| Supabase URL + anon key | Daksh | Everyone |
| Supabase service role key | Daksh | Jatin (embeddings only) |
| Sarvam API key | Daksh | stays in Daksh's .env |
| Gemini API key | Daksh gets, Jatin uses | Jatin |
| Render backend URL | Daksh (after W3 deploy) | Gayatri |
| Vercel frontend URL | Gayatri (after W4 deploy) | Yash (CORS) |

> **Rule:** Keys are shared via WhatsApp/Signal — NEVER committed to git.

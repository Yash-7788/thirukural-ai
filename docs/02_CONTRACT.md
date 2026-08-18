# API Contract — Thirukural Chatbot
> **STATUS: FROZEN on Day 1. Both members sign off before coding starts.**  
> Neither member changes this without a joint decision. Version changes get a date stamp.

---

## Base URL

```
Development (Backend local):  http://localhost:8000
Development (Frontend mock):  "" (relative, intercepted by mock layer)
Production:                   https://thirukural-api.onrender.com
```

---

## Shared Types (canonical — also in `/shared/types.ts`)

```typescript
// One Kural record — what every endpoint returns for a Kural
export interface Kural {
  id: number;                    // 1 to 1330
  line1: string;                 // Tamil line 1
  line2: string;                 // Tamil line 2
  line1_roman: string;           // Romanized
  line2_roman: string;
  meaning_ta: string;            // Tamil meaning
  meaning_en: string;            // English meaning
  adhikaram: {
    id: number;
    name_ta: string;
    name_en: string;
  };
  paal: {
    id: number;
    name_ta: string;
    name_en: string;
  };
  iyal: {
    id: number;
    name_ta: string;
    name_en: string;
  };
  tags: string[];
}

// Chat request — what Frontend POSTs
export interface ChatRequest {
  message: string;               // User's raw message (any language, max 500 chars)
  session_id: string | null;     // null for new sessions
  user_id: string | null;        // null for guest
  input_type: "text" | "voice" | "image" | "kural_number";
}

// Chat response — what Backend returns
export interface ChatResponse {
  session_id: string;
  response_text: string;         // Tamil explanation
  kurals: Kural[];               // Top matched Kurals (0–5)
  audio_url: string | null;      // Sarvam TTS URL (null if not generated)
  language_detected: string;     // "ta" | "en" | "hi" etc.
  intent: ChatIntent;
  error: string | null;          // null on success
}

export type ChatIntent =
  | "kural_lookup"               // User asked for a specific Kural by number
  | "theme_search"               // User asked for Kurals about a topic
  | "explanation"                // User asked for explanation of a Kural
  | "quiz"                       // User wants a quiz question
  | "off_topic"                  // Rejected — not related to Thirukural
  | "greeting";

// Voice transcription response
export interface TranscribeResponse {
  transcript: string;
  language_detected: string;
  confidence: number;            // 0.0 to 1.0
  error: string | null;
}

// TTS synthesis response
export interface SynthesizeResponse {
  audio_url: string;             // Supabase Storage URL
  duration_seconds: number;
  error: string | null;
}

// Daily Kural
export interface DailyKuralResponse {
  date: string;                  // "YYYY-MM-DD"
  kural: Kural;
}

// Search results
export interface SearchResponse {
  results: Kural[];
  total: number;
  query: string;
}

// Auth — login/signup
export interface AuthResponse {
  user_id: string;
  email: string;
  access_token: string;
  error: string | null;
}

// User saved Kurals list
export interface SavedKuralsResponse {
  kurals: Kural[];
  total: number;
}
```

---

## Endpoints — Full Specification

### 1. `POST /api/chat`

Main chat endpoint. The heart of the app.

**Request:**
```json
{
  "message": "நட்பு பற்றி என்ன சொல்கிறார் வள்ளுவர்?",
  "session_id": null,
  "user_id": null,
  "input_type": "text"
}
```

**Success Response (200):**
```json
{
  "session_id": "sess_abc123",
  "response_text": "நட்பு என்பது வாழ்வின் அடிப்படை ஆகும். திருவள்ளுவர் நட்பு அதிகாரத்தில்...",
  "kurals": [
    {
      "id": 781,
      "line1": "நட்பிற்கு வீக்கம் மகிழ்ச்சி அவர்கண்",
      "line2": "துன்பத்திற்கு அஃதே மருந்து.",
      "line1_roman": "Natpirkku veekam makizchi avarkkan",
      "line2_roman": "Thunbaththirku akhthe marundhu.",
      "meaning_ta": "நட்பின் சிறப்பு என்னவென்றால்...",
      "meaning_en": "The excellence of friendship lies in...",
      "adhikaram": { "id": 79, "name_ta": "நட்பு", "name_en": "Friendship" },
      "paal": { "id": 2, "name_ta": "பொருட்பால்", "name_en": "Porutpal" },
      "iyal": { "id": 6, "name_ta": "அங்கவியல்", "name_en": "Angaviyal" },
      "tags": ["friendship", "joy", "sorrow"]
    }
  ],
  "audio_url": "https://storage.supabase.co/object/public/audio/resp_abc123.mp3",
  "language_detected": "ta",
  "intent": "theme_search",
  "error": null
}
```

**Error Response (400 — off topic or injection):**
```json
{
  "session_id": null,
  "response_text": "மன்னிக்கவும், நான் திருக்குறள் தொடர்பான கேள்விகளுக்கு மட்டுமே பதில் தர முடியும்.",
  "kurals": [],
  "audio_url": null,
  "language_detected": "en",
  "intent": "off_topic",
  "error": "off_topic"
}
```

**Error Response (500):**
```json
{
  "session_id": null,
  "response_text": "மன்னிக்கவும், இப்போது பதில் தர இயலவில்லை. மீண்டும் முயற்சிக்கவும்.",
  "kurals": [],
  "audio_url": null,
  "language_detected": "unknown",
  "intent": "explanation",
  "error": "llm_unavailable"
}
```

---

### 2. `GET /api/kural/{id}`

Direct Kural lookup by number.

**Request:** `GET /api/kural/1`

**Success Response (200):** Single `Kural` object (same shape as in `kurals[]` above)

**Error (404):**
```json
{ "error": "not_found", "message": "Kural 1331 does not exist. Valid range: 1–1330." }
```

---

### 3. `GET /api/adhikaram/{id}`

Get all 10 Kurals in an Adhikaram.

**Request:** `GET /api/adhikaram/79`

**Success Response (200):**
```json
{
  "adhikaram": { "id": 79, "name_ta": "நட்பு", "name_en": "Friendship" },
  "paal": { "id": 2, "name_ta": "பொருட்பால்", "name_en": "Porutpal" },
  "kurals": [ /* 10 Kural objects */ ]
}
```

---

### 4. `GET /api/search?q=...&limit=10&offset=0`

Keyword + semantic search.

**Request:** `GET /api/search?q=friendship&limit=5&offset=0`

**Success Response (200):** `SearchResponse` — `{ results: Kural[], total: number, query: string }`

---

### 5. `POST /api/voice/transcribe`

Sarvam STT — audio → text.

**Request:** `multipart/form-data` with field `audio` (WAV file, 16kHz)

**Success Response (200):** `TranscribeResponse`

---

### 6. `POST /api/voice/synthesize`

Sarvam TTS — text → audio URL.

**Request:**
```json
{ "text": "அன்பிற்கும் உண்டோ...", "speaker": "meera" }
```

**Success Response (200):** `SynthesizeResponse`

---

### 7. `GET /api/daily`

Today's Kural (deterministic by date).

**Success Response (200):** `DailyKuralResponse`

---

### 8. `POST /api/user/save/{kural_id}` *(Authenticated)*

Save a Kural to user's profile.

**Headers:** `Authorization: Bearer <jwt>`

**Success Response (200):** `{ "saved": true, "kural_id": 781 }`

---

### 9. `GET /api/user/saved` *(Authenticated)*

Get user's saved Kurals.

**Headers:** `Authorization: Bearer <jwt>`

**Success Response (200):** `SavedKuralsResponse`

---

## Error Code Reference

| Code | Meaning | Frontend should... |
|------|---------|-------------------|
| `off_topic` | Not a Thirukural question | Show Tamil rejection message |
| `injection_detected` | Prompt injection attempt | Show generic error, log |
| `llm_unavailable` | Ollama + Gemini both down | Show retry button |
| `not_found` | Kural ID out of range | Show "invalid number" UI |
| `parse_failed` | LLM returned malformed JSON | Show fallback Tamil message |
| `wrong_language` | LLM output wasn't Tamil | Retry once, then fallback |
| `audio_failed` | TTS failed | Show text-only, no audio |

---

## Rate Limits (Backend enforces, Frontend must handle gracefully)

| Endpoint | Limit |
|----------|-------|
| `/api/chat` | 20 req/min per IP |
| `/api/voice/transcribe` | 10 req/min per IP |
| `/api/search` | 30 req/min per IP |
| All others | 60 req/min per IP |

On `429 Too Many Requests`, Frontend shows: `"அதிகமான கோரிக்கைகள். ஒரு நிமிடம் காத்திருங்கள்."`

---

*Contract Version 1.0 | Agreed by both members before development start*

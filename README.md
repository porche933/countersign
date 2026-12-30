# CounterSign — one phone, two people, ASL ↔ English

**CounterSign** turns a single phone (or tablet, or laptop) at a pharmacy or clinic counter into a two-way ASL ↔ English board. A Deaf customer signs for up to 10 seconds; **Sign-Speak IRIS 5** (`iris.5.glance`) translates the clip into clear English text — large, high-contrast, and readable aloud. The staff member replies by typing or tapping one of eight pharmacy/clinic quick replies, shown back in large type (optionally rotated 180° for a phone lying flat between the two people).

- **Hackathon:** The IRIS 5 Hackathon — Build with Sign-Speak (December 2026)
- **Live prototype:** `https://porche933.github.io/countersign/` *(GitHub Pages — live once the repository is public and Pages is enabled)*
- **Code repository:** `https://github.com/porche933/countersign`
- **License:** MIT (see `LICENSE`)
- **Everything is new:** designed, built, and deployed December 29–31, 2026, specifically for this hackathon. No earlier project was reused.

---

## 1. The problem, and who it is for

For people whose first language is American Sign Language, a two-minute question at a counter can be the hardest part of the day — a pharmacy at 2 a.m., a clinic check-in, a front desk. There is often no interpreter on staff, and writing on paper fails for ASL-first signers: **ASL is not English on hands**.

CounterSign is built for the **Deaf customer at the counter**, on **one shared phone**, with **no account and no install**. The staff member does not need any training: they read the big English text, speak it if needed, and answer by typing or tapping a quick reply.

## 2. What it does

### Customer side (ASL)

| Feature | Detail |
|---|---|
| **Hold to sign** | Press and hold the red button while signing; release to translate. Hard stop at **10 seconds** with a visible progress bar and timer. Keyboard: hold `Space` or `Enter` on the button. |
| **Tap start / stop** | An alternative one-tap toggle for anyone who finds holding difficult (also usable with a screen reader). |
| **Upload a clip** | `<input type="file" accept="video/*">` takes a WebM / MP4 / MOV clip — no camera permission needed. Files over 100 MB are refused before upload. |
| **Try a sample** | Three one-tap examples (pharmacy pickup, medicine question, low-confidence example) so anyone can see the flow without a camera or an API key. These are **scripted demo results**, clearly labelled as samples. |
| **Result card** | Translation in large type (28–46 px, scalable), timed segments, a **confidence signal** shown as a bar and percentage, and a **Low confidence — try signing again** badge when `confidence < 0.4`. The note under the bar says plainly that it is a *relative* signal, not a calibrated probability. |
| **Read aloud** | Browser Web Speech API (`speechSynthesis`, `en-US`), auto-read toggle in the header, plus a manual **Read aloud** button. |
| **Errors** | Every failure (permission, network, 401 / 402 / 403 / 409 / 413 / 422 / 429 / 5xx, timeout, job `failed`) is mapped to a plain-language sentence with a **Try again** button that replays the last clip. |

### Staff side (English)

| Feature | Detail |
|---|---|
| **Quick replies (8)** | One-tap chips: *One moment please. · Do you have insurance? · What is your date of birth? · I'll check your prescription. · It will be $____. · Take one pill twice a day. · Please show your ID. · Is this for you?* Tapping a chip fills the box and shows it immediately (the price chip selects the `____` so the amount can be typed). |
| **Type a reply** | Text box + **Show to customer** (`Ctrl/⌘ + Enter`). Shown in the same large, high-contrast type. |
| **Read aloud** | Staff replies are spoken too when the Read aloud toggle is on. |
| **Counter mode 180°** | Header toggle (or `F`). Rotates the customer-facing reply text 180° so it reads upright from the other side of the counter. The staff controls stay unrotated. |

### Status & modes

- **`○ DEMO SAMPLE MODE · no API key`** — no key is saved. Nothing is uploaded; recorded clips stay on the device and are **not** analyzed; samples are scripted.
- **`● LIVE · Sign-Speak API · iris.5.glance`** — a publishable key (`s8k_pk_…`) is saved for this browser tab only.

The badge always carries words, not just colour. Every result card is tagged **`LIVE · IRIS 5 translation`** or **`SAMPLE · scripted, no API call`** (or **`SAMPLE · scripted, your clip was NOT analyzed`** when a clip was recorded in Demo mode).

## 3. Architecture (no server)

```
┌──────────────────────── Browser (static single page, GitHub Pages) ────────────────────────┐
│                                                                                            │
│  Customer side                                        Staff side                           │
│  ─────────────                                        ──────────                           │
│  MediaRecorder (≤10 s)  ─┐                            quick-reply chips (8) ─┐              │
│  file upload (webm/mp4) ─┤                            textarea + Show ───────┤              │
│                          ▼                                                   ▼              │
│                 Blob → base64 (FileReader)                          reply card (big type)   │
│                          │                                          ↻ 180° counter mode     │
│                          ▼                                                   │              │
│      POST https://api.sign-speak.com/v1/sign/translations                    ▼              │
│        Authorization: Bearer s8k_pk_…   Idempotency-Key: <uuid v4>     speechSynthesis       │
│        body: { model: "iris.5.glance", input: { data, mime_type },                           │
│                sign_language: "ase", language: "en",                                         │
│                response_format: "json", metadata: { app: "countersign" } }                   │
│                          │  → 202 { id: "slrtx_…", status: "queued" }                       │
│                          ▼                                                                   │
│      GET /v1/sign/translations/{id}  every 1.2 s, up to 90 s                                 │
│        queued → in_progress → completed | failed | canceled                                  │
│        completed → { text, confidence, segments[{start,end,text}] }                          │
│                          │                                                                   │
│                          ▼                                                                   │
│              Result card (big text · segments · confidence bar · Read aloud)                 │
│                                                                                              │
│  Storage: sessionStorage only (settings + key, cleared when the tab closes).                 │
│  No backend · no database · no cookies · no analytics · no external CDN.                     │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

- **Why static:** nothing to run or pay for, the judges just open a link, and the publishable key can be used directly from the browser because Sign-Speak allows CORS from any site.
- **Single file:** `index.html` contains all markup, CSS, and JavaScript. There are no external `<script src>`, stylesheet, font, or CDN requests.

## 4. Sign-Speak API integration

Base URL: `https://api.sign-speak.com/v1`

| Step | Call | Notes |
|---|---|---|
| 1. Create job | `POST /v1/sign/translations` | Headers: `Authorization: Bearer <s8k_pk_…>`, `Content-Type: application/json`, `Idempotency-Key: <UUID v4>`. Body below. Expects **202** with `{ id, object: "sign.translation", status: "queued" }`. |
| 2. Poll | `GET /v1/sign/translations/{id}` | Every **1.2 s**, up to **90 s**. `queued` → `in_progress` → `completed` / `failed` / `canceled`. |
| 3. Render | — | `text` (large type), `segments[{start,end,text}]` (timed list), `confidence` (bar + percentage; `< 0.4` shows the low-confidence badge). |
| Cancel | `POST /v1/sign/translations/{id}/cancel` | Fired (best-effort) when the user presses **Cancel** during polling. |

Request body sent by the app:

```json
{
  "model": "iris.5.glance",
  "input": { "data": "<base64 of the clip, no data: prefix>", "mime_type": "video/webm" },
  "sign_language": "ase",
  "language": "en",
  "response_format": "json",
  "metadata": { "app": "countersign" }
}
```

- **Inline input:** the clip is sent as base64 in `input.data` with `input.mime_type` (`video/webm` or `video/mp4`, codec parameters stripped; `video/quicktime` etc. normalised to `video/mp4`). Nothing is uploaded as a file, so no `file_id` is needed and no file record is left behind.
- **Model picker:** `iris.5.glance` (default, balanced), `iris.5.view`, `iris.5.glimpse` (fastest), `iris.5.gaze` (long clips).
- **Language:** `ase` → `en` (the only pair currently supported by the API).
- **Idempotency:** every job gets a fresh UUID v4 (`crypto.randomUUID()`, with a `getRandomValues` fallback) so a retried POST cannot double-charge credits.
- **Error mapping** (in `describeApiError` / `describeFailedJob`, unit-tested):
  - `401 invalid_api_key` → check the publishable key or clear it for Demo Sample Mode
  - `402 insufficient_credits` → out of credits; switch to Demo Sample Mode
  - `403 wrong_key_type` → use a publishable key (`s8k_pk_`)
  - `409` → clip not ready, try again
  - `413` → clip too large (10 s max)
  - `422 unsupported_media / unsupported_language` → format or language message
  - `429 rate_limited / quota_exceeded` → wait / limit message
  - `5xx` → server problem; network failure → connection message
  - job `failed` → "could not translate this clip… try a shorter, clearer clip"
- **TTS:** Web Speech API (`speechSynthesis`) is used for Read aloud; no extra API call. (Sign-Speak's `POST /v1/audio/speech` is a possible future fallback and is not wired in this MVP.)

## 5. Security & privacy

- **No hardcoded API key.** The source contains no key value. The key prefix strings (`s8k_pk_`, `s8k_sk_`, …) appear only in validation text.
- **Runtime input only.** The user pastes a **publishable** key (`s8k_pk_…`) into the settings panel. It is stored in **`sessionStorage`** only — never `localStorage`, never a cookie, never the URL — and it is cleared when the tab closes. **Forget key** removes it immediately.
- **Key-type guard.** `validateKeyForBrowser()` refuses anything that is not a publishable key and returns a specific warning for `s8k_sk_` (secret), `s8k_admin_` (admin) and `s8k_cs_` (one-time realtime client secret): secret keys must never be pasted into a browser.
- **Demo Sample Mode without a key.** With no key saved, no network request is made at all; recorded clips stay in the browser and are labelled as *not analyzed*.
- **Data minimisation.** Clips are sent inline to Sign-Speak and never saved by CounterSign. There is no account, no server, no database, no analytics, no cookie. The page footer says so in plain words.
- **CORS:** Sign-Speak publishable keys are designed for browser use and allow requests from any site; the key is quota-capped on the Sign-Speak side (recommended: a per-key quota so a shared key cannot drain the account).
- **Recommended deployment practice:** create a dedicated publishable key for the demo with a time/usage quota, and keep the secret key (`s8k_sk_`) and admin key offline.

## 6. Accessibility (WCAG-minded)

- **High contrast dark theme** — foreground/background pairs are ≥ 4.5:1 (body text, muted text, buttons, badges, error box); the primary accent is 13:1 on the background. Verified numerically in `test_smoke.py`.
- **Large type** — translation/reply text is 28–46 px (`clamp(1.75rem, 5.5vw, 2.9rem)`) and bolder than the chrome. A **Text size** button cycles 100% / 118% / 136% (rem-based scaling for the whole UI).
- **44 px+ touch targets** — all buttons, chips (56 px), inputs and selects are at least 48 px tall; the record button is 72 px.
- **Keyboard** — hold `Space`/`Enter` on the record button; `Tab` order is logical; `Ctrl/⌘ + Enter` shows a staff reply; `F` toggles counter mode; `Escape` closes settings; visible 4 px focus ring via `:focus-visible`.
- **Screen readers** — `aria-live="polite"` status line, dedicated visually-hidden announcement region for translations and staff replies, `role="alert"` error box, labelled inputs, `aria-pressed` toggles, `aria-expanded` settings button, progress bar with `aria-valuenow`.
- **No colour-only cues** — badges and tags carry `○ DEMO` / `● LIVE` / `SAMPLE` / `LIVE` / `⚠` words and symbols.
- **Reduced motion** — `prefers-reduced-motion: reduce` disables the recording pulse animation and smooth scrolling.
- **Language** — `<html lang="en">`; speech uses `en-US`.
- **Camera blocked → file upload** — every camera failure path points to **Upload a clip**, and the sample buttons work with no camera at all.

## 7. Run locally

No build step. Any static file server works:

```bash
cd iris5_countersign
python3 -m http.server 8080
# open http://localhost:8080
```

> Camera access (`getUserMedia`) requires a secure context: `http://localhost` or HTTPS (GitHub Pages is HTTPS). Opening the file via `file://` still works with **Upload a clip** and **Try a sample**.

1. Open the page — it starts in **Demo Sample Mode** (`○ DEMO SAMPLE MODE · no API key`).
2. Tap **Sample 1** to see the full result card, confidence bar, segments, and Read aloud.
3. Tap **⚙ API key & model**, paste a **publishable** key (`s8k_pk_…`), **Save key for this tab** → badge turns **`● LIVE · Sign-Speak API · iris.5.glance`**.
4. Hold **Hold to sign** and sign for up to 10 seconds (or **Upload a clip**), and wait for the polled result.
5. On the staff side, tap a quick reply or type and press **Show to customer**; toggle **↻ Counter 180°** to flip the customer-facing text.

## 8. Deploy to GitHub Pages

```bash
# create a new public repository, then from the iris5_countersign folder:
git init
git add index.html README.md SUBMISSION_DRAFT_EN.md LICENSE test_smoke.py
git commit -m "CounterSign — IRIS 5 Hackathon MVP"
git branch -M main
git remote add origin https://github.com/porche933/countersign.git
git push -u origin main
```

Then on GitHub: **Settings → Pages → Build and deployment → Source: Deploy from a branch → Branch: `main` / `/ (root)` → Save**. The app is live at `https://porche933.github.io/countersign/` within a minute or two. No environment variables, no secrets, no build pipeline.

> Reminder: never commit an API key. The app is designed so that none is needed in the repository.

## 9. Tests

```bash
pip install esprima quickjs   # test-only dependencies
python3 test_smoke.py
```

`test_smoke.py` (no network, no browser) checks:

1. **JS syntax** — extracts both inline scripts from `index.html` and parses them with `esprima` (ES2017).
2. **HTML structure** — required element IDs, `<html lang="en">`, viewport meta, single `<h1>`, exactly **8** quick-reply chips matching `QUICK_REPLIES`, 3 sample buttons, every `<button>` typed and labelled, labels bound to inputs, `aria-live` regions, **no external scripts/stylesheets/CDNs**, no `localStorage` use, no hardcoded key pattern, no secret-looking token.
3. **CSS** — 44 px+ target rules, `:focus-visible`, `prefers-reduced-motion`, `rotate(180deg)` counter flip, and a **WCAG contrast calculation** for the theme's colour pairs (≥ 4.5:1).
4. **API payload & helper unit tests** — loads the core script in **QuickJS** and verifies: payload shape (`model`, `input.data` without `data:` prefix, `input.mime_type`, `sign_language: "ase"`, `language: "en"`, `response_format: "json"`, `metadata.app: "countersign"`), unknown-model fallback, header builder (`Bearer`, `Content-Type`, `Idempotency-Key`), URL builders, MIME normalisation, key validation (publishable vs `s8k_sk_` / `s8k_admin_` / `s8k_cs_`), error mapping for 401/402/403/409/413/422/429/5xx/network/job-failed, confidence thresholds and formatting, UUID v4 idempotency key, recorder MIME candidate order, 10 s / 1.2 s / 90 s constants.
5. **Docs** — `README.md` and `SUBMISSION_DRAFT_EN.md` exist, every form answer block is ≤ 1,000 characters, and the demo script ends within 3:00.

## 10. Honest limitations

- **No ASL signer on the team.** CounterSign was built without Deaf co-design or usability testing. The 30% "Deaf community impact" criterion is the biggest gap: the next step is a usability test with Deaf pharmacy customers and pharmacists, using the Sign-Speak feedback endpoint to rate or correct recognised segments.
- **No bundled ASL sample videos.** This build ships no pre-recorded ASL clips: *Try a sample* shows **scripted example translations** (clearly labelled), and judges can test live translation with **Upload a clip** (any ASL WebM/MP4) or their camera. (Clips could later be generated with Sign-Speak's avatar endpoint `POST /v1/sign/generations` and committed under `clips/`.)
- **REST clips only, not realtime.** Live WebRTC (`POST /v1/realtime/calls`) needs a server to issue one-time client secrets, which a static GitHub Pages site cannot do safely. A 10-second clip typically takes a few seconds to tens of seconds to translate.
- **Accuracy depends on the signer.** IRIS 5 (`iris.5.glance`) is strongest on short, clear, conversational signing in good light with the face and upper body centred. Personal sign names, long utterances, dark rooms, small frames and background noise are weaker — so CounterSign keeps every turn to 10 seconds and tells the user to try again on low confidence. The confidence value is a relative signal, not a probability.
- **Browser support varies for recording.** MediaRecorder output differs by browser (`video/webm` on Chrome/Firefox/Edge, `video/mp4` on Safari is common); the app detects a supported MIME type and falls back to **Upload a clip** whenever the camera or recorder is unavailable. Camera requires HTTPS or localhost.
- **Voice depends on the browser.** Read aloud uses the device's built-in Web Speech voices; if the browser has none, the button reports that voice is unavailable.
- **Not a medical device / no medical advice.** The eight quick replies are convenience templates; the staff member remains responsible for what is communicated.
- **Single language pair, one turn at a time.** No KSL, no conversation log, no accounts. Sign-Speak currently supports `ase` → `en` only.
- **Quota care during judging.** The publishable key is quota-capped so judges can try the demo without exhausting the account; if credits or limits run out, every screen falls back to Demo Sample Mode with a clear message.

## 11. Product feedback (draft — to be confirmed after live testing)

- **Ease of use: 4 / 5** — creating a translation is one POST + one polling loop; the 202 + `status` model and `Idempotency-Key` are easy to reason about, and `segments` + `confidence` come back in one compact object.
- **Worked well:** inline base64 input removes the upload round-trip; CORS-open publishable keys make a serverless browser demo possible; clear, machine-readable error codes (`invalid_api_key`, `insufficient_credits`, `quota_exceeded`, `unsupported_media`) map cleanly to user-facing messages.
- **Could improve:** documentation examples for the exact error-body shape; guidance on a browser-safe publishable key flow for realtime (today it needs a server to mint `s8k_cs_` secrets); recommended clip size/bitrate for inline base64; a sample ASL clip pack for hackathon builders to test without recording their own.

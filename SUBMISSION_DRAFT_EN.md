# CounterSign — IRIS 5 Hackathon Submission Draft (English)

> Fill in the five placeholders before submitting: `<LIVE_URL>`, `<REPO_URL>`, `<VIDEO_URL>`, `<YOUR_NAME>`, `<YOUR_EMAIL>`.
> Every form answer below is a single paragraph and is at most **1,000 characters** (checked by `test_smoke.py`).

## Submission form fields

### Your name
<!-- field: name | limit: none -->
`<YOUR_NAME>`

### Email
<!-- field: email | limit: none -->
`<YOUR_EMAIL>`

### Team name (optional)
<!-- field: team | limit: none -->
Solo entry — CounterSign

### Project name
<!-- field: project_name | limit: none -->
CounterSign

### Short description
<!-- field: short_description | limit: 1000 -->
CounterSign turns one phone into a two-way ASL counter. A Deaf customer signs for up to 10 seconds; Sign-Speak IRIS 5 translates it into clear English, shown in large high-contrast text and read aloud. The pharmacist replies by typing or with one-tap quick replies.

### What problem does it solve, and who is it for?
<!-- field: problem | limit: 1000 -->
For people whose first language is American Sign Language, a two-minute question at a counter can be the hardest part of the day — a pharmacy at 2 a.m., a clinic check-in, a front desk. There is often no interpreter on staff, and writing on paper fails for ASL-first signers: ASL is not English on hands. CounterSign is built for the Deaf customer at the counter, on one shared phone, with no account and no install. The customer signs a short message; IRIS 5 turns it into English the staff can read — and hear — aloud. The staff replies by typing or tapping a quick reply, shown back in large type. The goal is simple: finish a two-minute question without booking an interpreter.

### Which parts are new?
<!-- field: new_parts | limit: 1000 -->
All of it is new. CounterSign was designed, built, and deployed between December 29 and December 31, 2026, specifically for the IRIS 5 Hackathon. It does not build on any earlier project. The design, the interface, the recording flow, the API integration, the staff quick replies, the 180° counter mode, and the accessibility work were all created for this submission. The only third-party technology used is the Sign-Speak API (IRIS 5) and the browser's built-in MediaRecorder and Web Speech APIs.

### How is Sign-Speak's technology integrated?
<!-- field: integration | limit: 1000 -->
The browser records a clip of up to 10 seconds with MediaRecorder (or takes an uploaded video) and sends it inline as base64 to POST /v1/sign/translations with model iris.5.glance, sign_language ase, language en, response_format json, and a UUID Idempotency-Key. The app polls GET /v1/sign/translations/{id} every 1.2 seconds (up to 90 s) until completed, then renders text and timed segments in large type; confidence is shown as a relative signal with a low-confidence warning. Read aloud uses the browser speech API. A quota-capped publishable key (s8k_pk_) is entered at runtime and kept in sessionStorage only; no secret key ships to the client. Demo Sample Mode works with no key.

### Technical verification
<!-- field: verification | limit: 1000 -->
Public repository: <REPO_URL> (MIT license). Hosted demo: <LIVE_URL>. The repository contains the entire single-file app (index.html), an English README with architecture, API payload, security and accessibility notes, and a smoke test (test_smoke.py) that verifies JS syntax, HTML structure, WCAG contrast, and API payload helpers. No build step: open the live URL, try a sample in Demo Sample Mode, then paste a publishable key (s8k_pk_) to translate a recorded or uploaded ASL clip live.

### Code repository link (optional)
<!-- field: repo_url | limit: none -->
<REPO_URL>

### Working prototype URL
<!-- field: prototype_url | limit: none -->
<LIVE_URL>

### Demo video URL (≤ 3 minutes, public or unlisted)
<!-- field: video_url | limit: none -->
<VIDEO_URL>

### Product feedback — what worked well
<!-- field: feedback_well | limit: 1000 -->
Ease of use: 4 / 5. The REST flow is simple and predictable: one POST returns 202 with a job id, and polling GET /v1/sign/translations/{id} returns status plus text, segments and confidence in one object. Inline base64 input removes a separate file-upload step, Idempotency-Key makes retries safe, CORS-open publishable keys make a serverless browser app possible, and the error codes (invalid_api_key, insufficient_credits, quota_exceeded, unsupported_media) map cleanly to plain-language messages for users.

### Product feedback — what could be improved
<!-- field: feedback_improve | limit: 1000 -->
The docs could show the exact error-response body shape and give recommended clip size and bitrate for inline base64 input. Realtime (WebRTC) needs a server to mint one-time client secrets (s8k_cs_), so a pure static site cannot use it — a browser-safe publishable-key path for realtime would help. A small sample ASL clip pack for hackathon builders would make it easy to test without recording.

### Product feedback — ease of use (1–5)
<!-- field: feedback_rating | limit: none -->
4 / 5

---

## 3-minute demo video script (target 2:58, hard stop 3:00)

> Recording: screen capture of the live app (phone-sized window or phone mirroring) + simple title captions. English narration. No copyrighted music — silent or a self-made tone. Burned-in captions recommended. Do not claim statistics that are not sourced.

| Timecode | On screen | Narration (English) | Caption |
|---|---|---|---|
| 0:00–0:12 | A dim pharmacy counter still (or generated background). A phone is set down on the counter. | "It's 2 a.m. The pharmacy is open. The interpreter is not." | `2:04 AM — no ASL interpreter on staff` |
| 0:12–0:30 | Two or three text cards. | "For an ASL-first signer, a two-minute question at a counter can be the hardest part of the day. A pharmacy. A clinic. A front desk. There is no interpreter on staff, and writing on paper fails: ASL is not English on hands." | `ASL is a language — not English on hands.` |
| 0:30–0:42 | App title: **CounterSign**, header badge `○ DEMO SAMPLE MODE · no API key`. | "CounterSign turns one phone into a two-way ASL counter. Built for the Sign-Speak IRIS 5 Hackathon." | `CounterSign · one phone · two people · no install` |
| 0:42–1:15 | Customer side. Tap **Sample 1**, or hold **Hold to sign** and sign: "Hi, I'm here to pick up my prescription. I'm allergic to penicillin." Progress bar runs; status shows *IRIS 5 is translating (iris.5.glance)*; the big result card appears with `LIVE · IRIS 5 translation` and timed segments. | "I hold to sign — up to ten seconds. Release, and IRIS 5 turns my ASL into clear English in seconds, with each sentence timed." | `IRIS 5 · POST /v1/sign/translations · iris.5.glance · Idempotency-Key` |
| 1:15–1:28 | Tap **🔊 Read aloud**. The confidence bar and percentage are visible. | "I tap Read aloud — and the pharmacist hears it, in English. The confidence signal warns me when to try again." | `Read aloud → speech · confidence is a relative signal` |
| 1:28–1:55 | Staff side. Tap the chip **One moment please.**, then type "Your insurance covers it. It will be twelve dollars." and press **Show to customer**. Toggle **↻ Counter 180°** so the reply text flips to face the customer. | "The pharmacist taps a quick reply, or types back. The customer reads it big and clear — and with Counter mode, the phone flips the message 180 degrees to face them across the counter." | `Staff side: 8 pharmacy/clinic quick replies · Show · Counter 180°` |
| 1:55–2:20 | Architecture diagram (browser → POST /v1/sign/translations → poll GET /v1/sign/translations/{id} → text · segments · confidence → speech). Settings panel showing the publishable-key field. | "Under the hood: a static page records a short clip, sends it inline to Sign-Speak's sign translations endpoint with the IRIS 5 glance model, and polls the job. Requests are idempotent, every error is explained in plain words, and only a quota-capped publishable key is kept — in sessionStorage, never hardcoded." | `Static web app · GitHub Pages · publishable key (s8k_pk_) · no server` |
| 2:20–2:40 | Accessibility view: **Text size** A → A++ , high-contrast colours, keyboard focus ring, `aria-live` announcement, and Demo Sample Mode with no key. | "Big type. High contrast. One-thumb controls. Keyboard and screen-reader support. No colour-only cues. Without a key, Demo Sample Mode still shows the whole flow — clearly labelled as a sample." | `Accessibility-first · Demo Sample Mode without a key` |
| 2:40–2:52 | One honest limitation line + next step. | "IRIS 5 is strongest on short, clear signing, so CounterSign keeps every turn short. Next: test with Deaf pharmacy customers, add sample sign clips and live signing mode." | `Next: Deaf user testing · avatar sample clips · realtime WebRTC` |
| 2:52–3:00 | End card. | "Sign once — and the counter answers back." | `Try it: <LIVE_URL> · Code: <REPO_URL> · #IRIS5Hackathon` |

**Total running time: 3:00 (180 s).** Keep the final cut at or under 3:00 — trim pauses if needed.

### Recording checklist

- [ ] Phone-sized browser window (e.g., 390×844) for the live translation shot; desktop width for the architecture shot.
- [ ] Use a real recorded or uploaded ASL clip for the live shot (or mark the moment clearly as the scripted Sample if you use Sample 1).
- [ ] Never show a secret key on screen — the key field is `type="password"` and clears after saving.
- [ ] Verify the caption text is readable at 1080p.
- [ ] Upload to YouTube as **Unlisted** (or Vimeo), and confirm the link opens in a private window.

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
CounterSign smoke test — NO browser, NO network.

Verifies the static deliverable before publishing / submitting:
  1. Files present + JS syntax of every inline <script> (esprima, ES2017)
  2. HTML structure, IDs, buttons, labels, ARIA live regions
  3. CSS: 44px+ targets, focus ring, reduced motion, 180° counter flip, WCAG contrast
  4. Security: no hardcoded key, no localStorage usage, no external CDN / unexpected hosts
  5. Core helper unit tests executed in QuickJS
     (API payload, headers, URL builders, key validation, error mapping, confidence, UUID…)
  6. Docs: README sections, submission field lengths (≤1000 chars), demo script timing (≤3:00)

Run:  python3 test_smoke.py
Requires: esprima, quickjs  (pip install esprima quickjs)
"""

import json
import re
import sys
import traceback
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INDEX = ROOT / "index.html"
README = ROOT / "README.md"
SUBMISSION = ROOT / "SUBMISSION_DRAFT_EN.md"

PASSED = []
FAILED = []


def check(name):
    """Decorator: run a check function and record pass/fail."""
    def deco(fn):
        try:
            fn()
            PASSED.append(name)
            print(f"  PASS  {name}")
        except Exception as exc:  # noqa: BLE001
            FAILED.append((name, str(exc)))
            print(f"  FAIL  {name}: {exc}")
            if "--trace" in sys.argv:
                traceback.print_exc()
        return fn
    return deco


def assert_true(cond, msg="assertion failed"):
    if not cond:
        raise AssertionError(msg)


def assert_eq(actual, expected, msg=""):
    if actual != expected:
        raise AssertionError(f"{msg} expected {expected!r}, got {actual!r}")


# --------------------------------------------------------------------------
# HTML parser (stdlib)
# --------------------------------------------------------------------------
VOID = {"meta", "link", "input", "br", "img", "hr", "source", "area", "base",
        "col", "embed", "param", "track", "wbr"}


class DocParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []            # (tag, id or None)
        self.tags = []             # (tag, attrs dict)
        self.ids = {}              # id -> (tag, attrs)
        self.id_text = {}          # id -> inner text
        self.buttons = []          # {text, attrs}
        self.labels = []           # attrs dicts
        self.scripts = []          # {attrs, text}
        self.inline_handlers = []  # (tag, attr)
        self._button = None
        self._script = None

    def handle_starttag(self, tag, attrs):
        d = {k: (v if v is not None else "") for k, v in attrs}
        self.tags.append((tag, d))
        if "id" in d:
            self.ids[d["id"]] = (tag, d)
        for k in d:
            if k.lower().startswith("on"):
                self.inline_handlers.append((tag, k))
        if tag == "script":
            self._script = {"attrs": d, "text": ""}
        if tag == "button":
            self._button = {"text": "", "attrs": d}
        if tag == "label":
            self.labels.append(d)
        if tag not in VOID:
            self.stack.append((tag, d.get("id")))

    def handle_startendtag(self, tag, attrs):
        d = {k: (v if v is not None else "") for k, v in attrs}
        self.tags.append((tag, d))
        if "id" in d:
            self.ids[d["id"]] = (tag, d)

    def handle_endtag(self, tag):
        if tag == "script" and self._script is not None:
            self.scripts.append(self._script)
            self._script = None
        if tag == "button" and self._button is not None:
            self.buttons.append(self._button)
            self._button = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                self.stack = self.stack[:i]
                break

    def handle_data(self, data):
        if self._script is not None:
            self._script["text"] += data
            return
        if self._button is not None:
            self._button["text"] += data
        for tag, ident in self.stack:
            if ident:
                self.id_text[ident] = self.id_text.get(ident, "") + data


def load_all():
    html = INDEX.read_text(encoding="utf-8")
    parser = DocParser()
    parser.feed(html)
    parser.close()
    css_match = re.search(r"<style[^>]*>(.*?)</style>", html, re.S)
    css = css_match.group(1) if css_match else ""
    core = next((s["text"] for s in parser.scripts if s["attrs"].get("id") == "cs-core"), "")
    app = next((s["text"] for s in parser.scripts if s["attrs"].get("id") == "cs-app"), "")
    return html, parser, css, core, app


HTML, P, CSS, CORE_JS, APP_JS = load_all() if INDEX.exists() else ("", None, "", "", "")


# --------------------------------------------------------------------------
# QuickJS context with the core script loaded
# --------------------------------------------------------------------------
def make_ctx():
    import quickjs  # noqa: WPS433 (imported lazily for a clear error message)
    ctx = quickjs.Context()
    ctx.eval("var window = this;")
    ctx.eval(CORE_JS)
    return ctx


CTX = None
try:
    if CORE_JS:
        CTX = make_ctx()
except Exception as exc:  # noqa: BLE001
    print(f"WARN: QuickJS could not load core: {exc}")


def js(expr):
    """Evaluate a JS expression and return a Python value (JSON round-trip)."""
    raw = CTX.eval("JSON.stringify(" + expr + ")")
    return json.loads(raw)


def js_raw(expr):
    return CTX.eval(expr)


# --------------------------------------------------------------------------
# 1. Files & JS syntax
# --------------------------------------------------------------------------
print("\n[1] Files & JavaScript syntax")


@check("index.html, README.md, SUBMISSION_DRAFT_EN.md, test_smoke.py, LICENSE exist")
def _():
    for f in (INDEX, README, SUBMISSION, ROOT / "test_smoke.py", ROOT / "LICENSE"):
        assert_true(f.exists() and f.stat().st_size > 0, f"missing or empty: {f.name}")


@check("two inline scripts: cs-core and cs-app, no external script src")
def _():
    assert_true(P is not None, "HTML not parsed")
    assert_eq(len(P.scripts), 2, "script count")
    assert_eq(P.scripts[0]["attrs"].get("id"), "cs-core", "first script id")
    assert_eq(P.scripts[1]["attrs"].get("id"), "cs-app", "second script id")
    for s in P.scripts:
        assert_true("src" not in s["attrs"], "external script src found")


@check("every inline script parses with esprima (ES2017)")
def _():
    import esprima
    for s in P.scripts:
        try:
            esprima.parseScript(s["text"])
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"{s['attrs'].get('id')}: {exc}")


# --------------------------------------------------------------------------
# 2. HTML structure
# --------------------------------------------------------------------------
print("\n[2] HTML structure & accessibility markup")

REQUIRED_IDS = [
    "modeBadge", "counterModeBtn", "ttsToggleBtn", "textSizeBtn", "settingsBtn", "settingsPanel",
    "apiKeyInput", "saveKeyBtn", "forgetKeyBtn", "modelSelect", "keyStatus",
    "customerPanel", "livePreview", "clipPreview", "cardPlaceholder",
    "recordBtn", "recordLabel", "recordProgress", "recordFill", "recordTime",
    "tapRecordBtn", "fileInput", "cancelBtn", "customerStatus",
    "errorBox", "errorText", "retryBtn",
    "translationCard", "resultSourceTag", "resultModelTag", "translationText",
    "confidenceWrap", "confidenceValue", "confidenceFill", "lowConfidenceBadge",
    "segmentList", "readTranslationBtn", "clearTranslationBtn",
    "staffPanel", "counterHint", "quickReplies", "staffInput",
    "showReplyBtn", "readReplyBtn", "clearReplyBtn", "staffStatus",
    "replyCard", "replyFlipTag", "replyText", "srAnnounce", "sampleLabel",
]


@check("html lang=en, viewport meta, title, single h1")
def _():
    html_tags = [d for t, d in P.tags if t == "html"]
    assert_true(html_tags and html_tags[0].get("lang") == "en", "<html lang='en'>")
    metas = [d for t, d in P.tags if t == "meta"]
    viewport = [m for m in metas if m.get("name") == "viewport"]
    assert_true(viewport and "width=device-width" in viewport[0].get("content", ""), "viewport meta")
    title = re.search(r"<title>(.*?)</title>", HTML, re.S)
    assert_true(title and "CounterSign" in title.group(1), "title contains CounterSign")
    assert_eq(sum(1 for t, _ in P.tags if t == "h1"), 1, "h1 count")


@check("all required element IDs exist")
def _():
    missing = [i for i in REQUIRED_IDS if i not in P.ids]
    assert_true(not missing, f"missing ids: {missing}")


@check("every $('id') / getElementById('id') reference exists in HTML")
def _():
    refs = set(re.findall(r"\$\('([A-Za-z0-9_]+)'\)", APP_JS))
    refs |= set(re.findall(r"getElementById\('([A-Za-z0-9_]+)'\)", APP_JS))
    assert_true(len(refs) > 30, f"too few DOM refs found ({len(refs)})")
    missing = sorted(r for r in refs if r not in P.ids)
    assert_true(not missing, f"DOM refs without element: {missing}")


@check("exactly 8 quick-reply chips matching core QUICK_REPLIES")
def _():
    chips = [b for b in P.buttons if "chip" in (b["attrs"].get("class") or "").split()]
    assert_eq(len(chips), 8, "chip count")
    chip_texts = [re.sub(r"\s+", " ", c["text"]).strip() for c in chips]
    expected = js("window.CounterSign.QUICK_REPLIES")
    assert_eq(chip_texts, expected, "chip texts")
    assert_true(all(len(t) >= 10 for t in chip_texts), "chip labels non-trivial")


@check("3 sample buttons (data-sample 0..2)")
def _():
    vals = sorted((b["attrs"].get("data-sample") for b in P.buttons
                   if "data-sample" in b["attrs"]), key=lambda x: int(x))
    assert_eq(vals, ["0", "1", "2"], "sample button indices")


@check("every <button> has type=button and an accessible name")
def _():
    for b in P.buttons:
        assert_eq(b["attrs"].get("type"), "button", f"button type for {b['text'][:30]!r}")
        name = (b["attrs"].get("aria-label") or "") + " " + b["text"]
        assert_true(len(name.strip()) > 0, "button without accessible name")


@check("inputs/textarea/select are labelled")
def _():
    label_for = {l.get("for") for l in P.labels if l.get("for")}
    for ident in ("apiKeyInput", "staffInput", "modelSelect", "fileInput"):
        tag, attrs = P.ids[ident]
        has_label = ident in label_for or bool(attrs.get("aria-label"))
        assert_true(has_label, f"{ident} has no label")
    api_tag, api_attrs = P.ids["apiKeyInput"]
    assert_eq(api_attrs.get("type"), "password", "API key input should be password type")


@check("ARIA live regions and toggle attributes present")
def _():
    live = [i for i, (t, a) in P.ids.items() if "aria-live" in a]
    assert_true(len(live) >= 4, f"aria-live count {len(live)}")
    for ident in ("customerStatus", "srAnnounce", "translationCard", "replyCard"):
        assert_true("aria-live" in P.ids[ident][1], f"{ident} should have aria-live")
    for ident in ("counterModeBtn", "ttsToggleBtn", "recordBtn"):
        assert_true("aria-pressed" in P.ids[ident][1], f"{ident} aria-pressed")
    assert_eq(P.ids["settingsBtn"][1].get("aria-expanded"), "false", "settingsBtn aria-expanded")
    assert_eq(P.ids["settingsBtn"][1].get("aria-controls"), "settingsPanel", "settingsBtn aria-controls")
    assert_eq(P.ids["recordProgress"][1].get("role"), "progressbar", "recordProgress role")
    assert_true("aria-valuenow" in P.ids["recordProgress"][1], "progressbar aria-valuenow")
    assert_eq(P.ids["errorBox"][1].get("role"), "alert", "errorBox role")


@check("no inline event-handler attributes (on*=)")
def _():
    assert_true(not P.inline_handlers, f"inline handlers: {P.inline_handlers}")


# --------------------------------------------------------------------------
# 3. CSS: targets, focus, motion, flip, contrast
# --------------------------------------------------------------------------
print("\n[3] CSS: accessibility & contrast")


@check("44px+ touch target rules (button/.btn 48x44, .chip 56)")
def _():
    btn_rule = re.search(r"button,\s*\.btn\s*\{([^}]*)\}", CSS, re.S)
    assert_true(btn_rule, "button, .btn rule missing")
    body = btn_rule.group(1)
    mh = re.search(r"min-height:\s*(\d+)px", body)
    mw = re.search(r"min-width:\s*(\d+)px", body)
    assert_true(mh and int(mh.group(1)) >= 44, "button min-height >= 44")
    assert_true(mw and int(mw.group(1)) >= 44, "button min-width >= 44")
    chip_rule = re.search(r"\.chip\s*\{([^}]*)\}", CSS, re.S)
    assert_true(chip_rule, ".chip rule missing")
    chip_mh = re.search(r"min-height:\s*(\d+)px", chip_rule.group(1))
    assert_true(chip_mh and int(chip_mh.group(1)) >= 44, "chip min-height >= 44")
    rec_rule = re.search(r"\.btn-record\s*\{([^}]*)\}", CSS, re.S)
    rec_mh = re.search(r"min-height:\s*(\d+)px", rec_rule.group(1))
    assert_true(rec_mh and int(rec_mh.group(1)) >= 48, "record button min-height >= 48")


@check("focus-visible, reduced motion, [hidden], 180° flip present")
def _():
    assert_true(":focus-visible" in CSS, ":focus-visible")
    assert_true("prefers-reduced-motion" in CSS, "prefers-reduced-motion")
    assert_true(re.search(r"\[hidden\]\s*\{\s*display:\s*none", CSS), "[hidden] rule")
    assert_true("rotate(180deg)" in CSS, "rotate(180deg)")
    assert_true(".flipped" in CSS, ".flipped class")


@check("big result text >= 28px (1.75rem) and text-size scaling exists")
def _():
    big = re.search(r"\.big-text\s*\{([^}]*)\}", CSS, re.S)
    assert_true(big, ".big-text rule missing")
    fs = re.search(r"font-size:\s*clamp\(([\d.]+)rem", big.group(1))
    assert_true(fs and float(fs.group(1)) >= 1.75, "big-text min font-size >= 1.75rem (28px)")
    assert_true('data-textsize="large"' in CSS and 'data-textsize="xlarge"' in CSS, "text size modes")


def lumen(hex_color):
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c):
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a, b):
    la, lb = lumen(a), lumen(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


@check("WCAG contrast >= 4.5:1 for theme colour pairs")
def _():
    vars_ = dict(re.findall(r"--([a-z0-9-]+):\s*(#[0-9a-fA-F]{6})", CSS))
    needed = ["bg", "panel", "panel-2", "text", "muted", "accent", "accent-ink",
              "record", "record-ink", "demo-bg", "demo-ink", "live-bg", "live-ink",
              "error-bg", "error-ink", "focus"]
    missing = [n for n in needed if n not in vars_]
    assert_true(not missing, f"missing CSS vars: {missing}")
    pairs = [
        ("text", "bg"), ("text", "panel"), ("muted", "panel"), ("muted", "panel-2"),
        ("accent", "bg"), ("accent-ink", "accent"), ("record-ink", "record"),
        ("demo-ink", "demo-bg"), ("live-ink", "live-bg"), ("error-ink", "error-bg"),
        ("focus", "bg"), ("text", "panel-2"),
    ]
    for fg, bg in pairs:
        ratio = contrast(vars_[fg], vars_[bg])
        assert_true(ratio >= 4.5, f"{fg} on {bg} = {ratio:.2f}:1 (< 4.5)")


# --------------------------------------------------------------------------
# 4. Security
# --------------------------------------------------------------------------
print("\n[4] Security & privacy checks")

SECRET_LIKE = re.compile(r"s8k_(?:pk|sk|admin|cs)_[A-Za-z0-9_\-]{8,}")


@check("no hardcoded key or secret-like token in any deliverable")
def _():
    for path in (INDEX, README, SUBMISSION):
        text = path.read_text(encoding="utf-8")
        m = SECRET_LIKE.search(text)
        if m is not None:
            raise AssertionError(f"secret-like token in {path.name}: {m.group(0)[:12]}…")
        assert_true("SIGN_SPEAK_API_KEY" not in text, f"SIGN_SPEAK_API_KEY reference in {path.name}")


@check("no external scripts, stylesheets, fonts, images or @import")
def _():
    for tag, attrs in P.tags:
        for attr in ("src", "href"):
            val = attrs.get(attr, "")
            if tag in ("script", "link", "img", "iframe", "video", "audio", "source"):
                assert_true(not re.match(r"(https?:)?//", val), f"external {tag} {attr}={val}")
    assert_true("@import" not in CSS, "@import in CSS")
    assert_true("url(http" not in CSS.replace(" ", ""), "url(http…) in CSS")


@check("JS only talks to https://api.sign-speak.com (no other network hosts)")
def _():
    for name, src in (("core", CORE_JS), ("app", APP_JS)):
        for url in re.findall(r"https?://[^\s'\"`)]+", src):
            assert_true(url.startswith("https://api.sign-speak.com/"),
                        f"{name} references unexpected host: {url}")
    assert_true("fetch('http" not in APP_JS and 'fetch("http' not in APP_JS, "literal fetch URL")
    assert_true("XMLHttpRequest" not in APP_JS, "XHR usage")


@check("no localStorage usage in scripts; sessionStorage only")
def _():
    assert_true(re.search(r"localStorage\s*[.\[]", APP_JS) is None, "localStorage API used in app")
    assert_true(re.search(r"localStorage\s*[.\[]", CORE_JS) is None, "localStorage API used in core")
    assert_true("window.sessionStorage" in APP_JS, "sessionStorage should be used")
    assert_true("document.cookie" not in APP_JS, "cookie usage")


@check("app script only calls CS.* helpers that exist in the core export")
def _():
    exported = set(js("Object.keys(window.CounterSign)"))
    used = set(re.findall(r"\bCS\.([A-Za-z0-9_]+)", APP_JS))
    missing = sorted(x for x in used if x not in exported)
    assert_true(not missing, f"CS.* not exported: {missing}")
    assert_true(len(used) >= 15, f"expected many CS.* helpers, got {len(used)}")


@check("no direct job-status / endpoint literals in app (uses builders)")
def _():
    assert_true("CS.buildTranslationsEndpoint()" in APP_JS, "POST endpoint builder used")
    assert_true("CS.buildTranslationUrl(" in APP_JS, "GET url builder used")
    assert_true("CS.buildCancelUrl(" in APP_JS, "cancel url builder used")
    assert_true("Idempotency-Key" not in APP_JS, "Idempotency-Key built in core only")


@check("key validation refuses secret/admin/client-secret keys (code path present)")
def _():
    assert_true("CS.validateKeyForBrowser(" in APP_JS, "app calls validateKeyForBrowser")
    res = js("window.CounterSign.validateKeyForBrowser('s8k_sk_example123456')")
    assert_true(res["ok"] is False and "secret" in res["message"].lower(), "secret refused")
    res2 = js("window.CounterSign.validateKeyForBrowser('s8k_admin_example123456')")
    assert_true(res2["ok"] is False and "admin" in res2["message"].lower(), "admin refused")
    res3 = js("window.CounterSign.validateKeyForBrowser('s8k_cs_example123456')")
    assert_true(res3["ok"] is False and "client secret" in res3["message"].lower(), "client secret refused")
    res4 = js("window.CounterSign.validateKeyForBrowser('s8k_pk_example123456')")
    assert_true(res4["ok"] is True, "publishable accepted")


# --------------------------------------------------------------------------
# 5. Core helper unit tests (QuickJS)
# --------------------------------------------------------------------------
print("\n[5] Core helpers & API payload unit tests (QuickJS)")


@check("constants: 10 s clip, 1.2 s poll, 90 s max, 0.4 threshold, default model")
def _():
    assert_eq(js("window.CounterSign.MAX_CLIP_MS"), 10000, "MAX_CLIP_MS")
    assert_eq(js("window.CounterSign.POLL_INTERVAL_MS"), 1200, "POLL_INTERVAL_MS")
    assert_eq(js("window.CounterSign.MAX_POLL_MS"), 90000, "MAX_POLL_MS")
    assert_eq(js("window.CounterSign.LOW_CONFIDENCE_THRESHOLD"), 0.4, "threshold")
    assert_eq(js("window.CounterSign.DEFAULT_MODEL"), "iris.5.glance", "default model")
    assert_eq(js("window.CounterSign.API_BASE"), "https://api.sign-speak.com/v1", "API base")


@check("models list includes all four IRIS 5 models; isKnownModel works")
def _():
    ids = js("window.CounterSign.MODELS.map(function(m){return m.id;})")
    for mid in ("iris.5.glance", "iris.5.view", "iris.5.glimpse", "iris.5.gaze"):
        assert_true(mid in ids, f"model {mid} missing")
    assert_true(js("window.CounterSign.isKnownModel('iris.5.gaze')") is True, "known model")
    assert_true(js("window.CounterSign.isKnownModel('slr.4.md')") is False, "old model rejected")


@check("SAMPLES: 3 scripted samples, valid segments, sample 3 is low confidence")
def _():
    samples = js("window.CounterSign.SAMPLES")
    assert_eq(len(samples), 3, "sample count")
    for s in samples:
        assert_true(s["text"].strip(), "sample text")
        assert_true(len(s["segments"]) >= 1, "sample segments")
        assert_true(isinstance(s["confidence"], (int, float)), "sample confidence numeric")
        for seg in s["segments"]:
            assert_true(seg["end"] > seg["start"] >= 0, "segment times")
            assert_true(seg["text"].strip(), "segment text")
    assert_true(samples[2]["confidence"] < 0.4, "sample 3 below threshold")
    assert_true(samples[0]["confidence"] >= 0.4 and samples[1]["confidence"] >= 0.4, "samples 1-2 above")


@check("key kind / publishable prefix rules")
def _():
    assert_true(js("window.CounterSign.keyKind('s8k_pk_abc123')") == "publishable", "pk kind")
    assert_true(js("window.CounterSign.keyKind('s8k_sk_abc123')") == "secret", "sk kind")
    assert_true(js("window.CounterSign.keyKind('s8k_admin_abc123')") == "admin", "admin kind")
    assert_true(js("window.CounterSign.keyKind('s8k_cs_abc123')") == "client_secret", "cs kind")
    assert_true(js("window.CounterSign.keyKind('')") == "empty", "empty kind")
    assert_true(js("window.CounterSign.keyKind('abc')") == "unknown", "unknown kind")
    assert_true(js("window.CounterSign.isPublishableKey('s8k_pk_abcdefgh')") is True, "valid pk")
    assert_true(js("window.CounterSign.isPublishableKey('  s8k_pk_abcdefgh  ')") is True, "trimmed pk")
    assert_true(js("window.CounterSign.isPublishableKey('s8k_pk_ab')") is False, "too short pk")
    assert_true(js("window.CounterSign.isPublishableKey('s8k_sk_abcdefgh')") is False, "sk not pk")
    assert_true(js("window.CounterSign.isPublishableKey('s8k_pk_abc defgh')") is False, "space rejected")
    assert_true(js("window.CounterSign.isPublishableKey('')") is False, "empty not pk")
    res = js("window.CounterSign.validateKeyForBrowser('')")
    assert_true(res["ok"] is False, "empty key not ok")


@check("normalizeMimeType: strips codecs, maps quicktime/mov to mp4, uses filename fallback")
def _():
    assert_eq(js("window.CounterSign.normalizeMimeType('video/webm;codecs=vp9', 'clip.webm')"), "video/webm")
    assert_eq(js("window.CounterSign.normalizeMimeType('video/mp4;codecs=h264', 'clip.mp4')"), "video/mp4")
    assert_eq(js("window.CounterSign.normalizeMimeType('video/quicktime', 'clip.mov')"), "video/mp4")
    assert_eq(js("window.CounterSign.normalizeMimeType('', 'sample.webm')"), "video/webm")
    assert_eq(js("window.CounterSign.normalizeMimeType('', 'sample.mov')"), "video/mp4")
    assert_eq(js("window.CounterSign.normalizeMimeType('', '')"), "video/webm")
    assert_eq(js("window.CounterSign.normalizeMimeType('application/octet-stream', 'x.mp4')"), "video/mp4")


@check("isLikelyVideoFile / isClipTooLarge")
def _():
    assert_true(js("window.CounterSign.isLikelyVideoFile('a.webm', '')") is True, "webm ext")
    assert_true(js("window.CounterSign.isLikelyVideoFile('a.mp4', '')") is True, "mp4 ext")
    assert_true(js("window.CounterSign.isLikelyVideoFile('a', 'video/mp4')") is True, "video mime")
    assert_true(js("window.CounterSign.isLikelyVideoFile('notes.txt', 'text/plain')") is False, "txt false")
    assert_true(js("window.CounterSign.isClipTooLarge(101 * 1024 * 1024)") is True, ">100MB true")
    assert_true(js("window.CounterSign.isClipTooLarge(50 * 1024 * 1024)") is False, "<100MB false")
    assert_true(js("window.CounterSign.isClipTooLarge(null)") is False, "null false")


@check("stripDataUrl removes data: prefix only when present")
def _():
    assert_eq(js("window.CounterSign.stripDataUrl('data:video/webm;base64,QUJD')"), "QUJD")
    assert_eq(js("window.CounterSign.stripDataUrl('QUJD')"), "QUJD")
    assert_eq(js("window.CounterSign.stripDataUrl('')"), "")


@check("endpoint & URL builders")
def _():
    assert_eq(js("window.CounterSign.buildTranslationsEndpoint()"),
              "https://api.sign-speak.com/v1/sign/translations")
    assert_eq(js("window.CounterSign.buildTranslationUrl('slrtx_123')"),
              "https://api.sign-speak.com/v1/sign/translations/slrtx_123")
    assert_eq(js("window.CounterSign.buildCancelUrl('slrtx_123')"),
              "https://api.sign-speak.com/v1/sign/translations/slrtx_123/cancel")
    weird = js("window.CounterSign.buildTranslationUrl('a b/c')")
    assert_true("a%20b%2Fc" in weird, f"encoded id expected, got {weird}")


@check("headers: Bearer key, JSON content-type, Idempotency-Key")
def _():
    h = js("window.CounterSign.buildTranslationHeaders('s8k_pk_abcdefgh', '11111111-2222-4333-8444-555555555555')")
    assert_eq(h["Authorization"], "Bearer s8k_pk_abcdefgh")
    assert_eq(h["Content-Type"], "application/json")
    assert_eq(h["Idempotency-Key"], "11111111-2222-4333-8444-555555555555")


@check("translation payload: exact schema, inline base64 without data: prefix, ase→en, glance")
def _():
    p = js("window.CounterSign.buildTranslationPayload({base64:'data:video/webm;codecs=vp9;base64,QUJDRA==', mimeType:'video/webm;codecs=vp9', model:'iris.5.glance'})")
    assert_eq(set(p.keys()), {"model", "input", "sign_language", "language", "response_format", "metadata"},
              "top-level keys")
    assert_eq(p["model"], "iris.5.glance")
    assert_eq(p["input"], {"data": "QUJDRA==", "mime_type": "video/webm"})
    assert_eq(p["sign_language"], "ase")
    assert_eq(p["language"], "en")
    assert_eq(p["response_format"], "json")
    assert_eq(p["metadata"], {"app": "countersign"})
    assert_true("data:" not in p["input"]["data"], "data prefix must be stripped")


@check("payload: unknown model falls back to iris.5.glance; chosen model kept")
def _():
    p = js("window.CounterSign.buildTranslationPayload({base64:'QUJD', mimeType:'video/mp4', model:'slr.4.md'})")
    assert_eq(p["model"], "iris.5.glance", "fallback model")
    p2 = js("window.CounterSign.buildTranslationPayload({base64:'QUJD', mimeType:'video/mp4', model:'iris.5.gaze'})")
    assert_eq(p2["model"], "iris.5.gaze", "kept model")
    assert_eq(p2["input"]["mime_type"], "video/mp4", "mime")


@check("describeApiError: every documented status/code maps to plain language")
def _():
    cases = [
        (0, "{}", ["reach", "internet"]),
        (401, '{"error":{"code":"invalid_api_key","message":"bad key"}}', ["401", "invalid_api_key", "key"]),
        (402, '{"error":{"code":"insufficient_credits"}}', ["402", "insufficient_credits", "credits"]),
        (403, '{"error":{"code":"wrong_key_type"}}', ["403", "wrong_key_type", "publishable"]),
        (409, '{"error":{"code":"file_not_ready"}}', ["409", "ready"]),
        (413, "{}", ["413", "large"]),
        (422, '{"error":{"code":"unsupported_media"}}', ["422", "unsupported_media", "WebM"]),
        (422, '{"error":{"code":"unsupported_language"}}', ["422", "unsupported_language", "ASL"]),
        (422, "{}", ["422"]),
        (429, '{"error":{"code":"rate_limited"}}', ["429", "rate_limited", "Wait"]),
        (429, '{"error":{"code":"quota_exceeded"}}', ["429", "quota_exceeded", "limit"]),
        (500, "{}", ["500"]),
        (503, "{}", ["503"]),
    ]
    for status, body, needles in cases:
        msg = js_raw(f"window.CounterSign.describeApiError({status}, {body})")
        assert_true(isinstance(msg, str) and len(msg) > 20, f"empty message for {status}")
        assert_true(len(msg) < 500, f"message too long for {status}: {len(msg)}")
        low = msg.lower()
        for n in needles:
            assert_true(n.lower() in low, f"status {status}: missing {n!r} in {msg!r}")
    # detail appended only when short
    short = js_raw("window.CounterSign.describeApiError(401, {error:{code:'invalid_api_key', message:'Token expired'}})")
    assert_true("Token expired" in short, "short detail appended")
    long_detail = "x" * 300
    msg_long = js_raw(f"window.CounterSign.describeApiError(422, {{message:'{long_detail}'}})")
    assert_true(len(msg_long) < 400, "long detail not dumped")


@check("describeFailedJob returns a helpful message with optional code")
def _():
    m = js_raw("window.CounterSign.describeFailedJob({status:'failed', error:{code:'processing_error', message:'blurry'}})")
    assert_true("failed" in m.lower() and "processing_error" in m, f"got {m!r}")
    assert_true("blurry" in m, "detail included")
    m2 = js_raw("window.CounterSign.describeFailedJob(null)")
    assert_true("failed" in m2.lower(), "empty body still explains")


@check("confidence helpers: threshold, formatting, clamping")
def _():
    assert_true(js("window.CounterSign.isLowConfidence(0.39)") is True, "0.39 low")
    assert_true(js("window.CounterSign.isLowConfidence(0.4)") is False, "0.4 not low")
    assert_true(js("window.CounterSign.isLowConfidence(0.41)") is False, "0.41 not low")
    assert_true(js("window.CounterSign.isLowConfidence(null)") is False, "null not low")
    assert_true(js("window.CounterSign.isLowConfidence('0.1')") is False, "string not low")
    assert_eq(js("window.CounterSign.formatConfidence(0.87)"), "87%")
    assert_eq(js("window.CounterSign.formatConfidence(0)"), "0%")
    assert_eq(js("window.CounterSign.formatConfidence(1)"), "100%")
    assert_eq(js("window.CounterSign.formatConfidence(1.5)"), "100%")
    assert_eq(js("window.CounterSign.formatConfidence(-1)"), "0%")
    assert_eq(js("window.CounterSign.formatConfidence(null)"), "—")
    assert_eq(js("window.CounterSign.formatConfidence('abc')"), "—")


@check("formatSegmentTime / sourceTag")
def _():
    assert_eq(js("window.CounterSign.formatSegmentTime(0, 2.4)"), "0.0–2.4 s")
    assert_eq(js("window.CounterSign.formatSegmentTime(2.4, 4.45)"), "2.4–4.5 s")
    assert_true("LIVE" in js("window.CounterSign.sourceTag(true)"), "live tag")
    assert_true("SAMPLE" in js("window.CounterSign.sourceTag(false)"), "sample tag")


@check("pickRecorderMime honours browser support order")
def _():
    assert_eq(js("window.CounterSign.pickRecorderMime(function(t){return t==='video/mp4';})"), "video/mp4")
    assert_eq(js("window.CounterSign.pickRecorderMime(function(t){return t==='video/webm';})"), "video/webm")
    assert_eq(js("window.CounterSign.pickRecorderMime(function(t){return t==='video/webm;codecs=vp8';})"),
              "video/webm;codecs=vp8")
    assert_eq(js("window.CounterSign.pickRecorderMime(function(t){return false;})"), "")
    assert_eq(js("window.CounterSign.pickRecorderMime(null)"), "")


@check("makeIdempotencyKey: uses randomUUID, validates as UUID v4 on fallback paths")
def _():
    uuid_re = r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$"
    fixed = js("window.CounterSign.makeIdempotencyKey({randomUUID:function(){return '11111111-2222-4333-8444-555555555555';}})")
    assert_eq(fixed, "11111111-2222-4333-8444-555555555555")
    k1 = js("(function(){return window.CounterSign.makeIdempotencyKey({getRandomValues:function(a){for(var j=0;j<a.length;j++){a[j]=(j*7+3)&255;}return a;}});})()")
    assert_true(re.match(uuid_re, k1) is not None, f"fallback uuid invalid: {k1}")
    k2 = js("window.CounterSign.makeIdempotencyKey(null)")
    assert_true(re.match(uuid_re, k2) is not None, f"math-random uuid invalid: {k2}")
    k3 = js("window.CounterSign.makeIdempotencyKey(null)")
    assert_true(k2 != k3, "two generated keys should differ")


# --------------------------------------------------------------------------
# 6. Docs
# --------------------------------------------------------------------------
print("\n[6] README & submission draft")

README_TEXT = README.read_text(encoding="utf-8") if README.exists() else ""
SUB_TEXT = SUBMISSION.read_text(encoding="utf-8") if SUBMISSION.exists() else ""


@check("README has required sections, endpoints, security & accessibility notes")
def _():
    for needle in ("Architecture", "Sign-Speak API integration", "Security & privacy",
                   "Accessibility", "Run locally", "Deploy to GitHub Pages",
                   "Honest limitations", "Tests",
                   "/v1/sign/translations", "iris.5.glance", "sessionStorage",
                   "s8k_pk_", "Idempotency-Key", "MIT", "Everything is new"):
        assert_true(needle.lower() in README_TEXT.lower(), f"README missing {needle!r}")


@check("SUBMISSION_DRAFT_EN.md: every 1000-char field is filled and <= 1000 chars")
def _():
    lines = SUB_TEXT.splitlines()
    fields = {}
    i = 0
    while i < len(lines):
        m = re.search(r"<!--\s*field:\s*([a-z_]+)\s*\|\s*limit:\s*(\d+|none)\s*-->", lines[i])
        if m:
            name, limit = m.group(1), m.group(2)
            j = i + 1
            while j < len(lines) and not lines[j].strip():
                j += 1
            answer = lines[j].strip() if j < len(lines) else ""
            fields[name] = (answer, limit)
            i = j + 1
        else:
            i += 1
    required_1000 = ["short_description", "problem", "new_parts", "integration",
                     "verification", "feedback_well", "feedback_improve"]
    for name in required_1000:
        assert_true(name in fields, f"field {name} missing")
        answer, limit = fields[name]
        assert_eq(limit, "1000", f"limit for {name}")
        assert_true(50 < len(answer) <= 1000, f"{name}: length {len(answer)} (must be ≤1000 and >50)")
        assert_true("\n" not in answer, f"{name} answer spans lines")
    for name in ("prototype_url", "repo_url", "video_url", "project_name", "feedback_rating"):
        assert_true(name in fields and fields[name][0], f"field {name} missing")
    assert_eq(fields["project_name"][0], "CounterSign", "project name")
    assert_true("/" in fields["feedback_rating"][0], "rating like 4 / 5")


@check("demo script timecodes: starts 0:00, contiguous, ends <= 3:00 (180 s), >= 8 rows")
def _():
    rows = []
    for line in SUB_TEXT.splitlines():
        m = re.match(r"^\|\s*(\d+):(\d{2})[–-](\d+):(\d{2})\s*\|", line)
        if m:
            a = int(m.group(1)) * 60 + int(m.group(2))
            b = int(m.group(3)) * 60 + int(m.group(4))
            rows.append((a, b, line))
    assert_true(len(rows) >= 8, f"demo rows: {len(rows)}")
    assert_eq(rows[0][0], 0, "script starts at 0:00")
    for (_, prev_end, _), (start, end, line) in zip(rows, rows[1:]):
        assert_eq(start, prev_end, f"non-contiguous timecode near: {line[:60]}")
    assert_true(rows[-1][1] <= 180, f"script ends at {rows[-1][1]} s (> 180)")
    for a, b, line in rows:
        assert_true(b > a, f"invalid timecode row: {line[:60]}")


@check("docs mention Demo Sample Mode and honest limitations (no fabricated statistics)")
def _():
    assert_true("Demo Sample Mode" in README_TEXT, "README should describe Demo Sample Mode")
    assert_true("scripted" in README_TEXT.lower(), "README should say samples are scripted")
    assert_true("No ASL signer" in README_TEXT, "README should state the ASL-signer limitation")
    for text in (README_TEXT, SUB_TEXT):
        assert_true("90%" not in text and "95%" not in text, "avoid unsourced statistics")
    # Submission integration paragraph must name the actual endpoint + model
    assert_true("/v1/sign/translations" in SUB_TEXT and "iris.5.glance" in SUB_TEXT, "integration facts")


# --------------------------------------------------------------------------
# Summary
# --------------------------------------------------------------------------
print("\n" + "=" * 62)
print(f"Checks passed: {len(PASSED)}   failed: {len(FAILED)}")
if FAILED:
    print("\nFAILED CHECKS:")
    for name, msg in FAILED:
        print(f"  - {name}: {msg}")
    sys.exit(1)
print("ALL CHECKS PASSED")
sys.exit(0)

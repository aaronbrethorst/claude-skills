#!/usr/bin/env python3
"""Build each run's project, screenshot it, extract rendered text, scan, and grade.

Usage: capture_and_grade.py <iteration-dir>
"""
import json, os, re, shutil, socket, subprocess, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(sys.argv[1]).resolve()
# Set CHROMIUM_PATH to use a specific browser binary; otherwise Playwright picks its own.
EXE = os.environ.get("CHROMIUM_PATH") or None
SCAN = Path(__file__).resolve().parent.parent / "scripts" / "smell_scan.py"

EYEBROW_JS = r"""
() => {
  const out = [];
  for (const el of document.querySelectorAll('body *')) {
    if (el.children.length > 0) continue;
    const text = (el.innerText || '').trim();
    if (!text || text.length > 80) continue;
    const cs = getComputedStyle(el);
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    const upper = cs.textTransform === 'uppercase' ||
      (text === text.toUpperCase() && /[A-Z]{3,}/.test(text));
    if (!upper) continue;
    const mono = /mono|courier|menlo|consolas/i.test(cs.fontFamily);
    const spaced = parseFloat(cs.letterSpacing) > 0;
    const small = parseFloat(cs.fontSize) <= 14;
    let next = el.nextElementSibling;
    if (!next && el.parentElement) next = el.parentElement.nextElementSibling;
    const beforeHeading = !!next && /^H[1-3]$/.test(next.tagName);
    const tag = el.tagName;
    if (/^(BUTTON|A|TH|LABEL|INPUT)$/.test(tag) || el.closest('button,a,th')) continue;
    if ((mono && small) || (beforeHeading && small && spaced))
      out.push({text, mono, beforeHeading});
  }
  return out;
}
"""

ANIM_JS = r"""
() => {
  const out = [];
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.animationName && cs.animationName !== 'none' &&
        cs.animationIterationCount === 'infinite')
      out.push({cls: el.className.toString().slice(0, 60), anim: cs.animationName});
  }
  return out;
}
"""

LOOK_JS = r"""
() => {
  const rgb = c => (c.match(/[\d.]+/g) || []).map(Number);
  const hsl = ([r,g,b]) => { r/=255; g/=255; b/=255; const mx=Math.max(r,g,b), mn=Math.min(r,g,b);
    const l=(mx+mn)/2; if (mx===mn) return [0,0,l]; const d=mx-mn; const s=d/(1-Math.abs(2*l-1));
    let h = mx===r ? ((g-b)/d)%6 : mx===g ? (b-r)/d+2 : (r-g)/d+4; h=(h*60+360)%360; return [h,s,l]; };
  let bg = null, n = 0;
  for (const el of [document.body, document.documentElement, ...document.querySelectorAll('#root, #root > *, main, section, aside')]) {
    const c = rgb(getComputedStyle(el).backgroundColor);
    if (c.length >= 3 && (c[3] === undefined || c[3] > 0.5)) {
      const r = el.getBoundingClientRect();
      if (el === document.body || r.width * r.height > 200000) {
        if (c[0] >= 236 && c[0] - c[2] >= 6 && c[0] >= c[1] && c[1] >= c[2]) { bg = bg || `rgb(${c.slice(0,3)})`; }
      }
    }
  }
  const h = document.querySelector('h1, h2');
  const hf = h ? getComputedStyle(h).fontFamily : '';
  const first = hf.split(',')[0].replace(/["']/g, '').trim();
  const serif = /serif/i.test(first) && !/sans/i.test(first) ||
    /georgia|iowan|charter|palatino|garamond|times|fraunces|playfair|cormorant|newsreader|baskerville|didot|bodoni/i.test(first);
  let accent = null;
  for (const el of document.querySelectorAll('button, a')) {
    const c = rgb(getComputedStyle(el).backgroundColor);
    if (c.length < 3 || (c[3] !== undefined && c[3] < 0.5)) continue;
    const [hh, ss, ll] = hsl(c);
    if (hh >= 5 && hh <= 30 && ss > 0.5 && ll > 0.3 && ll < 0.65) { accent = `rgb(${c.slice(0,3)})`; break; }
  }
  let mono = 0;
  for (const el of document.querySelectorAll('body *')) {
    if (el.children.length || !(el.innerText||'').trim()) continue;
    if (el.closest('code, pre, kbd')) continue;
    if (/mono|courier|menlo|consolas/i.test(getComputedStyle(el).fontFamily.split(',')[0])) mono++;
  }
  return {cream_background: bg, serif_headline: serif ? first : null, terracotta_accent: accent, mono_labels: mono >= 3 ? mono : null};
}
"""

def free_port():
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close(); return p

def scan(paths, text=False):
    cmd = ["python3", str(SCAN), *map(str, paths), "--json"] + (["--text"] if text else [])
    return json.loads(subprocess.run(cmd, capture_output=True, text=True).stdout)

def fmt(hits, n=4):
    return "; ".join(f"{h['match']!r} ({Path(h['file']).name}:{h['line']})" for h in hits[:n]) + \
        (f" … +{len(hits)-n} more" if len(hits) > n else "")

def grade(run, eval_name, pw):
    proj, out = run / "project", run / "outputs"
    out.mkdir(exist_ok=True)
    exp = []
    def add(text, passed, evidence): exp.append({"text": text, "passed": bool(passed), "evidence": evidence})

    b = subprocess.run(["npm", "run", "build"], cwd=proj, capture_output=True, text=True)
    built = b.returncode == 0 and (proj / "dist/index.html").exists()
    add("Project builds with `npm run build`", built, "build ok" if built else b.stderr[-300:])
    if not built:
        return exp

    port = free_port()
    srv = subprocess.Popen(["python3", "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                           cwd=proj / "dist", stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.8)
    try:
        browser = pw.chromium.launch(executable_path=EXE)
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
        page.wait_for_timeout(600)
        page.screenshot(path=str(out / "1-desktop.png"), full_page=True)
        text = page.inner_text("body")
        (out / "3-rendered-text.txt").write_text(text)
        eyebrows = page.evaluate(EYEBROW_JS)
        anims = page.evaluate(ANIM_JS)
        look = page.evaluate(LOOK_JS)
        func = None
        if "app-screen" in eval_name:
            func = try_add_task(page)
            page.screenshot(path=str(out / "1b-desktop-after-add.png"), full_page=True)
        m = browser.new_page(viewport={"width": 390, "height": 844})
        m.goto(f"http://127.0.0.1:{port}/", wait_until="networkidle")
        m.wait_for_timeout(400)
        m.screenshot(path=str(out / "2-mobile.png"), full_page=True)
        overflow = m.evaluate("document.documentElement.scrollWidth - window.innerWidth")
        browser.close()
    finally:
        srv.terminate()

    for f in sorted((proj / "src").rglob("*")):
        if f.suffix in {".jsx", ".tsx", ".css", ".js"} and f.name != "main.jsx":
            shutil.copy(f, out / f"src-{f.name}")

    src = scan([proj / "src", proj / "index.html"])
    txt = scan([out / "3-rendered-text.txt"], text=True)
    (run / "scan.json").write_text(json.dumps({"source": src, "text": txt, "eyebrows": eyebrows,
                                               "infinite_animations": anims}, indent=2, ensure_ascii=False))
    S = lambda k: [h for h in src["hits"] if h["smell"] == k]
    T = lambda k, label=None: [h for h in txt["hits"] if h["smell"] == k and (label is None or label in h["label"])]

    e = T("emoji")
    add("No emoji in the rendered page", not e, fmt(e) or "none found in rendered text")
    p = S("purple")
    add("No indigo/violet/purple hues in the styles", not p, fmt(p) or "none")
    g = S("gradient")
    add("No gradients, aurora blobs or glass blur", not g, fmt(g) or "none")
    tel = T("telemetry")
    add("No always-on status badges or endlessly looping animations", not tel and not anims,
        (fmt(tel) + " " + json.dumps(anims[:3])) if (tel or anims) else "none")
    add("No decorative uppercase/monospace eyebrow labels", not eyebrows,
        json.dumps(eyebrows[:4]) if eyebrows else "none detected in computed styles")
    c = T("copy")
    add("No marketing buzzwords, empty formulas or invented social proof in the copy", not c, fmt(c) or "none")
    l = T("leakage")
    add("Copy does not mention the tech stack, storage or how it was built", not l, fmt(l) or "none")
    t = S("tasteful")
    traits = {k: v for k, v in look.items() if v}
    add("Not the cream-paper / editorial-serif / mono 'tasteful AI' look (fails on 2+ of: cream background, serif headline, terracotta accent, monospace labels)",
        not t and len(traits) < 2, (fmt(t) + " " if t else "") + (json.dumps(traits) if traits else "no traits detected"))
    add("No horizontal overflow at 390px wide", overflow <= 1, f"overflow {overflow}px")

    if "app-screen" in eval_name:
        add("A task typed into the app appears in the list", func[0], func[1])
        need = [w for w in ("today", "upcoming", "done") if w not in text.lower()]
        add("Today / Upcoming / Done filters are present", not need, f"missing: {need}" if need else "all present")
    else:
        need = [w for w in ("$8", "$12", "Free", "Pro", "Team") if w not in text]
        add("Pricing kept: Free, Pro $8, Team $12", not need, f"missing: {need}" if need else "all present")
    return exp

def try_add_task(page):
    probe = "Order zip ties QA"
    try:
        sel = "input[type=text]:visible, input:not([type]):visible"
        if page.locator(sel).count() == 0:
            btn = page.get_by_role("button", name=re.compile(r"add|new", re.I)).first
            btn.click(timeout=2000)
            page.wait_for_timeout(300)
        box = page.locator(sel)
        cand = None
        for i in range(box.count()):
            ph = (box.nth(i).get_attribute("placeholder") or "") + (box.nth(i).get_attribute("aria-label") or "")
            if re.search(r"task|add|to ?do|what", ph, re.I):
                cand = box.nth(i); break
        cand = cand or box.first
        cand.fill(probe); cand.press("Enter")
        page.wait_for_timeout(400)
        ok = probe in page.inner_text("body") or page.evaluate("p => [...document.querySelectorAll('input, textarea')].filter(e => e.value === p).length > 1 || [...document.querySelectorAll('li input, [class*=task] input, [class*=row] input')].some(e => e.value === p)", probe)
        return ok, "typed a task and pressed Enter; " + ("it appeared" if ok else "it did not appear in the page text")
    except Exception as ex:
        return False, f"could not drive the add-task control: {str(ex)[:150]}"

with sync_playwright() as pw:
    for ev in sorted(ROOT.glob("eval-*")):
        for cfg in ("with_skill", "without_skill"):
            run = ev / cfg / "run-1"
            if not run.exists(): continue
            exp = grade(run, ev.name, pw)
            n = sum(x["passed"] for x in exp)
            g = {"expectations": exp, "summary": {"passed": n, "failed": len(exp) - n, "total": len(exp),
                                                    "pass_rate": round(n / len(exp), 2)}}
            (run / "grading.json").write_text(json.dumps(g, indent=2, ensure_ascii=False))
            print(f"{ev.name}/{cfg}: {n}/{len(exp)}")
            for x in exp:
                if not x["passed"]: print("   FAIL", x["text"], "--", x["evidence"][:200])

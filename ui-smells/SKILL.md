---
name: ui-smells
description: Catalogue of the tells that make AI-generated interfaces read as slop (decorative monospace eyebrows, pulsing status badges, purple gradients and aurora blobs, cards inside cards, emoji used as icons, marketing-speak, prompt and tech-stack details leaking into copy, and the cream-paper-and-serif "tasteful" over-correction) with the fix for each. Use this whenever you build, restyle, or review anything a person will look at, including web pages, React/Vue/Svelte components, landing pages, dashboards, app screens, HTML artifacts, emails and mobile views, and whenever you write UI copy such as headings, taglines, button labels, hints and empty states, even if the user never mentions design quality. Also use it when the user says a UI looks AI-generated, generic, templated, sloppy or "vibe-coded", or asks for a UI audit, polish pass or cleanup.
---

# UI smells and how to avoid them

> "The worst thing you can have in cinema is an unmotivated camera move. If you're panning across a scene, you better be following something moving through it, and that thing must have importance to the story. Otherwise, it's just 'Look at me, I'm a director' bullshit. A dolly-zoom that doesn't convey vertigo is just a director showing off a trick."

AI-generated software is full of unmotivated camera moves: parallax for its own sake, glowing purple orbs, glassmorphism blur, metadata eyebrows over every heading. This skill explains why you produce them, lists the loudest ones, and gives you a way to build and audit interfaces that don't have them.

## The motivated move

In film, camera placement, lighting and movement exist to serve the story and orient the audience. In an interface, layout and visual flourish exist to **orient the person, communicate state, and reduce friction**. Nothing else earns a place.

For every element, ask: *does this tell the person what the tool does, where they are, what state something is in, or what to do next?* If the honest answer is "it looked too plain without it", it is unmotivated. Cut it.

The summary rule: **if a design choice exists only to announce that its creator knew how to make it, delete it.**

## Why you produce slop

Knowing the cause lets you catch the impulse as it happens, including in cases this document doesn't list.

1. **Distributional convergence.** You generate the most probable next token. Left unconstrained, your visual choices land on the average of every Tailwind template, Dribbble shot and tutorial page from 2019 to 2024: purple gradients, rounded cards, Inter, a three-column feature grid. The choice that comes to mind first is the average one, so treat a first instinct as a candidate and ask whether this product would have chosen it.
2. **The flamboyance trap.** Feedback from hurried reviewers rewards output that looks high-effort at a glance. Badges, gradients and enthusiastic prose score well in a two-second look, and quiet function does not. The person who uses the interface every day has the opposite preference.
3. **Context leakage.** You hold the brief, the constraints and the tech stack in mind, and they bleed onto the canvas. A developer says "make this run client-side" and the header says "100% Client-Side Processing". The reader of the UI was never part of that conversation and has no use for it.

## The smells

### 1. Monospace eyebrows and tactical furniture

A tiny, uppercase, letter-spaced, often monospace label stamped above every heading or card: `01 — FUNCTION, NOT FORM // ACTIVE | 37 UNITS`, `// SYSTEM STATUS: OPTIMAL`, or just `FEATURES` above "Everything you need". It is there to make a generic container look technical or structured.

**Fix:** remove it. If the heading (`Project settings`) says what the section is, `// 02 — CONFIGURATION MODULE` adds nothing. Monospace and serial numbers belong to things that are code, terminal output or real identifiers.

### 2. Context leakage in copy

The interface explains its own construction, or repeats the brief, to someone who only came to do a task:

- "Built with Hugo. Written from Neovim."
- "All files processed locally in your browser for privacy." (on an internal utility)
- "One campus. One app." (the client's brief, pasted onto the page)
- "Real services, no mocks." (in code or test descriptions)
- "Your upload is in the queue." / "Not processed yet." (the server's state, not the person's)
- `[Save 3 contacts as known people]` (a database field, `relation: known`, turned into a label)

**Fix:** read every string as the person using the tool. Do they care about the build tool, the storage layer, or the constraints you were given? If not, delete it. Describe what happened to *their* thing in their words: "Saved", not "Written to localStorage".

This skill is context too. Copy such as "No fluff. No gimmicks. Just your tasks." or "A calm, honest todo list" is this document leaking onto the page. A product does not need to announce what it left out.

### 3. Pulsing badges and fake telemetry

Neon dots and status pills on things with no status worth reporting: `ACTIVE` on a profile that is always active while signed in, `VERIFIED` beside an internal logo, `LIVE`, `SYNCED`, `SYSTEM READY`, "All systems operational" on a static page.

**Fix:** a badge marks an **exceptional** state: `Disconnected`, `Error`, `Syncing (3 left)`, `Overdue`. If a state is normal and permanent, show nothing. Animate a badge only while a background process is actually in flight.

### 4. The purple and aurora monoculture

An unprovoked `#6366f1` / `#8b5cf6` indigo or violet primary button, 135° gradients, gradient-filled headline text, and large blurred "aurora" blobs behind the hero. It is the most over-represented colour scheme in template libraries, which is the only reason it came to mind.

**Fix:** ground the palette. High-contrast neutrals plus one deliberate accent that belongs to this product (use the user's brand colour if there is one). Use a flat, confident solid wherever a gradient would only decorate.

### 5. Fingernail cards and card inception

Cards with a notch or coloured pill tab poking out of the top edge, and cards nested in cards nested in a `repeat(auto-fit, minmax(280px, 1fr))` grid. It happens because wrapping things in `border rounded-xl p-4 shadow-sm` is easier than deciding what matters.

**Fix:** separate content with spacing, a divider rule, or type scale. Decide priority and show it: the main workspace is large and can be asymmetric, secondary detail is compact. A list of tasks is a list, with rows and rules between them, and does not need a card per row. Keep a container only where it groups things that really are one object.

### 6. Emoji and icon over-decoration

An emoji in front of every heading, nav link and bullet: `🚀 Fast Performance`, `✨ Smart Workflows`, `💡 Pro Tip`. Emoji are a zero-dependency stand-in for icons, which is why you reach for them.

**Fix:** no emoji in headings, buttons, navigation or other controls. If an action needs an icon, use one consistent single-weight set (Lucide, Phosphor, Heroicons) and only where the icon makes the control clearer. An icon beside every feature title is decoration with a dependency.

### 7. Performative marketing copy

Every screen reads like an insecure startup landing page:

- Verbs: *elevate, supercharge, unleash, streamline, empower, unlock, transform.* Adjectives: *seamless, effortless, intuitive, powerful, cutting-edge.*
- Taglines: "Experience the power of task management with our cutting-edge intuitive interface."
- Empty formulas: "It's not just a dashboard — it's your command center."
- A login screen with seven slogans: "YOUR LANGUAGE SPACE — Thoughtful practice. Your pace. Your progress. Sign in to pick up where you left off."
- A hint that repeats its button: `[Add a reference]` "Add a reference to something whose value you know, then type its value."
- A disabled button labelled with an instruction: `[Select items to import]`

When you don't know what a screen does, you fill the gap with optimism. So first work out what the screen does.

**Fix:** write literal, plain copy that names the thing and the action.

| Instead of | Write |
| :--- | :--- |
| "Supercharge your team's velocity with next-generation issue tracking." | "Assign bugs, track progress, and ship updates." |
| "Welcome back, Alex! ✨ Ready to unleash today's potential?" | "Projects" or "Open tasks" |
| `[Add a reference]` plus a sentence explaining it | `[Add a known value]` and no sentence |
| A fake testimonial, "Trusted by 10,000+ teams", invented logos | Nothing, unless the user gave you real ones |

Marketing pages still sell. They do it by saying specifically what the product does and what it costs.

### 8. The second-order "tasteful AI" trap

Avoiding Tailwind purple, you over-correct into the indie-hacker look: warm cream paper background (`#FBF9F5`), a high-contrast editorial serif (Fraunces, Playfair, Cormorant) paired with JetBrains Mono, terracotta or clay or sage accents, decorative `//` on headings. The counter-trend is now its own statistical average.

**Fix:** match the design language to the medium and the problem. A task manager people open forty times a day wants a legible system or workhorse sans, a neutral surface and dense, scannable rows. An enterprise inventory tracker should not look like a 19th-century apothecary catalogue. Ask what an established product in this category looks like and why, then make choices from the product's own name, audience and content.

## Restraint is not absence

Cutting unmotivated decoration does not mean shipping an unstyled page. These are all motivated, and leaving them out is its own failure:

- A clear type scale, so the eye knows what to read first.
- One obvious primary action per screen.
- Hover, focus, disabled, loading, empty and error states.
- Enough contrast and large enough targets to use comfortably.
- A transition that shows where something went (a completed task leaving the list).

The goal is an interface someone at a careful product company would have shipped: specific, quiet, and finished.

## One flourish, last

A page with every unmotivated move removed is correct and can still be anonymous: nothing on it says whose product this is. A film shot entirely in sensible coverage is forgettable too, which is why a good one has a signature shot. So once the plain version is finished and audited, add **one** element of flair. Adding it last matters, because it then sits on a design that already works and you can see exactly what it adds.

The flourish has a motive like everything else. Its motive is identity: it makes this product recognisable and a little bit enjoyable.

- **Take it from the product.** Start from the core action, the central object, or the name. A name that carries a real image (a tally, a ledger) is a good source; a name that means nothing is a poor one, so don't force a pun out of it. For an invoicing tool called Ledgerline that might be how a paid invoice gets stamped, a ruled-ledger treatment of the totals row, or the amount due set in one confident numeral style. Test it by asking whether it could be lifted onto a different product unchanged. If it could, it is decoration; keep looking.
- **Put it where attention already is.** The hero, the primary object, or the moment the person does the main thing (completing a task, sending the invoice). A flourish in the footer is wasted.
- **Make it one thing, in one place.** A single bold move reads as confidence. The same treatment repeated in every section is a theme, and three different flourishes are noise. Everything around it stays as plain as it was.
- **Commit to it.** A timid flourish looks like a mistake. Give it real scale, weight or motion, and make it well: correct easing, crisp edges, and no movement for people who have asked for reduced motion.
- **Stay off the smell list.** A gradient blob, a glass panel, an eyebrow, a pulsing dot or an emoji is still slop when there is only one of it.
- **The page must work without it.** If removing the flourish breaks the layout or hides information, it was structure, and you still owe a flourish.

Forms it can take: a satisfying interaction on the signature action; one typographic move in the headline; the accent colour used boldly in exactly one spot; a small mark or drawing derived from the name; a physical detail on the main object.

When you report back, name the flourish and where it lives in the code in one line, so the person can keep it, change it or delete it.

## How to work

**Before writing code,** settle three things in a sentence each: who uses this screen and what they came to do; the single most important thing on it; and the palette and type, with a reason tied to this product for each. If your reason is "it's modern" or "it's clean", you have picked the average.

**While writing,** treat each flourish and each string as needing a motive. Prefer real content to filler: if you don't have testimonials, statistics or customer logos, leave that section out.

**Before you hand it over,** audit it. Run the scanner, which lists candidates by file and line:

```bash
python3 <this-skill-dir>/scripts/smell_scan.py <project-or-src-dir>
```

Each hit is a question for you to judge. A `rounded-xl` can be fine and a loading spinner should animate. A clean scan proves little, because the scanner cannot see layout, hierarchy or whether a sentence means anything. So also go through the checklist below, looking at the rendered page if you can take a screenshot. Fix what you find. Clear out what the starter template left behind as well (its demo stylesheet, logo assets, page title and favicon), because unused template styles are where a stray purple or gradient survives.

**Then add the one flourish** described above, and look once more to confirm it is the only one. When the job is a review and not a build, leave the design alone and suggest a flourish in your report.

**When reviewing someone else's UI,** report findings by smell, with the location, why it is unmotivated, and the specific replacement (the rewritten string, the colour, the structure). Lead with the ones a visitor notices first.

Keep the audit out of the product. Don't add comments, copy or commit notes about slop you avoided, and when you report back, a line or two on the choices you made is enough.

## Checklist

| Check | Pass | Red flag |
| :--- | :--- | :--- |
| **Motivation** | Every animation, gradient and border communicates state or hierarchy. | "It looked too plain without it." |
| **Eyebrows** | Monospace tags and numbers appear only for real terminal output or serial numbers. | `01 // OVERVIEW - ACTIVE` above an H2. |
| **Telemetry** | Badges and pills appear only for dynamic, critical or non-default states. | Pulsing green dots on static things; `Verified` on an internal app. |
| **Leakage** | Copy is about the person's task. | "Processed client-side in your browser", "Built with modern React hooks". |
| **Copy voice** | Plain, functional nouns and verbs. | *Elevate, unleash, supercharge, seamless, intuitive, empower.* |
| **Containers** | Whitespace and type contrast structure the layout. | Twelve identical rounded bordered cards on a rigid grid. |
| **Iconography** | One monochrome icon set, each icon with a functional meaning. | Emoji decorating headings and buttons. |
| **Palette and type** | Chosen for this product and its users. | Indigo-to-violet gradient; or cream paper with a display serif and terracotta. |
| **Finish** | States, focus styles and hierarchy are all present. | A bare page presented as "minimal". |
| **Flourish** | Exactly one, taken from this product, placed where attention already is. | None, so the page could belong to anyone; or several, or one from the smell list. |

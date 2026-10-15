---
name: description_generator
description: >-
  Generates, proofreads, grades, and saves SEO-optimized short-form video captions
  and descriptions for TikTok, Instagram Reels, and YouTube Shorts for movie reviews,
  trailer reactions, awards season, rankings, and miscellaneous videos.
---

# Description Generator Skill

This skill guides Antigravity to craft, proofread, grade, and save SEO-optimized, algorithm-safe short-form video descriptions for YouTube Shorts, TikTok, and Instagram Reels.

---

## Workflow Overview

```
[User pastes prompt with TARGET FILE] 
         │
         ▼
[Phase 1: Research & 3 In-Chat Options] ──(No file writing)──► [User reviews]
                                                                    │
         ┌──────────────────────────────────────────────────────────┴───────────────┐
         ▼                                                                          ▼
[Phase 2: Grade/Proofread Command]                                       [Phase 3: Send to File Command]
  "Grade this: <draft>"                                                    "Send to file: <caption contents>"
  Evaluate keywords, SEO, grammar, and algorithm safety                     Write directly to TARGET FILE
```

---

## Phase 1: Input Ingestion & In-Chat Caption Generation

### Trigger Condition
Triggers when the user pastes a prompt containing:
- `TARGET FILE: <path>` (e.g., `shorts_descriptions/trailer_reactions/Movie Title (YYYY-MM-DD).md`)
- `Today's Date: <date>`
- `Write me captions for <topic> on Tiktok/Instagram Reels/Youtube Shorts...`
- `TRANSCRIPT: <path or text>`
- `EXAMPLE CAPTION 1, 2, 3: <paths>`

### Step-by-Step Procedure
1. **Lock in Target Path:** Record the `TARGET FILE` path in conversation context.
2. **Read Transcript & References:** Ingest the video transcript (`.srt`) and note the tone, key quotes, character reveals, and reactions.
3. **Verify Facts via Web Search (`search_web`):** Run a quick web search to verify:
   - Official release date (theatrical, streaming, IMAX).
   - Director, writers, and lead cast members.
   - Studio/distributor (e.g. A24, Paramount, Sony, Legendary, Warner Bros).
   - High-volume search terms (e.g. character names, actor nicknames like *Poatan* for Alex Pereira).
4. **Draft 3 Distinct Options in Chat ONLY:**
   - **Option 1: Star / Lead Actor Focus** (High Click-Through Rate).
   - **Option 2: Topic / Genre / Cinematic Hook** (Curiosity & Broad Discovery).
   - **Option 3: Short & Punchy** (Optimized for Video Loop Retention on Shorts/Reels).
5. **CRITICAL RULE:** **Do NOT write to any file on disk during Phase 1.** Present all 3 options directly in the chat output for user review.

---

## Caption Structure & Formatting Standard

Every generated caption must strictly follow this exact layout:

```markdown
[Hook Title with 1-2 relevant emojis] 🎬

[Body Paragraph: 2-3 sentences packed with verified keywords, plot hook, and natural narrative flow]

[Call to Action: Verified release date, viewing format (IMAX/Theaters/Streaming), and genre] 🍿

Thank you so much to @shayla.pixelscenemedia for sharing the trailer!

[Engagement Question encouraging comments with 👇]
-
#[Hashtag1] #[Hashtag2] #[Hashtag3]...
```

### Style & Casing Rules:
- **Title Line:** Use natural Title Case with 1 or 2 capitalized words for emotional emphasis (e.g. `Looks UNCANNY!`, `Looks INTENSE!`, `is Pure NOSTALGIA!`). Avoid all-caps clickbait.
- **Divider:** Always include a single hyphen `-` on its own line immediately above the hashtags.
- **Credit Line:** Retain `Thank you so much to @shayla.pixelscenemedia for sharing the trailer!` (or `...for the opportunity to see it early!`) when trailer reactions or screenings are involved.

---

## Algorithmic Safety & Censorship Rules

To protect videos from shadowbans, reach suppression, or automated demonetization on YouTube Shorts, TikTok, and Instagram Reels:

1. **Banned / Sensitive Words to Avoid:**
   - *kill, killing, murder, murdered, assassin, sniper, hitman, blood, gore, dead, execution, massacre.*
2. **Safe Alternatives to Use:**
   - Instead of *hitman / assassin* $\rightarrow$ use *underworld figure, rogue operative, high-stakes role*.
   - Instead of *sniper / military unit* $\rightarrow$ use *action-packed role, tactical unit, intense thriller*.
   - Instead of *murder / killing* $\rightarrow$ use *eliminate competition, dark conspiracy, investigation*.
   - Words like *crime, thriller, mystery, action, courtroom drama, true story, horror* are 100% safe and encouraged.

---

## Phase 2: "Grade this:" / "Proofread this:" Command

### Trigger Condition
Triggers when the user provides their own draft or rough caption preceded by:
- `"Grade this: "` or `"Proofread this:"`
- Or asks: *"How is this caption? This is my rough draft after getting inspiration from your response on Antigravity. Focus on Keyword usage, SEO Optimization, Spelling and Grammar, and not using any words that would hurt the algorithm. Grade it."*

### Step-by-Step Procedure
1. **Keyword & SEO Audit:** Evaluate coverage of high-intent search terms (actors, director, studio, release date, platform).
2. **Algorithmic Safety Audit:** Scan for any reach-suppression triggers and flag them with safe replacements.
3. **Spelling & Grammar Audit:** Verify spelling of every actor, director, character name, and punctuation.
4. **Award a Grade:** Provide an honest grade (e.g., `10/10 (A+)` or `9.5/10` with specific fixes).
5. **Output Ready-to-Post Copy:** Display the final, polished copy cleanly formatted in a code block or markdown section.

---

## Phase 3: "Send to file:" Command

### Trigger Condition
Triggers when the user is satisfied with a caption and says:
```text
Send to file:

<description contents>
```
*(or selects a specific option to be saved to file).*

### Step-by-Step Procedure
1. **Locate Target File:** Retrieve the `TARGET FILE` path recorded in Phase 1 (e.g., `shorts_descriptions/trailer_reactions/Street Fighter Trailer Reaction (2026-09-11).md`).
   - If not present in context, determine the path using `shorts_descriptions/<category>/<Topic> (<YYYY-MM-DD>).md`.
2. **Write File:** Use `write_to_file` to write the finalized caption text directly into the target file.
3. **Safety Check:** Ensure you are writing only the intended final caption without duplicating or leaving extraneous debug markers.
4. **Confirmation:** Confirm the file has been saved with a clickable link to the file.

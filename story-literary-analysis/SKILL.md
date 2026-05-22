---
name: story-literary-analysis
description: Use when analyzing stories. Generate 1200-1500 word literary critique (form, content, effect), then save story and analysis via story-manage CLI.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [stories, literary-criticism, analysis]
    related_skills: [story-manage]
---

# Literary Analysis of Stories

## Overview

Analyze story texts using the form-content-effect framework. Produce a 1200-1500 word critique, then automatically save the story and analysis to the database via story-manage CLI commands.

Input: story text + title. Output: critique text + confirmation of storage.

## When to Use

- User provides story text and requests analysis or critique
- User asks for literary evaluation of a narrative
- Analysis should be stored for future reference (default behavior)

Do not use for: simple plot summaries, character lists, or non-literary feedback.

## Analysis Framework

**Three layers, ~1200-1500 words total:**

### Form Layer (~450 words)
- Narrative structure: narrator, narrative distance, perspective
- Plot: opening setup, turning points, ending resolution
- Language: sentence patterns, rhythm, word choice

### Content Layer (~450 words)
- Theme and central questions
- Character desires, fears, contradictions
- Emotional tone and narrator's attitude

### Effect Layer (~450 words)
- Reader experience: expectation, surprise, impact
- What works best and why
- Limitations and improvement possibilities

Write concretely—cite specific sentences, not general observations. Example: "Sentences shift from long to short" not "rhythm changes."

## Workflow

### 1. Receive and Verify Input

- User provides story text and title (ask for title if missing)
- Verify content is complete (not truncated)

### 2. Analyze the Story

Read thoroughly, then write the three-layer critique:
- Form: ~450 words (narrative technique, plot, language)
- Content: ~450 words (themes, characters, emotion)
- Effect: ~450 words (reader impact, strengths, limitations)

Use markdown format. Each layer should be distinct. Reference specific textual details.

### 3. Save Story and Analysis

After critique is complete, run these commands:

**Step 3a: Insert story**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py insert \
  --title "TITLE" \
  --content "FULL_STORY_TEXT"
```

Captures JSON output and extract `"id"` field (the story_id).

**Step 3b: Save analysis**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py save-analysis \
  --story-id <ID_FROM_STEP_3A> \
  --model "claude-opus" \
  --analysis "FULL_CRITIQUE_TEXT"
```

### 4. Confirm and Return

Display the full critique text to user.  
Confirm: "Saved to database."

**Exception:** If user says "don't save" or "just show critique," skip steps 3a–3b and only return the critique text.

## Length Guidelines

- Short story (< 500 words): critique 1000–1200 words
- Standard story (500–5000 words): critique 1200–1500 words
- Long story (> 5000 words): critique 1500–1800 words

Each layer should be roughly equal in length.

## Pre-Submission Checklist

Before returning critique to user:

- [ ] Three layers each have a clear core insight
- [ ] At least 3–5 specific textual quotes support arguments
- [ ] Critique stands alone (reader doesn't need the original story)
- [ ] Identifies at least one strength and one limitation
- [ ] No filler; every sentence advances the argument
- [ ] Word count in target range
- [ ] Form, content, effect layers are visibly distinct (not lumped together)

## Database Integration

Story-manage handles database operations. Do not write SQL or Python DB code.

**After analysis, always call the CLI commands** (steps 3a–3b above) unless user explicitly says not to save.

Story path: `~/.hermes/stories.db`  
Script path: `~/.hermes/skills/creative/story-manage/scripts/db.py`

## Common Pitfalls

1. **Vague praise ("touching," "beautiful").** Explain *why* and cite specific passages.

2. **Over-interpretation.** Not every detail has deep meaning; focus on what's actually there.

3. **Skipping textual evidence.** Every claim needs a concrete example.

4. **Treating three layers as separate essays.** They should feel like one flowing analysis; weave connections between form, content, and effect.

5. **Forgetting to extract story_id from insert command.** The first CLI command returns JSON—parse `"id"` and pass it to save-analysis.

6. **Attempting to save without explicit CLI calls.** Always use the story-manage script commands; don't write your own database code.

7. **Self-narration ("I am now analyzing...").** Never mention your process; just deliver analysis.


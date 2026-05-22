---
name: story-manage
description: Use when managing story database — insert, search, list, and retrieve stories and analyses via CLI.
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [stories, database, cli, fts5, sqlite]
    related_skills: [story-literary-analysis]
---

# Story Management CLI

## Overview

Provides a command-line interface to manage the story database (`~/.hermes/stories.db`). The database stores stories and their literary analyses, supporting full-text search via FTS5.

Do not write Python code to access the database — use the provided CLI script and pass the results to the LLM for interpretation.

## When to Use

- User requests to save, list, search, or retrieve stories
- LLM needs to store analysis results after evaluating a story
- LLM needs to query existing stories or analyses

Do not use for: directly manipulating SQLite from Python code (use the CLI script instead).

## Database Location

```
~/.hermes/stories.db
```

Automatically initialized on first use.

## CLI Commands

All commands are invoked via:

```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py <command> [options]
```

Output is always JSON (UTF-8).

### 1. Insert or Update Story

**Command:**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py insert --title "TITLE" --content "CONTENT"
```

**Parameters:**
- `--title` (required): Story title (unique identifier)
- `--content` (required): Full story text

**Output:**
```json
{
  "id": 1,
  "title": "...",
  "status": "inserted|updated"
}
```

**Behavior:**
- If title does not exist: INSERT new story, return `"status": "inserted"`
- If title exists: UPDATE story content, return `"status": "updated"`
- FTS index automatically updated
- Return story ID for use in save-analysis command

---

### 2. List All Stories

**Command:**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py list
```

**Parameters:** None

**Output:**
```json
[
  {
    "id": 1,
    "title": "...",
    "analysis_count": 2,
    "created_at": "2026-05-17T10:30:00",
    "updated_at": "2026-05-17T10:30:00"
  },
  ...
]
```

**Notes:**
- Sorted by created_at (newest first)
- `analysis_count` shows number of analyses for that story

---

### 3. Search Stories

**Command:**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py search --query "KEYWORDS"
```

**Parameters:**
- `--query` (required): Search term or phrase

**Output:**
```json
{
  "query": "...",
  "count": 2,
  "results": [
    {
      "id": 1,
      "title": "...",
      "created_at": "2026-05-17T10:30:00"
    },
    ...
  ]
}
```

**Behavior:**
- Full-text search across story titles and content
- FTS5 supports: AND, OR, NOT, phrase queries ("quoted terms")
- Returns matched stories sorted by creation date

---

### 4. Get Story by ID or Title

**Command:**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py get --id 1
```

or

```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py get --title "STORY_NAME"
```

**Parameters:**
- `--id` (integer, optional): Story ID
- `--title` (text, optional): Story title
- Use one, not both

**Output:**
```json
{
  "id": 1,
  "title": "...",
  "content": "...",
  "created_at": "2026-05-17T10:30:00"
}
```

**Error:** If story not found, returns error JSON on stderr and exits with code 1.

---

### 5. Save Analysis Result

**Command:**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py save-analysis --story-id 1 --model "claude-opus" --analysis "ANALYSIS_TEXT"
```

**Parameters:**
- `--story-id` (integer, required): Story ID from insert command
- `--model` (text, required): Model name (e.g., "claude-opus", "claude-haiku")
- `--analysis` (text, required): Full analysis/commentary text

**Output:**
```json
{
  "analysis_id": 42,
  "story_id": 1,
  "model": "claude-opus",
  "created_at": "2026-05-17T10:30:00"
}
```

**Behavior:**
- Validates story_id exists
- Inserts new analysis record (does NOT overwrite previous analyses)
- Multiple analyses per story are allowed (different models or timestamps)

---

### 6. Get All Analyses for a Story

**Command:**
```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py get-analysis --id 1
```

or

```bash
python3 ~/.hermes/skills/creative/story-manage/scripts/db.py get-analysis --title "STORY_NAME"
```

**Parameters:**
- `--id` (integer, optional): Story ID
- `--title` (text, optional): Story title
- Use one, not both

**Output:**
```json
{
  "story_id": 1,
  "analysis_count": 2,
  "analyses": [
    {
      "id": 42,
      "model": "claude-opus",
      "analysis": "...",
      "created_at": "2026-05-17T10:30:00"
    },
    ...
  ]
}
```

**Behavior:**
- Sorted by created_at (newest first)
- Includes all analyses regardless of model

---

## Database Schema

**stories** — Story records

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PRIMARY KEY | Auto-increment |
| title | TEXT UNIQUE NOT NULL | Story identifier |
| content | TEXT NOT NULL | Full story text |
| created_at | TIMESTAMP | ISO format, auto-set |
| updated_at | TIMESTAMP | ISO format, auto-updated |

**stories_fts** — Full-text search index (FTS5 virtual table)

- Indexes: `title`, `content`
- Kept in sync by CLI commands
- Supports Boolean queries: AND, OR, NOT, phrase ("term1 term2")

**analyses** — Analysis results

| Column | Type | Notes |
|--------|------|-------|
| id | INTEGER PRIMARY KEY | Auto-increment |
| story_id | INTEGER NOT NULL | Foreign key to stories.id |
| model | TEXT NOT NULL | Model name used for analysis |
| analysis | TEXT NOT NULL | Full analysis text |
| created_at | TIMESTAMP | ISO format, auto-set |

Index: `(story_id, model DESC, created_at DESC)` for fast lookup

---

## Typical Workflow

### Saving a New Story and Its Analysis

1. LLM calls `insert` with title and content
   ```bash
   python3 ~/.hermes/skills/creative/story-manage/scripts/db.py insert --title "Long Night" --content "..."
   ```
   Returns: `{"id": 1, "title": "Long Night", "status": "inserted"}`

2. LLM calls `save-analysis` with the returned story ID
   ```bash
   python3 ~/.hermes/skills/creative/story-manage/scripts/db.py save-analysis --story-id 1 --model "claude-opus" --analysis "..."
   ```

### Listing and Searching

1. User: "有什麼故事？"
   ```bash
   python3 ~/.hermes/skills/creative/story-manage/scripts/db.py list
   ```

2. User: "找關於海豚的故事"
   ```bash
   python3 ~/.hermes/skills/creative/story-manage/scripts/db.py search --query "海豚"
   ```

3. User: "看《長夜》和它的評論"
   ```bash
   python3 ~/.hermes/skills/creative/story-manage/scripts/db.py get --title "長夜"
   python3 ~/.hermes/skills/creative/story-manage/scripts/db.py get-analysis --title "長夜"
   ```

---

## Common Pitfalls

1. **Forgetting to capture story ID from insert.** The insert command returns the story ID in JSON — must be passed to save-analysis as `--story-id`.

2. **Using Python code to query the database directly.** Always use the CLI commands. The script handles schema initialization and FTS updates.

3. **Updating story content but forgetting FTS sync.** The insert command handles FTS synchronization automatically.

4. **Mixing up --id and --title for get commands.** Both get and get-analysis accept either, but use only one per invocation.

5. **Analysis text too long or containing special characters.** Shell escaping may be needed for multiline or special-char content — use proper quoting or pass via file if needed.

---

## Verification Checklist

- [ ] Script path is correct: `~/.hermes/skills/creative/story-manage/scripts/db.py`
- [ ] Database initialized at: `~/.hermes/stories.db`
- [ ] All commands return valid JSON
- [ ] Story ID from insert is passed to save-analysis
- [ ] FTS search queries use proper syntax (AND, OR, NOT, or plain terms)
- [ ] Error responses on stderr; exit code 1 on error


-- Stories Database Schema
-- Location: ~/.hermes/stories.db
-- Init: PRAGMA foreign_keys = ON;

-- Main stories table
CREATE TABLE stories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT UNIQUE NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Full-text search index for stories
CREATE VIRTUAL TABLE stories_fts USING fts5(
    title,
    content,
    content=stories,
    content_rowid=id
);

-- Analysis results table
CREATE TABLE analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
    model TEXT NOT NULL,
    analysis TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Index for fast lookup of story analyses by model
CREATE INDEX idx_analyses_story_model 
ON analyses(story_id, model DESC, created_at DESC);

-- Common Queries
-- ============

-- Insert a new story
-- INSERT INTO stories (title, content) VALUES (?, ?);

-- Insert an analysis
-- INSERT INTO analyses (story_id, model, analysis) VALUES (?, ?, ?);

-- List all stories with analysis count
-- SELECT s.id, s.title, COUNT(a.id) as analysis_count, s.created_at
-- FROM stories s
-- LEFT JOIN analyses a ON s.id = a.story_id
-- GROUP BY s.id
-- ORDER BY s.created_at DESC;

-- Search stories by FTS5
-- SELECT s.id, s.title, s.created_at
-- FROM stories s
-- JOIN stories_fts fts ON s.id = fts.rowid
-- WHERE stories_fts MATCH ?
-- ORDER BY s.created_at DESC;

-- Get story with latest analysis
-- SELECT s.id, s.title, s.content, a.model, a.analysis, a.created_at
-- FROM stories s
-- LEFT JOIN analyses a ON s.id = a.story_id
-- WHERE s.id = ?
-- ORDER BY a.created_at DESC
-- LIMIT 1;

-- Get all analyses for a story
-- SELECT a.id, a.model, a.analysis, a.created_at
-- FROM analyses a
-- WHERE a.story_id = ?
-- ORDER BY a.created_at DESC;

-- Delete a story (cascades to analyses)
-- DELETE FROM stories WHERE id = ?;

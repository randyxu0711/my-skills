#!/usr/bin/env python3
"""
Story database CLI interface.
Database location: ~/.hermes/stories.db
"""

import argparse
import json
import sqlite3
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional


DB_PATH = Path.home() / ".hermes" / "stories.db"


def get_db_connection():
    """Get database connection with foreign keys enabled."""
    db_path = DB_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    """Initialize database schema if it doesn't exist."""
    cursor = conn.cursor()
    
    # Check if tables exist
    cursor.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='stories'"
    )
    if cursor.fetchone():
        return  # Already initialized
    
    # Create tables
    cursor.execute("""
        CREATE TABLE stories (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT UNIQUE NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE VIRTUAL TABLE stories_fts USING fts5(
            title,
            content,
            content=stories,
            content_rowid=id
        )
    """)
    
    cursor.execute("""
        CREATE TABLE analyses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            story_id INTEGER NOT NULL REFERENCES stories(id) ON DELETE CASCADE,
            model TEXT NOT NULL,
            analysis TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cursor.execute("""
        CREATE INDEX idx_analyses_story_model
        ON analyses(story_id, model DESC, created_at DESC)
    """)
    
    conn.commit()


def cmd_insert(args):
    """Insert or update a story."""
    conn = get_db_connection()
    init_db(conn)
    cursor = conn.cursor()
    
    try:
        now = datetime.now().isoformat()
        
        # Check if story exists
        cursor.execute("SELECT id FROM stories WHERE title = ?", (args.title,))
        existing = cursor.fetchone()
        
        if existing:
            story_id = existing[0]
            cursor.execute(
                "UPDATE stories SET content = ?, updated_at = ? WHERE id = ?",
                (args.content, now, story_id)
            )
            status = "updated"
        else:
            cursor.execute(
                "INSERT INTO stories (title, content, created_at, updated_at) VALUES (?, ?, ?, ?)",
                (args.title, args.content, now, now)
            )
            story_id = cursor.lastrowid
            status = "inserted"
        
        # Update FTS index
        if status == "updated":
            cursor.execute("DELETE FROM stories_fts WHERE rowid = ?", (story_id,))
        cursor.execute(
            "INSERT INTO stories_fts (rowid, title, content) VALUES (?, ?, ?)",
            (story_id, args.title, args.content)
        )
        
        conn.commit()
        
        result = {
            "id": story_id,
            "title": args.title,
            "status": status
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    except sqlite3.IntegrityError as e:
        print(json.dumps({"error": f"Database error: {e}"}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    finally:
        conn.close()


def cmd_list(args):
    """List all stories with analysis count."""
    conn = get_db_connection()
    init_db(conn)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT s.id, s.title, COUNT(a.id) as analysis_count, s.created_at, s.updated_at
            FROM stories s
            LEFT JOIN analyses a ON s.id = a.story_id
            GROUP BY s.id
            ORDER BY s.created_at DESC
        """)
        
        stories = []
        for row in cursor.fetchall():
            stories.append({
                "id": row[0],
                "title": row[1],
                "analysis_count": row[2],
                "created_at": row[3],
                "updated_at": row[4]
            })
        
        print(json.dumps(stories, ensure_ascii=False, indent=2))
        
    finally:
        conn.close()


def cmd_search(args):
    """Full-text search stories."""
    conn = get_db_connection()
    init_db(conn)
    cursor = conn.cursor()
    
    try:
        cursor.execute("""
            SELECT s.id, s.title, s.created_at
            FROM stories s
            JOIN stories_fts fts ON s.id = fts.rowid
            WHERE stories_fts MATCH ?
            ORDER BY s.created_at DESC
        """, (args.query,))
        
        stories = []
        for row in cursor.fetchall():
            stories.append({
                "id": row[0],
                "title": row[1],
                "created_at": row[2]
            })
        
        result = {
            "query": args.query,
            "count": len(stories),
            "results": stories
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    except sqlite3.OperationalError as e:
        print(json.dumps({"error": f"Search error: {e}"}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    finally:
        conn.close()


def cmd_get(args):
    """Get a story by ID or title."""
    conn = get_db_connection()
    init_db(conn)
    cursor = conn.cursor()
    
    try:
        if args.id:
            cursor.execute("SELECT id, title, content, created_at FROM stories WHERE id = ?", (args.id,))
        else:
            cursor.execute("SELECT id, title, content, created_at FROM stories WHERE title = ?", (args.title,))
        
        row = cursor.fetchone()
        
        if not row:
            identifier = args.id or args.title
            print(json.dumps({"error": f"Story not found: {identifier}"}, ensure_ascii=False), file=sys.stderr)
            sys.exit(1)
        
        story = {
            "id": row[0],
            "title": row[1],
            "content": row[2],
            "created_at": row[3]
        }
        print(json.dumps(story, ensure_ascii=False, indent=2))
        
    finally:
        conn.close()


def cmd_save_analysis(args):
    """Save an analysis result."""
    conn = get_db_connection()
    init_db(conn)
    cursor = conn.cursor()
    
    try:
        # Verify story exists
        cursor.execute("SELECT id FROM stories WHERE id = ?", (args.story_id,))
        if not cursor.fetchone():
            print(json.dumps({"error": f"Story not found: {args.story_id}"}, ensure_ascii=False), file=sys.stderr)
            sys.exit(1)
        
        now = datetime.now().isoformat()
        cursor.execute(
            "INSERT INTO analyses (story_id, model, analysis, created_at) VALUES (?, ?, ?, ?)",
            (args.story_id, args.model, args.analysis, now)
        )
        analysis_id = cursor.lastrowid
        conn.commit()
        
        result = {
            "analysis_id": analysis_id,
            "story_id": args.story_id,
            "model": args.model,
            "created_at": now
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    except sqlite3.IntegrityError as e:
        print(json.dumps({"error": f"Database error: {e}"}, ensure_ascii=False), file=sys.stderr)
        sys.exit(1)
    finally:
        conn.close()


def cmd_get_analysis(args):
    """Get all analyses for a story."""
    conn = get_db_connection()
    init_db(conn)
    cursor = conn.cursor()
    
    try:
        if args.id:
            story_id = args.id
        else:
            cursor.execute("SELECT id FROM stories WHERE title = ?", (args.title,))
            row = cursor.fetchone()
            if not row:
                print(json.dumps({"error": f"Story not found: {args.title}"}, ensure_ascii=False), file=sys.stderr)
                sys.exit(1)
            story_id = row[0]
        
        cursor.execute("""
            SELECT a.id, a.model, a.analysis, a.created_at
            FROM analyses a
            WHERE a.story_id = ?
            ORDER BY a.created_at DESC
        """, (story_id,))
        
        analyses = []
        for row in cursor.fetchall():
            analyses.append({
                "id": row[0],
                "model": row[1],
                "analysis": row[2],
                "created_at": row[3]
            })
        
        result = {
            "story_id": story_id,
            "analysis_count": len(analyses),
            "analyses": analyses
        }
        print(json.dumps(result, ensure_ascii=False, indent=2))
        
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description="Story database CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # insert command
    insert_parser = subparsers.add_parser("insert", help="Insert or update a story")
    insert_parser.add_argument("--title", required=True, help="Story title")
    insert_parser.add_argument("--content", required=True, help="Story content")
    insert_parser.set_defaults(func=cmd_insert)
    
    # list command
    list_parser = subparsers.add_parser("list", help="List all stories")
    list_parser.set_defaults(func=cmd_list)
    
    # search command
    search_parser = subparsers.add_parser("search", help="Search stories by full-text")
    search_parser.add_argument("--query", required=True, help="Search query")
    search_parser.set_defaults(func=cmd_search)
    
    # get command
    get_parser = subparsers.add_parser("get", help="Get a story by ID or title")
    get_group = get_parser.add_mutually_exclusive_group(required=True)
    get_group.add_argument("--id", type=int, help="Story ID")
    get_group.add_argument("--title", help="Story title")
    get_parser.set_defaults(func=cmd_get)
    
    # save-analysis command
    save_analysis_parser = subparsers.add_parser("save-analysis", help="Save an analysis result")
    save_analysis_parser.add_argument("--story-id", type=int, required=True, help="Story ID")
    save_analysis_parser.add_argument("--model", required=True, help="Model name")
    save_analysis_parser.add_argument("--analysis", required=True, help="Analysis content")
    save_analysis_parser.set_defaults(func=cmd_save_analysis)
    
    # get-analysis command
    get_analysis_parser = subparsers.add_parser("get-analysis", help="Get all analyses for a story")
    analysis_group = get_analysis_parser.add_mutually_exclusive_group(required=True)
    analysis_group.add_argument("--id", type=int, help="Story ID")
    analysis_group.add_argument("--title", help="Story title")
    get_analysis_parser.set_defaults(func=cmd_get_analysis)
    
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

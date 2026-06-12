from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import sqlite3
import os
from datetime import datetime

app = Flask(__name__, static_folder="static")
CORS(app)

DB_PATH = "notes.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                color TEXT DEFAULT '#ffffff',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        conn.commit()


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/notes", methods=["GET"])
def get_notes():
    with get_db() as conn:
        notes = conn.execute(
            "SELECT * FROM notes ORDER BY updated_at DESC"
        ).fetchall()
        return jsonify([dict(n) for n in notes])


@app.route("/api/notes", methods=["POST"])
def create_note():
    data = request.get_json()
    if not data or not data.get("content", "").strip():
        return jsonify({"error": "Content is required"}), 400

    now = datetime.utcnow().isoformat()
    title = data.get("title", "").strip() or "Untitled"
    content = data["content"].strip()
    color = data.get("color", "#ffffff")

    with get_db() as conn:
        cursor = conn.execute(
            "INSERT INTO notes (title, content, color, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
            (title, content, color, now, now),
        )
        conn.commit()
        note = conn.execute(
            "SELECT * FROM notes WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return jsonify(dict(note)), 201


@app.route("/api/notes/<int:note_id>", methods=["PUT"])
def update_note(note_id):
    data = request.get_json()
    if not data or not data.get("content", "").strip():
        return jsonify({"error": "Content is required"}), 400

    now = datetime.utcnow().isoformat()
    title = data.get("title", "").strip() or "Untitled"
    content = data["content"].strip()
    color = data.get("color", "#ffffff")

    with get_db() as conn:
        conn.execute(
            "UPDATE notes SET title=?, content=?, color=?, updated_at=? WHERE id=?",
            (title, content, color, now, note_id),
        )
        conn.commit()
        note = conn.execute("SELECT * FROM notes WHERE id=?", (note_id,)).fetchone()
        if not note:
            return jsonify({"error": "Note not found"}), 404
        return jsonify(dict(note))


@app.route("/api/notes/<int:note_id>", methods=["DELETE"])
def delete_note(note_id):
    with get_db() as conn:
        result = conn.execute("DELETE FROM notes WHERE id=?", (note_id,))
        conn.commit()
        if result.rowcount == 0:
            return jsonify({"error": "Note not found"}), 404
        return jsonify({"deleted": note_id})


if __name__ == "__main__":
    init_db()
    print("✓ Database ready")
    print("✓ Server running at http://localhost:5000")
    app.run(debug=True, port=5000)

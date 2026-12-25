import os
import re
import sqlite3
from pathlib import Path
from datetime import datetime

from flask import Flask, request, jsonify, render_template, session
from werkzeug.security import check_password_hash, generate_password_hash
from dotenv import load_dotenv

# Load environment settings
load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "roshani.db"

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

# Owner passwords are kept in the .env file, not in frontend code.
OWNERS = {
    "bharat": os.getenv("BHARAT_OWNER_PASSWORD", ""),
    "hardik": os.getenv("HARDIK_OWNER_PASSWORD", "")
}

OWNER_PASSWORD_HASHES = {
    username: generate_password_hash(password)
    for username, password in OWNERS.items()
    if password
}


# Database connection
def get_db():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


# Create database table
def create_database():
    connection = get_db()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS inquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            service TEXT NOT NULL,
            message TEXT,
            status TEXT DEFAULT 'New',
            created_at TEXT NOT NULL
        )
    """)

    connection.commit()
    connection.close()


# Home page
@app.route("/")
def home():
    return render_template("index.html")


# Health check
@app.route("/health")
def health():
    return jsonify({"status": "Roshani Marketing server is running"})


# Customer inquiry form
@app.route("/api/inquiries", methods=["POST"])
def submit_inquiry():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    phone = str(data.get("phone", "")).strip()
    service = str(data.get("service", "")).strip()
    message = str(data.get("message", "")).strip()

    if not name or not phone or not service:
        return jsonify({
            "success": False,
            "message": "Please fill in your name, phone number and service."
        }), 400

    if not re.fullmatch(r"[6-9]\d{9}", phone):
        return jsonify({
            "success": False,
            "message": "Please enter a valid 10-digit Indian mobile number."
        }), 400

    connection = get_db()

    connection.execute("""
        INSERT INTO inquiries
        (name, phone, service, message, created_at)
        VALUES (?, ?, ?, ?, ?)
    """, (
        name,
        phone,
        service,
        message,
        datetime.now().strftime("%d-%m-%Y %I:%M %p")
    ))

    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "Thank you! Your inquiry has been submitted."
    }), 201


# Owner login
@app.route("/api/owner/login", methods=["POST"])
def owner_login():
    data = request.get_json(silent=True) or {}

    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))

    password_hash = OWNER_PASSWORD_HASHES.get(username)

    if not password_hash or not check_password_hash(password_hash, password):
        return jsonify({
            "success": False,
            "message": "Invalid username or password."
        }), 401

    session["owner"] = username

    return jsonify({
        "success": True,
        "message": "Login successful."
    })


# Check whether owner is logged in
def owner_required():
    return session.get("owner") in ("bharat", "hardik")


# View customer inquiries (owner only)
@app.route("/api/owner/inquiries", methods=["GET"])
def get_inquiries():
    if not owner_required():
        return jsonify({
            "success": False,
            "message": "Please log in as an owner."
        }), 401

    connection = get_db()

    rows = connection.execute("""
        SELECT * FROM inquiries
        ORDER BY id DESC
    """).fetchall()

    connection.close()

    inquiries = [dict(row) for row in rows]

    return jsonify({
        "success": True,
        "inquiries": inquiries
    })


# Update inquiry status (owner only)
@app.route("/api/owner/inquiries/<int:inquiry_id>", methods=["PATCH"])
def update_inquiry(inquiry_id):
    if not owner_required():
        return jsonify({
            "success": False,
            "message": "Please log in as an owner."
        }), 401

    data = request.get_json(silent=True) or {}
    status = str(data.get("status", "")).strip()

    allowed_statuses = ["New", "Contacted", "Completed"]

    if status not in allowed_statuses:
        return jsonify({
            "success": False,
            "message": "Invalid inquiry status."
        }), 400

    connection = get_db()

    result = connection.execute("""
        UPDATE inquiries
        SET status = ?
        WHERE id = ?
    """, (status, inquiry_id))

    connection.commit()
    connection.close()

    if result.rowcount == 0:
        return jsonify({
            "success": False,
            "message": "Inquiry not found."
        }), 404

    return jsonify({
        "success": True,
        "message": "Inquiry status updated."
    })


# Owner logout
@app.route("/api/owner/logout", methods=["POST"])
def owner_logout():
    session.pop("owner", None)

    return jsonify({
        "success": True,
        "message": "Logged out successfully."
    })


if __name__ == "__main__":
    create_database()
    app.run(host="127.0.0.1", port=5000, debug=False)
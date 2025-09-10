import os
import csv
import datetime
import random
from flask import Flask, request, render_template, jsonify, send_file

app = Flask(__name__)

# determine log file path:
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_LOCAL = os.path.join(BASE_DIR, "ab_log.csv")
DEFAULT_TMP = "/tmp/ab_log.csv"   # Render/Unix writable
LOG_FILE = os.getenv("LOG_FILE", DEFAULT_TMP if os.getenv("PORT") else DEFAULT_LOCAL)

# ensure CSV exists with header
def ensure_csv():
    if not os.path.exists(LOG_FILE):
        os.makedirs(os.path.dirname(LOG_FILE) or BASE_DIR, exist_ok=True)
        with open(LOG_FILE, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp_utc", "user_id", "name", "email", "variant", "ip", "user_agent"])

ensure_csv()

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/signup", methods=["POST"])
def signup():
    # expects JSON or form data
    data = request.get_json(silent=True) or request.form
    name = data.get("name", "").strip()
    email = data.get("email", "").strip()

    # choose variant randomly (50/50)
    variant = data.get("variant") or random.choice(["A", "B"])

    # user id (random simple id)
    user_id = data.get("user_id") or f"user_{random.randint(1000,9999)}"

    timestamp = datetime.datetime.utcnow().isoformat()
    ip = request.headers.get("X-Forwarded-For", request.remote_addr)
    user_agent = request.headers.get("User-Agent", "")

    # append to CSV
    row = [timestamp, user_id, name, email, variant, ip, user_agent]
    try:
        with open(LOG_FILE, "a", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(row)
    except PermissionError as e:
        return jsonify({"error": "File write permission error", "detail": str(e)}), 500
    except Exception as e:
        return jsonify({"error": "Failed to write log", "detail": str(e)}), 500

    return jsonify({"message": f"🎉 Congrats {user_id}! Assigned to Variant {variant}", "variant": variant})

# show simple HTML table of logged rows
@app.route("/show")
def show():
    rows = []
    try:
        with open(LOG_FILE, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
    except Exception as e:
        return f"Could not read log file: {e}", 500

    # first row is header
    if not rows:
        return "<p>No logs yet</p>"
    header = rows[0]
    body = rows[1:][::-1]  # latest first
    html = "<h2>Logged Signups</h2><table border='1' cellpadding='6'><tr>"
    for h in header:
        html += f"<th>{h}</th>"
    html += "</tr>"
    for r in body:
        html += "<tr>" + "".join(f"<td>{(c or '')}</td>" for c in r) + "</tr>"
    html += "</table>"
    html += "<p><a href='/download'>Download CSV</a></p>"
    return html

# download the CSV file
@app.route("/download")
def download():
    if not os.path.exists(LOG_FILE):
        return "No CSV file yet", 404
    return send_file(LOG_FILE, as_attachment=True, download_name="ab_log.csv")

if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)

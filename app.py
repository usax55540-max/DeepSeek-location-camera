import os
import time
import sqlite3
from flask import Flask, request, jsonify

app = Flask(__name__)
DB = "location.db"

def db():
    c = sqlite3.connect(DB)
    c.row_factory = sqlite3.Row
    return c

with db() as c:
    c.executescript("""
    CREATE TABLE IF NOT EXISTS locations(id INTEGER PRIMARY KEY, device_id TEXT, lat REAL, lon REAL, ts INT);
    CREATE TABLE IF NOT EXISTS commands(device_id TEXT PRIMARY KEY, command TEXT);
    """)

@app.post("/api/location")
def save_location():
    d = request.get_json(force=True)
    with db() as c:
        c.execute("INSERT INTO locations(device_id, lat, lon, ts) VALUES (?,?,?,?)", 
                  (d.get("device_id"), d.get("lat"), d.get("lon"), int(time.time())))
    return jsonify(status="ok")

@app.post("/api/send_command/<device_id>")
def send_command(device_id):
    d = request.get_json(force=True)
    with db() as c:
        c.execute("INSERT OR REPLACE INTO commands(device_id, command) VALUES (?,?)", (device_id, d.get("command")))
    return jsonify(status="command sent")

@app.get("/api/get_command/<device_id>")
def get_command(device_id):
    with db() as c:
        r = c.execute("SELECT command FROM commands WHERE device_id=?", (device_id,)).fetchone()
        if r:
            c.execute("DELETE FROM commands WHERE device_id=?", (device_id,))
            return jsonify(command=r["command"])
    return jsonify(command="NONE")

@app.get("/api/get_location/<device_id>")
def get_location(device_id):
    with db() as c:
        r = c.execute("SELECT lat, lon, ts FROM locations WHERE device_id=? ORDER BY ts DESC LIMIT 1", (device_id,)).fetchone()
    return jsonify(lat=r["lat"], lon=r["lon"], time=r["ts"]) if r else jsonify(error="No location")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

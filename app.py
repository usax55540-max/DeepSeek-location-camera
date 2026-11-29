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

# 1. APK se Location lene ka route
@app.post("/api/location")
def save_location():
    d = request.get_json(force=True)
    with db() as c:
        c.execute("INSERT INTO locations(device_id, lat, lon, ts) VALUES (?,?,?,?)", 
                  (d.get("device_id"), d.get("lat"), d.get("lon"), int(time.time())))
    return jsonify(status="ok")

# 2. Owner panel se Camera command bhejne ka route
@app.post("/api/send_command/<device_id>")
def send_command(device_id):
    d = request.get_json(force=True)
    with db() as c:
        c.execute("INSERT OR REPLACE INTO commands(device_id, command) VALUES (?,?)", (device_id, d.get("command")))
    return jsonify(status="command sent")

# 3. APK is route se check karega ki koi command aayi hai kya
@app.get("/api/get_command/<device_id>")
def get_command(device_id):
    with db() as c:
        r = c.execute("SELECT command FROM commands WHERE device_id=?", (device_id,)).fetchone()
        if r:
            c.execute("DELETE FROM commands WHERE device_id=?", (device_id,))
            return jsonify(command=r["command"])
    return jsonify(command="NONE")

# 4. Owner panel se location dekhne ka route
@app.get("/api/get_location/<device_id>")
def get_location(device_id):
    with db() as c:
        r = c.execute("SELECT lat, lon, ts FROM locations WHERE device_id=? ORDER BY ts DESC LIMIT 1", (device_id,)).fetchone()
    return jsonify(lat=r["lat"], lon=r["lon"], time=r["ts"]) if r else jsonify(error="No location")

# ================== WEB UI (Control Panel) ==================
@app.route("/")
def index():
    return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>Premium Control Panel</title>
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <style>
            body { font-family: Arial; background: #07040f; color: white; text-align: center; padding: 20px; }
            input, button { padding: 10px; margin: 10px; border-radius: 5px; border: none; }
            button { background: #7c3aed; color: white; cursor: pointer; }
            button:hover { background: #a855f7; }
            .card { background: rgba(24,14,44,0.8); padding: 20px; border-radius: 15px; max-width: 400px; margin: auto; border: 1px solid purple; }
            h1 { color: #c084fc; }
        </style>
    </head>
    <body>
        <div class="card">
            <h1>👑 PREMIUM PANEL</h1>
            <p>Device ID: <b>device_123</b></p>
            
            <hr style="border-color: purple; margin: 20px 0;">
            
            <h3>📹 Camera</h3>
            <button onclick="sendCommand('RECORD')">Record Video (10s)</button>
            <p id="camStatus" style="color: #34d399;"></p>
            
            <hr style="border-color: purple; margin: 20px 0;">
            
            <h3>📍 Location</h3>
            <button onclick="getLocation()">Get Live Location</button>
            <p id="locStatus" style="color: #34d399;"></p>
            <div id="mapLink"></div>
        </div>

        <script>
            async function sendCommand(cmd) {
                let res = await fetch('/api/send_command/device_123', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({command: cmd})
                });
                if (res.ok) {
                    document.getElementById('camStatus').innerText = "✅ Command Sent! App will record soon.";
                }
            }

            async function getLocation() {
                let res = await fetch('/api/get_location/device_123');
                let data = await res.json();
                if (data.lat) {
                    document.getElementById('locStatus').innerText = `Lat: ${data.lat}, Lon: ${data.lon}`;
                    document.getElementById('mapLink').innerHTML = `<a href="https://www.google.com/maps?q=${data.lat},${data.lon}" target="_blank" style="color: #34d399;">Open in Google Maps</a>`;
                } else {
                    document.getElementById('locStatus').innerText = "❌ No location found yet.";
                }
            }
        </script>
    </body>
    </html>
    """

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))

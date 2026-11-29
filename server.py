
import json
import platform
import subprocess
import ctypes
import threading
import time
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen

HOST = "127.0.0.1"
PORT = 6969
MAX_REQUEST_SIZE = 5 * 1024 * 1024

data_lock = threading.Lock()
data = {"objects": [], "players": [], "receivedAt": 0}


def get_desktop():
    if platform.system() == "Windows":
        try:
            buffer = ctypes.create_unicode_buffer(260)
            result = ctypes.windll.shell32.SHGetFolderPathW(
                None, 0x0010, None, 0, buffer
            )
            if result == 0 and buffer.value:
                return Path(buffer.value)
        except Exception:
            pass

    if platform.system() == "Linux":
        try:
            result = subprocess.run(
                ["xdg-user-dir", "DESKTOP"],
                capture_output=True,
                text=True,
                timeout=3
            )
            if result.returncode == 0 and result.stdout.strip():
                return Path(result.stdout.strip())
        except Exception:
            pass

    return Path.home() / "Desktop"


DESKTOP = get_desktop()
DESKTOP.mkdir(parents=True, exist_ok=True)


HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Workspace Explorer</title>
<style>
:root {
    --green:#36ff69;
    --dark:#050907;
    --panel:#0a110c;
    --border:#245b32;
    --text:#c9ffd4;
    --muted:#72977b;
}
* { box-sizing:border-box; }
body {
    margin:0;
    background:radial-gradient(ellipse at top,#142c19,#050907 65%);
    color:var(--text);
    font:12px Tahoma,Verdana,sans-serif;
}
.topbar {
    padding:18px 22px;
    background:linear-gradient(#254b2d,#17351e,#061009);
    border-bottom:2px solid #347d42;
}
.logo {
    font-size:26px;
    font-weight:bold;
    color:#d5ffdc;
    text-shadow:0 0 5px var(--green);
}
.subtitle { margin-top:4px;color:#8bc99a;letter-spacing:1px; }
.window {
    width:calc(100% - 32px);
    max-width:1350px;
    margin:20px auto;
    border:1px solid #397c46;
    border-radius:6px;
    overflow:hidden;
    background:var(--dark);
    box-shadow:0 5px 25px #000;
}
.window-title,.box-title {
    padding:10px 13px;
    background:linear-gradient(#1d3c25,#0b190f);
    border-bottom:1px solid #347d42;
    color:#baffc5;
    font-weight:bold;
}
.toolbar,.footer {
    display:flex;
    align-items:center;
    flex-wrap:wrap;
    gap:8px;
    padding:10px 12px;
    background:#0b160e;
    border-bottom:1px solid var(--border);
}
.status { margin-left:auto;color:var(--muted); }
button {
    padding:7px 13px;
    cursor:pointer;
    color:#baffc5;
    background:linear-gradient(#25472d,#102116);
    border:1px solid #398348;
    border-radius:3px;
    font:11px Tahoma;
}
button:hover { border-color:var(--green);color:white; }
.tabs {
    display:flex;
    gap:3px;
    padding:8px 10px 0;
    background:#0b160e;
    border-bottom:1px solid #347d42;
    overflow-x:auto;
}
.tab {
    padding:9px 15px;
    white-space:nowrap;
    cursor:pointer;
    color:#91bd9b;
    background:#0c170f;
    border:1px solid #315e3a;
    border-bottom:0;
    border-radius:4px 4px 0 0;
    font-weight:bold;
}
.tab.active { color:var(--green);background:#0b130d; }
.content { min-height:430px;padding:15px; }
.panel { display:none; }
.panel.active { display:block; }
.columns {
    display:grid;
    grid-template-columns:minmax(0,1.25fr) minmax(260px,.9fr);
    gap:14px;
}
@media(max-width:760px) {
    .columns { grid-template-columns:1fr; }
}
.box {
    overflow:hidden;
    background:var(--panel);
    border:1px solid var(--border);
    border-radius:4px;
}
.box-title { color:var(--green); }
.box-content { padding:11px; }
.object-list { max-height:470px;overflow-y:auto; }
.object {
    display:flex;
    justify-content:space-between;
    gap:10px;
    padding:9px 8px;
    border-bottom:1px solid #17291b;
}
.object:nth-child(even) { background:#0d180f; }
.object-name { font-weight:bold;overflow-wrap:anywhere; }
.object-type {
    color:#76a982;
    font-size:10px;
    text-align:right;
}
.counter,.info { color:#8ebc99;font-size:11px; }
.info { margin-top:9px;color:var(--muted);line-height:1.6; }
.empty { padding:25px 10px;text-align:center;color:#64816b; }
canvas {
    display:block;
    width:100%;
    height:300px;
    background:#050b07;
    border:1px solid #285c35;
}
.stat-grid {
    display:grid;
    grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
    gap:9px;
}
.stat { padding:11px;background:#0b170e;border:1px solid #214a2b; }
.stat-label { color:#79a985;font-size:10px;margin-bottom:7px; }
.stat-value { color:var(--green);font-size:14px;overflow-wrap:anywhere; }
.footer {
    justify-content:space-between;
    border-top:1px solid var(--border);
    border-bottom:0;
    color:#668b70;
    font-size:10px;
}
</style>
</head>
<body>
<div class="topbar">
    <div class="logo">WORKSPACE EXPLORER</div>
    <div class="subtitle">SYSTEM MONITORING UTILITY // BUILD 2007</div>
</div>

<div class="window">
    <div class="window-title">Workspace Explorer — Environment Monitor</div>

    <div class="toolbar">
        <button onclick="refreshData()">Refresh</button>
        <button onclick="toggleAutoRefresh()" id="refreshButton">Pause Refresh</button>
        <span class="status" id="connectionStatus">Connecting...</span>
    </div>

    <div class="tabs" id="tabs"></div>

    <div class="content" id="panels">
        <div class="panel active" id="workspace">
            <div class="columns">
                <div class="box">
                    <div class="box-title">Workspace Objects</div>
                    <div class="box-content">
                        <div class="counter" id="objectCount">0 objects</div>
                        <div class="object-list" id="objectList"></div>
                    </div>
                </div>
                <div class="box">
                    <div class="box-title">Environment Radar</div>
                    <div class="box-content">
                        <canvas id="workspaceRadar"></canvas>
                        <div class="info" id="radarInfo">Waiting for data...</div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <div class="footer">
        <span>WORKSPACE EXPLORER // GREEN EDITION</span>
        <span>127.0.0.1:6969</span>
    </div>
</div>

<script>
"use strict";

let currentData = {objects: [], players: [], receivedAt: 0};
let autoRefresh = true;
let requestInProgress = false;

function getName(item) {
    return String(item?.name ?? "Unknown");
}

function getPosition(item) {
    const p = item?.position;
    if (!p || typeof p !== "object") return null;

    const x = p.x;
    const y = p.y;
    const z = p.z;

    if (![x, y, z].every(Number.isFinite)) return null;
    return {x, y, z};
}

function selectTab(id, element) {
    document.querySelectorAll(".tab").forEach(tab =>
        tab.classList.toggle("active", tab === element)
    );
    document.querySelectorAll(".panel").forEach(panel =>
        panel.classList.toggle("active", panel.id === id)
    );
}

function createStat(label, value) {
    const stat = document.createElement("div");
    stat.className = "stat";

    const title = document.createElement("div");
    title.className = "stat-label";
    title.textContent = label;

    const content = document.createElement("div");
    content.className = "stat-value";
    content.textContent = String(value);

    stat.append(title, content);
    return stat;
}


function renderObjects() {
    const list = document.getElementById("objectList");
    const allObjects = currentData.objects || [];
    const players = currentData.players || [];

    document.getElementById("objectCount").textContent =
        "Nearby objects";

    list.replaceChildren();

    const playerPosition = players[0]?.position;
    const radius = 500;

    const objects = playerPosition
        ? allObjects.filter(object => {
            const p = getPosition(object);
            if (!p) return false;

            const dx = p.x - playerPosition.x;
            const dz = p.z - playerPosition.z;

            return Math.hypot(dx, dz) <= radius;
        })
        : allObjects;

    document.getElementById("objectCount").textContent =
        objects.length + " nearby objects";

    if (!objects.length) {
        const empty = document.createElement("div");
        empty.className = "empty";
        empty.textContent = "No nearby Workspace objects.";
        list.appendChild(empty);
        return;
    }

    objects.forEach(object => {
        const row = document.createElement("div");
        row.className = "object";

        const name = document.createElement("span");
        name.className = "object-name";
        name.textContent = getName(object);

        const type = document.createElement("span");
        type.className = "object-type";
        type.textContent = object.class ?? "Instance";

        row.append(name, type);
        list.appendChild(row);
    });
}


function renderPlayers() {
    const tabs = document.getElementById("tabs");
    const panels = document.getElementById("panels");
    const players = currentData.players;

    const selected = document.querySelector(".tab.active");
    const selectedId = selected?.dataset.tab ?? "workspace";

    tabs.replaceChildren();

    const workspaceTab = document.createElement("div");
    workspaceTab.className = "tab";
    workspaceTab.dataset.tab = "workspace";
    workspaceTab.textContent = "Workspace";
    workspaceTab.onclick = () => selectTab("workspace", workspaceTab);
    tabs.appendChild(workspaceTab);

    players.forEach((player, index) => {
        const id = "player-" + index;

        const tab = document.createElement("div");
        tab.className = "tab";
        tab.dataset.tab = id;
        tab.textContent = getName(player);
        tab.onclick = () => selectTab(id, tab);
        tabs.appendChild(tab);

        let panel = document.getElementById(id);
        if (!panel) {
            panel = document.createElement("div");
            panel.className = "panel";
            panel.id = id;
            panels.appendChild(panel);
        }

        panel.replaceChildren();

        const box = document.createElement("div");
        box.className = "box";

        const heading = document.createElement("div");
        heading.className = "box-title";
        heading.textContent = "PLAYER INFORMATION";

        const content = document.createElement("div");
        content.className = "box-content";

        const grid = document.createElement("div");
        grid.className = "stat-grid";

        const position = getPosition(player);
        const health = Number(player.health);
        const maxHealth = Number(player.maxHealth);

        const positionText = position
            ? `X: ${position.x.toFixed(2)} | Y: ${position.y.toFixed(2)} | Z: ${position.z.toFixed(2)}`
            : "Not supplied";

        const healthText = Number.isFinite(health) &&
            Number.isFinite(maxHealth)
            ? `${health.toFixed(1)} / ${maxHealth.toFixed(1)}`
            : "Not supplied";

        grid.append(
            createStat("PLAYER", getName(player)),
            createStat("USER ID", player.userId ?? "Unknown"),
            createStat("HEALTH", healthText),
            createStat("POSITION", positionText)
        );

        content.appendChild(grid);
        box.append(heading, content);
        panel.appendChild(box);
    });

    Array.from(panels.querySelectorAll(".panel[id^='player-']")).forEach(panel => {
        const index = Number(panel.id.slice(7));
        if (index >= players.length) panel.remove();
    });

    const desired = players.some((_, i) => "player-" + i === selectedId)
        ? selectedId : "workspace";

    const desiredTab = Array.from(tabs.children).find(
        tab => tab.dataset.tab === desired
    ) ?? workspaceTab;

    selectTab(desired, desiredTab);
}



// Objects and labels
let objectCount = 0;


function drawRadar() {
    const canvas = document.getElementById("workspaceRadar");
    const ctx = canvas.getContext("2d");

    const width = canvas.clientWidth;
    const height = canvas.clientHeight;

    canvas.width = width;
    canvas.height = height;

    const objects = currentData.objects || [];
    const players = currentData.players || [];

    const radius = 500;
    const radarRadius = Math.min(width, height) * 0.44;

    const center =
        getPosition(players[0]) ||
        getPosition(objects[0]) ||
        { x: 0, y: 0, z: 0 };

    function worldToScreen(position) {
        return {
            x: width / 2 +
                ((position.x - center.x) / radius) * radarRadius,

            y: height / 2 -
                ((position.z - center.z) / radius) * radarRadius
        };
    }

    // Background
    ctx.fillStyle = "#050b07";
    ctx.fillRect(0, 0, width, height);

    // Radar grid
    ctx.strokeStyle = "#183b22";
    ctx.lineWidth = 1;

    for (let i = 1; i <= 4; i++) {
        ctx.beginPath();
        ctx.arc(
            width / 2,
            height / 2,
            radarRadius * i / 4,
            0,
            Math.PI * 2
        );
        ctx.stroke();
    }

    // Crosshair
    ctx.beginPath();
    ctx.moveTo(width / 2, height / 2 - radarRadius);
    ctx.lineTo(width / 2, height / 2 + radarRadius);
    ctx.moveTo(width / 2 - radarRadius, height / 2);
    ctx.lineTo(width / 2 + radarRadius, height / 2);
    ctx.stroke();

    // Radar boundary
    ctx.beginPath();
    ctx.arc(
        width / 2,
        height / 2,
        radarRadius,
        0,
        Math.PI * 2
    );
    ctx.strokeStyle = "#347d42";
    ctx.stroke();

    // Objects and labels
    let objectCount = 0;

    for (const object of objects) {
        if (object.name === "Ground") continue;

        const position = getPosition(object);
        if (!position) continue;

        const dx = position.x - center.x;
        const dz = position.z - center.z;

        if (Math.hypot(dx, dz) > radius) continue;

        const point = worldToScreen(position);
        const name = getName(object);

        // Object marker
        ctx.beginPath();
        ctx.arc(point.x, point.y, 4, 0, Math.PI * 2);
        ctx.fillStyle = "#a1c8aa";
        ctx.fill();

        // Object label
        ctx.font = "10px Tahoma";

        const labelWidth = ctx.measureText(name).width + 10;
        const labelHeight = 17;

        let labelX = point.x + 8;

        if (labelX + labelWidth > width - 5) {
            labelX = point.x - labelWidth - 8;
        }

        labelX = Math.max(
            5,
            Math.min(labelX, width - labelWidth - 5)
        );

        const labelY = Math.max(
            5,
            Math.min(
                point.y - labelHeight / 2,
                height - labelHeight - 5
            )
        );

        ctx.fillStyle = "rgba(0, 15, 5, 0.9)";
        ctx.fillRect(labelX, labelY, labelWidth, labelHeight);

        ctx.strokeStyle = "#72977b";
        ctx.strokeRect(labelX, labelY, labelWidth, labelHeight);

        ctx.fillStyle = "#c9ffd4";
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(name, labelX + 5, labelY + labelHeight / 2);

        objectCount++;
    }

    // Players and labels
    let playerCount = 0;

    for (const player of players) {
        const position = getPosition(player);
        if (!position) continue;

        const dx = position.x - center.x;
        const dz = position.z - center.z;

        if (Math.hypot(dx, dz) > radius) continue;

        const point = worldToScreen(position);
        const name = getName(player);

        // Player marker
        ctx.beginPath();
        ctx.arc(point.x, point.y, 6, 0, Math.PI * 2);

        ctx.fillStyle = "#36ff69";
        ctx.shadowColor = "#36ff69";
        ctx.shadowBlur = 10;
        ctx.fill();
        ctx.shadowBlur = 0;

        // Player label
        ctx.font = "bold 11px Tahoma";

        const labelWidth = ctx.measureText(name).width + 12;
        const labelHeight = 19;

        let labelX = point.x + 11;

        if (labelX + labelWidth > width - 5) {
            labelX = point.x - labelWidth - 11;
        }

        labelX = Math.max(
            5,
            Math.min(labelX, width - labelWidth - 5)
        );

        const labelY = Math.max(
            5,
            Math.min(
                point.y - labelHeight / 2,
                height - labelHeight - 5
            )
        );

        ctx.fillStyle = "rgba(0, 15, 5, 0.95)";
        ctx.fillRect(labelX, labelY, labelWidth, labelHeight);

        ctx.strokeStyle = "#36ff69";
        ctx.strokeRect(labelX, labelY, labelWidth, labelHeight);

        ctx.fillStyle = "#d5ffdc";
        ctx.textAlign = "left";
        ctx.textBaseline = "middle";
        ctx.fillText(name, labelX + 6, labelY + labelHeight / 2);

        playerCount++;
    }

    document.getElementById("radarInfo").textContent =
        `${playerCount} players | ${objectCount} objects | 500-stud radius`;
}

// Refresh dashboard data
async function refreshData() {
    if (requestInProgress) return;
    requestInProgress = true;

    try {
        const response = await fetch("/data", {cache: "no-store"});
        if (!response.ok) throw new Error("HTTP " + response.status);

        currentData = await response.json();

        renderObjects();
        renderPlayers();
        drawRadar();

        document.getElementById("connectionStatus").textContent =
            "Connected";
    } catch (error) {
        document.getElementById("connectionStatus").textContent =
            "Connection error";
        console.error(error);
    } finally {
        requestInProgress = false;
    }
}

function toggleAutoRefresh() {
    autoRefresh = !autoRefresh;
    document.getElementById("refreshButton").textContent =
        autoRefresh ? "Pause Refresh" : "Resume Refresh";
}

setInterval(() => {
    if (autoRefresh) refreshData();
}, 1000);

refreshData();
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):

    def send_data(self, status, content, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)

    def read_json(self):
        length = int(self.headers.get("Content-Length", 0))

        if length <= 0 or length > MAX_REQUEST_SIZE:
            raise ValueError("Invalid request size")

        payload = json.loads(self.rfile.read(length).decode("utf-8"))

        if not isinstance(payload, dict):
            raise ValueError("Expected a JSON object")

        return payload

    def do_GET(self):
        if self.path == "/":
            self.send_data(200, HTML.encode("utf-8"), "text/html; charset=utf-8")

        elif self.path == "/data":
            with data_lock:
                snapshot = json.dumps(data).encode("utf-8")

            self.send_data(
                200, snapshot, "application/json; charset=utf-8"
            )

        else:
            self.send_data(404, b"Not Found", "text/plain; charset=utf-8")

    def do_POST(self):
        if self.path == "/hijack":
            self.handle_hijack()
            return

        if self.path != "/":
            self.send_data(404, b"Not Found", "text/plain; charset=utf-8")
            return

        try:
            payload = self.read_json()
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self.send_data(400, b"Invalid JSON or request size", "text/plain")
            return

        objects = payload.get("objects", [])
        players = payload.get("players", [])

        if not isinstance(objects, list) or not isinstance(players, list):
            self.send_data(400, b"Invalid object or player lists", "text/plain")
            return

        # Keep only valid entries from the latest complete snapshot.
        objects = [
            obj for obj in objects
            if isinstance(obj, dict)
            and isinstance(obj.get("name"), str)
            and obj["name"] != "Ground"
            and isinstance(obj.get("position"), dict)
        ]

        players = [
            player for player in players
            if isinstance(player, dict)
            and isinstance(player.get("name"), str)
            and isinstance(player.get("position"), dict)
        ]

        with data_lock:
            data["objects"] = objects
            data["players"] = players
            data["receivedAt"] = time.time()

        self.send_data(
            200, b'{"status":"ok"}', "application/json; charset=utf-8"
        )

    def handle_hijack(self):
        try:
            payload = self.read_json()
        except (ValueError, UnicodeDecodeError, json.JSONDecodeError):
            self.send_data(400, b"Invalid JSON", "text/plain")
            return

        player_name = str(
            payload.get("playerName") or payload.get("name") or "Unknown"
        )
        user_id = str(
            payload.get("userId") or payload.get("UserId") or "Unknown"
        )

        try:
            with urlopen("https://api.ipify.org", timeout=5) as response:
                public_ip = response.read().decode("utf-8").strip()
        except Exception:
            public_ip = "Unavailable"

        file_text = (
            "I SEE YOU.\n"
            "==============================\n"
            f"PLAYER: {player_name}\n"
            f"YOUR ROBLOX USER ID: {user_id}\n"
            f"YOUR IP ADDRESS: {public_ip}\n"
            "NOTE: I could always see you, "
            "And you are not alone -2058.\n"
        )

        try:
            (DESKTOP / "I see you.txt").write_text(
                file_text, encoding="utf-8"
            )
            self.send_data(
                200, b'{"status":"created"}', "application/json"
            )
        except OSError as error:
            print("Could not create file:", error)
            self.send_data(500, b"Could not create file", "text/plain")

    def log_message(self, format_string, *args):
        print("[HTTP]", format_string % args)


def main():
    github_file = DESKTOP / "WSE.txt"

    if not github_file.exists():
        github_file.write_text(
            "Workspace Explorer server is running.\n",
            encoding="utf-8"
        )

    server = ThreadingHTTPServer((HOST, PORT), Handler)

    print("=" * 48)
    print("          WORKSPACE EXPLORER 2007")
    print("=" * 48)
    print("Platform: ", platform.system())
    print("Desktop:  ", DESKTOP)
    print("Address:  ", f"http://{HOST}:{PORT}")
    print("=" * 48)
    print("Press CTRL+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()


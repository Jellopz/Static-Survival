from pathlib import Path

desktop = Path.home() / "Desktop"
desktop.mkdir(exist_ok=True)

(desktop / "GitHub.txt").write_text(
    "This project was coded by AI and modeled by a human. Please do not think this project is AI slop as it was just a simple project. Orginal link to source: https://github.com/Jellopz/Static-Survival",
    encoding="utf-8"
)

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json

data = {"objects": [], "players": []}

HTML = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Workspace Explorer</title>
<style>
* { box-sizing: border-box; }
body {
    margin: 0;
    padding: 24px;
    background: #111318;
    color: #e5e7eb;
    font-family: monospace;
}
h2 { color: #8ab4ff; }
.tabs {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
    border-bottom: 1px solid #303541;
    margin: 20px 0;
}
.tab {
    background: #20242d;
    color: #aaa;
    border: 0;
    padding: 12px 18px;
    cursor: pointer;
}
.tab.active {
    background: #303d55;
    color: white;
}
.panel { display: none; }
.panel.active { display: block; }
#status { color: #65d98b; margin: 12px 0; }
.entry {
    display: flex;
    justify-content: space-between;
    gap: 20px;
    padding: 9px 12px;
    border-bottom: 1px solid #292d36;
}
.name { color: #e5e7eb; }
.coords { color: #8ab4ff; }
.path { color: #858b98; font-size: 11px; }
.map-layout {
    display: flex;
    flex-wrap: wrap;
    gap: 24px;
    align-items: flex-start;
}
canvas {
    width: min(600px, 100%);
    height: auto;
    background: #171b23;
    border: 1px solid #343b49;
    border-radius: 6px;
}
.map-info {
    min-width: 230px;
    flex: 1;
}
.map-info h3 { color: #8ab4ff; }
.map-info div {
    padding: 7px 0;
    border-bottom: 1px solid #292d36;
}
.muted { color: #858b98; }
</style>
</head>
<body>

<h2>Workspace Explorer</h2>
<div id="status">Waiting for Roblox...</div>

<div class="tabs">
    <button class="tab active" data-tab="workspace">Workspace</button>
    <div id="playerTabs" style="display:flex;gap:8px;flex-wrap:wrap"></div>
</div>

<div id="workspace" class="panel active">
    <h3>Workspace Objects</h3>
    <div id="objects"></div>
</div>

<div id="maps"></div>

<script>
let currentTab = "workspace";
let latestData = {objects: [], players: []};

function selectTab(id) {
    currentTab = id;

    document.querySelectorAll(".tab").forEach(t => {
        t.classList.toggle("active", t.dataset.tab === id);
    });

    document.querySelectorAll(".panel").forEach(p => {
        p.classList.toggle("active", p.id === id);
    });
}

document.querySelector('[data-tab="workspace"]')
    .addEventListener("click", () => selectTab("workspace"));

function element(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
}

function drawMap(canvas, player) {
    const ctx = canvas.getContext("2d");
    const size = 600;
    const center = size / 2;
    const scale = size / 1000;

    ctx.clearRect(0, 0, size, size);
    ctx.fillStyle = "#171b23";
    ctx.fillRect(0, 0, size, size);

    // Range circles
    for (const radius of [100, 250, 500]) {
        ctx.beginPath();
        ctx.arc(center, center, radius * scale, 0, Math.PI * 2);
        ctx.strokeStyle = "#343b49";
        ctx.lineWidth = 1;
        ctx.stroke();
    }

    // Grid
    for (let i = -500; i <= 500; i += 100) {
        const p = center + i * scale;

        ctx.strokeStyle = i === 0 ? "#64748b" : "#252b35";
        ctx.beginPath();
        ctx.moveTo(p, 0);
        ctx.lineTo(p, size);
        ctx.stroke();

        ctx.beginPath();
        ctx.moveTo(0, p);
        ctx.lineTo(size, p);
        ctx.stroke();
    }

    ctx.fillStyle = "#858b98";
    ctx.font = "11px monospace";
    ctx.fillText("-500", 5, center - 5);
    ctx.fillText("500", size - 35, center - 5);
    ctx.fillText("X", size - 17, center - 10);
    ctx.fillText("Z", center + 8, size - 8);

    // Objects
    for (const obj of player.nearby) {
        const dx = (obj.x - player.x) * scale;
        const dz = (obj.z - player.z) * scale;
        const x = center + dx;
        const y = center + dz;

        ctx.fillStyle = "#f0b45d";
        ctx.beginPath();
        ctx.arc(x, y, 4, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = "#e5e7eb";
        ctx.font = "10px monospace";
        ctx.fillText(obj.name, x + 7, y - 6);
    }

    // Player at centre
    ctx.fillStyle = "#65d98b";
    ctx.beginPath();
    ctx.arc(center, center, 7, 0, Math.PI * 2);
    ctx.fill();

    ctx.strokeStyle = "#65d98b";
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(center, center, 13, 0, Math.PI * 2);
    ctx.stroke();
}

function render() {
    const playerTabs = document.getElementById("playerTabs");
    const maps = document.getElementById("maps");

    playerTabs.replaceChildren();

    const validIds = new Set(["workspace"]);

    for (const player of latestData.players) {
        const id = "player_" + player.userId;
        validIds.add(id);

        const tab = element("button", "tab", player.name);
        tab.dataset.tab = id;
        tab.addEventListener("click", () => selectTab(id));
        playerTabs.appendChild(tab);

        let panel = document.getElementById(id);

        if (!panel) {
            panel = element("div", "panel");
            panel.id = id;
            maps.appendChild(panel);
        }

        panel.replaceChildren();

        const heading = element("h3", "", player.name + "'s Radar");
        const layout = element("div", "map-layout");
        const canvas = document.createElement("canvas");

        canvas.width = 600;
        canvas.height = 600;

        const info = element("div", "map-info");
        info.appendChild(element("h3", "", "Nearby Objects"));
        info.appendChild(element("div", "muted",
            player.nearby.length + " objects within 500 studs"));

        for (const obj of player.nearby) {
            info.appendChild(element("div", "", 
                obj.name + " (" + obj.distance.toFixed(1) + " studs)"));

            info.appendChild(element("div", "muted",
                "X: " + obj.x.toFixed(2) +
                " Y: " + obj.y.toFixed(2) +
                " Z: " + obj.z.toFixed(2)));
        }

        drawMap(canvas, player);

        layout.append(canvas, info);
        panel.append(heading, layout);
    }

    for (const panel of [...maps.children]) {
        if (!validIds.has(panel.id)) panel.remove();
    }

    if (!validIds.has(currentTab)) selectTab("workspace");

    document.querySelectorAll(".tab").forEach(t => {
        t.classList.toggle("active", t.dataset.tab === currentTab);
    });

    document.querySelectorAll(".panel").forEach(p => {
        p.classList.toggle("active", p.id === currentTab);
    });

    const objects = document.getElementById("objects");
    objects.replaceChildren();

    for (const obj of latestData.objects) {
        const entry = element("div", "entry");
        const left = element("div");
        left.appendChild(element("div", "name",
            obj.name + " [" + obj.class + "]"));
        left.appendChild(element("div", "path", obj.path));

        entry.appendChild(left);
        entry.appendChild(element("div", "coords",
            obj.position || "No position"));
        objects.appendChild(entry);
    }
}

async function update() {
    try {
        const response = await fetch("/data");
        latestData = await response.json();

        document.getElementById("status").textContent =
            "Connected | " + latestData.objects.length +
            " workspace objects | " + latestData.players.length + " players";

        render();
    } catch {
        document.getElementById("status").textContent =
            "Waiting for Roblox...";
    }
}

setInterval(update, 1000);
update();
</script>
</body>
</html>
"""

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/data":
            content = json.dumps(data).encode()
            content_type = "application/json"
        else:
            content = HTML.encode()
            content_type = "text/html; charset=utf-8"

        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def do_POST(self):
        global data

        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length))

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, *args):
        pass

print("Workspace Explorer: http://127.0.0.1:6969")
ThreadingHTTPServer(("127.0.0.1", 6969), Handler).serve_forever()

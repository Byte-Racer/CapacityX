from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs
import json, random, time

state = {
    "mode": "menu",
    "busVoltage": 3.95,
    "batteryVoltage": 4.10,
    "currentmA": 0.0,
    "power_mW": 0.0,
    "temperatureC": 30.0,
    "capacitymAh": 0.0,
    "energyWh": 0.0,
    "soc": 92.0,
    "relayOn": False,
    "dischargeOn": False,
    "ina219OK": True,
    "batteryDetected": True
}

last = time.time()

def tick():
    global last
    now = time.time()
    dt_h = (now - last) / 3600.0
    last = now

    m = state["mode"]
    if m == "discharge":
        state["currentmA"] = random.uniform(120, 350)
        state["busVoltage"] = max(3.1, state["busVoltage"] - random.uniform(0.0005, 0.003))
        state["batteryVoltage"] = max(3.0, state["batteryVoltage"] - random.uniform(0.0005, 0.002))
        state["power_mW"] = state["busVoltage"] * state["currentmA"]
        state["capacitymAh"] += state["currentmA"] * dt_h
        state["energyWh"] += state["busVoltage"] * (state["currentmA"]/1000.0) * dt_h
        state["soc"] = max(0.0, state["soc"] - random.uniform(0.02, 0.12))
    elif m == "charge":
        state["currentmA"] = random.uniform(80, 250)
        state["busVoltage"] = min(4.2, state["busVoltage"] + random.uniform(0.0003, 0.0015))
        state["batteryVoltage"] = min(4.2, state["batteryVoltage"] + random.uniform(0.0005, 0.002))
        state["power_mW"] = state["busVoltage"] * state["currentmA"]
        state["soc"] = min(100.0, state["soc"] + random.uniform(0.02, 0.08))
    elif m == "analyze":
        state["currentmA"] = random.uniform(-20, 20)
        state["power_mW"] = state["busVoltage"] * state["currentmA"]
    else:
        state["currentmA"] = 0.0
        state["power_mW"] = 0.0

    state["temperatureC"] = max(22.0, min(58.0, state["temperatureC"] + random.uniform(-0.2, 0.35)))

class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(204, b"", "text/plain")

    def do_GET(self):
        if self.path == "/":
            with open("dashboard.html", "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
            return
        if self.path == "/data":
            tick()
            self._send(200, json.dumps(state).encode(), "application/json")
            return
        self._send(404, b"Not found", "text/plain")

    def do_POST(self):
        if self.path != "/control":
            self._send(404, b"Not found", "text/plain")
            return
        n = int(self.headers.get("Content-Length", "0"))
        body = self.rfile.read(n).decode()
        mode = parse_qs(body).get("mode", [""])[0].lower()

        if mode in ("analyze", "charge", "discharge", "menu", "stop"):
            if mode == "stop":
                mode = "menu"
            state["mode"] = mode
            state["relayOn"] = mode in ("charge", "discharge", "analyze")
            state["dischargeOn"] = mode == "discharge"
            self._send(200, b'{"ok":true}', "application/json")
        else:
            self._send(400, b'{"ok":false,"error":"invalid mode"}', "application/json")

if __name__ == "__main__":
    print("Open: http://127.0.0.1:8081")
    HTTPServer(("127.0.0.1", 8081), H).serve_forever()

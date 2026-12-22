import ctypes, datetime, json, os, sqlite3, sys, urllib.parse, urllib.request, webbrowser
import psutil

DATA = os.path.join(os.getenv("LOCALAPPDATA") or os.path.expanduser("~"), "JARVIS")
os.makedirs(DATA, exist_ok=True)
MODEL = "qwen3.5:4b"
APPS = {"chrome": "chrome.exe", "edge": "msedge.exe", "firefox": "firefox.exe",
        "vs code": "Code.exe", "visual studio code": "Code.exe", "terminal": "wt.exe",
        "spotify": "spotify:", "calculator": "calc.exe", "notepad": "notepad.exe",
        "file explorer": "explorer.exe", "word": "winword.exe", "excel": "excel.exe"}
KEYS = {"mute": 0xAD, "unmute": 0xAD, "volume down": 0xAE, "volume up": 0xAF,
        "next track": 0xB0, "previous track": 0xB1, "play": 0xB3, "pause": 0xB3}

def db(sql, args=()):
    con = sqlite3.connect(os.path.join(DATA, "memory.db"))
    try:
        with con:
            con.execute("CREATE TABLE IF NOT EXISTS memory(id INTEGER PRIMARY KEY, text TEXT)")
            return con.execute(sql, args).fetchall()
    finally:
        con.close()

def get_json(url, body=None, timeout=15):
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(url, data, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)

def weather(city):
    q = urllib.parse.quote(city)
    found = get_json(f"https://geocoding-api.open-meteo.com/v1/search?count=1&name={q}").get("results")
    if not found:
        return f"I could not find {city}, Sir."
    p = found[0]
    c = get_json("https://api.open-meteo.com/v1/forecast?current=temperature_2m,"
                 "relative_humidity_2m,wind_speed_10m"
                 f"&latitude={p['latitude']}&longitude={p['longitude']}")["current"]
    return (f"{p['name']}: {c['temperature_2m']}°C, humidity {c['relative_humidity_2m']}%, "
            f"wind {c['wind_speed_10m']} km/h.")

class Api:
    def __init__(self):
        self._history = []

    def vitals(self):
        b = psutil.sensors_battery()
        return {"cpu": psutil.cpu_percent(), "ram": psutil.virtual_memory().percent,
                "battery": b.percent if b else None, "charging": bool(b and b.power_plugged)}

    def memories(self):
        return db("SELECT id, text FROM memory ORDER BY id DESC")

    def forget(self, mid):
        db("DELETE FROM memory WHERE id=?", (mid,))

    def send(self, text):
        try:
            return self._route(text.strip())
        except Exception as e:
            return f"That failed, Sir: {e}"

    def _route(self, text):
        t = text.lower().rstrip(".?!")
        if t.startswith("jarvis"):
            t = t[6:].lstrip(" ,")
        if t in ("", "are you there"):
            return "Always, Sir. How may I assist you?"
        if t.startswith(("open ", "launch ")):
            name = t.split(" ", 1)[1]
            if name not in APPS:
                return f"{name} is not on my approved list, Sir."
            os.startfile(APPS[name])
            return f"Opening {name}, Sir."
        if t in KEYS:
            for flag in (0, 2):
                ctypes.windll.user32.keybd_event(KEYS[t], 0, flag, 0)
            return f"Sent the {t} key, Sir."
        if t == "what time is it":
            return datetime.datetime.now().strftime("It is %I:%M %p, Sir.")
        if t in ("battery", "show battery percentage", "system status"):
            v = self.vitals()
            batt = "not detected" if v["battery"] is None else f"{v['battery']}%"
            return f"CPU {v['cpu']}%, memory {v['ram']}%, battery {batt}."
        if t.startswith("remember "):
            fact = text[text.lower().index("remember ") + 9:]
            db("INSERT INTO memory(text) VALUES(?)", (fact,))
            return "Saved to memory, Sir."
        if t.startswith("weather in "):
            return weather(t[11:])
        if t.startswith("search "):
            webbrowser.open("https://duckduckgo.com/?q=" + urllib.parse.quote(t[7:]))
            return "Searching, Sir."
        return self._ask(text)

    def _ask(self, text):
        facts = "; ".join(m[1] for m in self.memories()[:30])
        system = ("You are JARVIS, a calm, concise, slightly witty assistant. Call the user Sir. "
                  "You cannot perform actions from chat, so never claim you did. "
                  f"Saved facts: {facts}")
        msgs = [{"role": "system", "content": system}, *self._history[-10:],
                {"role": "user", "content": text}]
        try:
            reply = get_json("http://127.0.0.1:11434/api/chat",
                             {"model": MODEL, "messages": msgs, "stream": False, "think": False},
                             180)["message"]["content"]
        except OSError:
            return f"I cannot reach the AI model. Install Ollama, then run: ollama pull {MODEL}"
        self._history += [msgs[-1], {"role": "assistant", "content": reply}]
        return reply

def main():
    import webview
    api = Api()
    if "--selftest" in sys.argv:
        ok = "Always" in api.send("Jarvis") and "cpu" in api.vitals() and api.memories() is not None
        sys.exit(0 if ok else 1)
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    webview.create_window("J.A.R.V.I.S.", os.path.join(base, "ui.html"), js_api=api,
                          width=1280, height=740, background_color="#030B16")
    webview.start()

if __name__ == "__main__":
    main()

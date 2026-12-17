"""Local grading app for the 20-prospect pilot.  python3 research/pilot20/app/serve.py  ->  http://localhost:8020"""
import json, sys, time
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
APP = Path(__file__).resolve().parent; PILOT = APP.parent; GRADES = PILOT / "grades.json"
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8020
class H(SimpleHTTPRequestHandler):
    def __init__(self, *a, **k): super().__init__(*a, directory=str(APP), **k)
    def _json(self, obj, code=200):
        b = json.dumps(obj, ensure_ascii=False).encode(); self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/api/data": return self._json(json.load(open(PILOT / "results.json")))
        if self.path == "/api/costs": return self._json(json.load(open(PILOT / "costs.json")))
        if self.path == "/api/grades": return self._json(json.load(open(GRADES)) if GRADES.exists() else {})
        return super().do_GET()
    def do_POST(self):
        if self.path != "/api/grade": return self._json({"error": "not found"}, 404)
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        g = json.load(open(GRADES)) if GRADES.exists() else {}
        key = f'{body.get("bd_id")}:{body.get("version", "v1")}'
        if body.get("delete"): g.pop(key, None)
        else: g[key] = {"grade": body.get("grade"), "comment": body.get("comment", ""), "at": time.strftime("%Y-%m-%d %H:%M:%S")}
        json.dump(g, open(GRADES, "w"), ensure_ascii=False, indent=1); return self._json({"ok": True, "saved": g.get(key)})
    def log_message(self, *a): pass
if __name__ == "__main__":
    print(f"http://localhost:{PORT}"); ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()

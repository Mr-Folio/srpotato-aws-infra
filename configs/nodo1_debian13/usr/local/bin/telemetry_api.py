import json, re, urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

def fetch(url):
    try:
        with urllib.request.urlopen(url, timeout=1.5) as r:
            return r.read().decode('utf-8', 'ignore')
    except Exception:
        return None

def parse_apache(txt):
    if not txt:
        return {"up": False, "accesses": 0, "busy": 0, "idle": 0, "req_sec": 0.0}
    def num(k, cast=int):
        m = re.search(rf'^{k}:\s*([0-9.]+)', txt, re.M)
        return cast(m.group(1)) if m else cast(0)
    return {
        "up": True,
        "accesses": num("Total Accesses", int),
        "busy": num("BusyWorkers", int),
        "idle": num("IdleWorkers", int),
        "req_sec": num("ReqPerSec", float),
    }

def parse_nginx(txt):
    if not txt:
        return {"up": False, "active": 0, "requests": 0}
    m1 = re.search(r'Active connections:\s*(\d+)', txt)
    m2 = re.search(r'\s(\d+)\s+(\d+)\s+(\d+)\s*$', txt, re.M)
    return {
        "up": True,
        "active": int(m1.group(1)) if m1 else 0,
        "requests": int(m2.group(3)) if m2 else 0,
    }

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        data = {
            "nginx": parse_nginx(fetch("http://127.0.0.1:8090/nginx_status")),
            "node1": parse_apache(fetch("http://127.0.0.1:8080/server-status?auto")),
            "node2": parse_apache(fetch("http://172.31.46.234/server-status?auto")),
        }
        body = json.dumps(data).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)
    def log_message(self, *args): pass

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 8091), Handler).serve_forever()

"""Local-only demonstration HTTP server; no external dependencies."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from netsentinel import BASE, TOPOLOGY, read_json, triage

def serve(port=8765):
    model=read_json(BASE/"models/weights.json")
    class Handler(BaseHTTPRequestHandler):
        def respond(self, status, data, mime):
            payload=data if isinstance(data,bytes) else json.dumps(data).encode()
            self.send_response(status); self.send_header("Content-Type",mime)
            self.send_header("Content-Length",str(len(payload)))
            self.send_header("Cache-Control","no-store")
            self.end_headers(); self.wfile.write(payload)
        def do_GET(self):
            if self.path=="/": self.respond(200,(BASE/"web/index.html").read_bytes(),"text/html; charset=utf-8")
            elif self.path=="/api/demo": self.respond(200,{"cases":read_json(BASE/"data/demo.json"),"metrics":read_json(BASE/"metrics.json"),"topology":TOPOLOGY},"application/json")
            else: self.respond(404,{"error":"Not found"},"application/json")
        def do_POST(self):
            if self.path!="/api/triage": return self.respond(404,{"error":"Not found"},"application/json")
            try:
                size=int(self.headers.get("Content-Length","0"))
                if not 0<size<=100000: raise ValueError("Request size invalid")
                body=json.loads(self.rfile.read(size)); events=body["events"]
                if not isinstance(events,list) or len(events)>500 or not all(isinstance(e,dict) for e in events): raise ValueError("Invalid events")
                self.respond(200,triage(events,model),"application/json")
            except (ValueError,TypeError,KeyError,AttributeError) as e:
                self.respond(400,{"error":str(e)},"application/json")
    server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
    print(f"NetSentinel AI: http://127.0.0.1:{port}",flush=True)
    try: server.serve_forever()
    except KeyboardInterrupt: pass
    finally: server.server_close()

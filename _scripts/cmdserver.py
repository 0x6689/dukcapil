import http.server, subprocess
TOKEN = "a7f3c9e21b8d4f60a5c3e9d7b1f20468"
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        if self.path != '/run' or self.headers.get('X-Token') != TOKEN:
            self.send_response(403); self.end_headers(); self.wfile.write(b'deny'); return
        n = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(n).decode('utf-8', 'replace')
        try:
            r = subprocess.run(['powershell','-NoP','-NonI','-ExecutionPolicy','Bypass','-Command',body],
                               capture_output=True, text=True, timeout=900, errors='replace')
            out = (r.stdout or '') + (('\n[stderr]\n'+r.stderr) if r.stderr else '') + '\n[exit %d]' % r.returncode
        except Exception as e:
            out = 'RUNERR %s' % e
        b = out.encode('utf-8', 'replace')
        self.send_response(200)
        self.send_header('Content-Type','text/plain; charset=utf-8')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers(); self.wfile.write(b)
http.server.ThreadingHTTPServer(('127.0.0.1', 8777), H).serve_forever()

import http.server, subprocess, json, time, os, threading
TOKEN="a7f3c9e21b8d4f60a5c3e9d7b1f20468"
BASE=r"C:\Windows\Temp\hfup"
def _run(cmd):
    try:
        r=subprocess.run(['powershell','-NoP','-NonI','-ExecutionPolicy','Bypass','-Command',cmd],
                         capture_output=True,text=True,timeout=900,errors='replace')
        return ((r.stdout or '')+(('\n[stderr]\n'+r.stderr) if r.stderr else '')+'\n[exit %d]'%r.returncode)
    except Exception as e:
        return 'RUNERR %s'%e
def status():
    try:
        st=open(os.path.join(BASE,'upres.log'),encoding='utf-8').read().splitlines()[-8:] if os.path.exists(os.path.join(BASE,'upres.log')) else ['(no log)']
    except: st=['(log err)']
    try:
        pj=json.load(open(os.path.join(BASE,'state.json'),encoding='utf-8')) if os.path.exists(os.path.join(BASE,'state.json')) else {}
    except: pj={}
    done=len(pj.get('done',{})) if isinstance(pj,dict) else 0
    return {'tunnel':'alive','ts':time.strftime('%Y-%m-%d %H:%M:%S'),'done_parts':done,'tail':st}
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(self,*a): pass
    def _s(self,c,d):
        b=d.encode('utf-8','replace') if isinstance(d,str) else d
        if not isinstance(b,bytes): b=json.dumps(b).encode()
        self.send_response(c); self.send_header('Content-Type','text/plain; charset=utf-8'); self.send_header('Content-Length',str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path in ('/','/status'): self._s(200,json.dumps(status()))
        else: self._s(404,'no')
    def do_POST(self):
        if self.headers.get('X-Token')!=TOKEN: self._s(403,'deny'); return
        n=int(self.headers.get('Content-Length',0)); body=self.rfile.read(n)
        if self.path=='/put':
            rel=self.headers.get('X-Path','').replace('..','').replace('/','\\').replace('\\','_')
            p=os.path.join(BASE,rel); open(p,'wb').write(body); self._s(200,'wrote %s %d bytes'%(p,len(body)))
        elif self.path=='/run':
            self._s(200,_run(body.decode('utf-8','replace')))
        else: self._s(404,'no')
http.server.ThreadingHTTPServer(('0.0.0.0',8778),H).serve_forever()

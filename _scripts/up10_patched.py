import os, time, zipfile, json, traceback
os.environ["HF_HUB_DISABLE_XET"]="1"
from huggingface_hub import HfApi
TOK   = os.environ.get("HF_TOKEN","")
REPO  = "aas89ua98hsuiahs9a8/dukcapil-pc-backup"
BASE  = r"C:\Windows\Temp\hfup"
LOGF  = BASE + r"\up10.log"
WORK  = BASE + r"\work10"
STATE = BASE + r"\state10.json"
os.makedirs(WORK, exist_ok=True)
def log(m):
    with open(LOGF,"a",encoding="utf-8") as f:
        f.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), m)); f.flush()
def load():
    if os.path.exists(STATE):
        try: return json.load(open(STATE))
        except: pass
    return {"done":[]}
def save(st):
    json.dump(st, open(STATE+".tmp","w")); os.replace(STATE+".tmp", STATE)
api = HfApi(token=TOK)
def remote():
    try: return set(api.list_repo_files(REPO, repo_type="dataset"))
    except Exception as e: log("remote ERR %s" % str(e)[:120]); return set()
def upload(z, rel, st, pid):
    mb = os.path.getsize(z)/1e6; t0=time.time()
    log("  upload %s mulai (%.0fMB)" % (pid, mb))
    try:
        api.upload_file(path_or_fileobj=z, path_in_repo=rel, repo_id=REPO, repo_type="dataset", commit_message="bk "+pid)
        dt=time.time()-t0
        log("OK %s %.0fMB %.0fs %.2fMB/s" % (pid,mb,dt,mb/max(1,dt)))
        st["done"].append(pid); save(st)
        try: os.remove(z)
        except: pass
        return True
    except Exception as e:
        log("ERR %s %s" % (pid, str(e)[:200].replace("\n"," "))); return False
MAXSIZE = 2_000_000_000  # lewati file tunggal >2GB (arsip raksasa)
def scan(src, skip):
    out=[]
    for root,dirs,fs in os.walk(src):
        dirs[:] = [d for d in dirs if d.lower() not in skip]
        for f in fs:
            p=os.path.join(root,f)
            try:
                sz = os.path.getsize(p)
                if sz > MAXSIZE:
                    log("lewati file besar %.1f GB: %s" % (sz/1e9, p)); continue
                out.append((p, sz))
            except: pass
    return out
def chunk(files, lim):
    b=[];cur=[];sz=0
    for it in files:
        if it[1] > lim:
            if cur: b.append(cur); cur=[]; sz=0
            b.append([it]); continue
        if cur and sz+it[1] > lim:
            b.append(cur); cur=[]; sz=0
        cur.append(it); sz+=it[1]
    if cur: b.append(cur)
    return b
def run(src, skip, tag, lim):
    st=load(); rem=remote()
    log("== JOB %s | remote=%d | done=%d ==" % (tag, len(rem), len(st["done"])))
    files=scan(src,skip); tot=sum(s for _,s in files)
    log("%s: %d berkas %.2f GB" % (tag, len(files), tot/1e9))
    batches=chunk(files, lim); log("%s: %d part @%dMB" % (tag, len(batches), lim//1000000))
    # PATCH: manifest ditulis DARI ISI ZIP AKTUAL, hanya untuk part yang benar-benar
    # ter-upload (append per part). Run no-op (kick5) tidak lagi menimpa manifest.
    manf=os.path.join(WORK,"manifest_"+tag+".txt")
    import hashlib as _hl
    n=0
    for i,b in enumerate(batches):
        pid="%s_%05d" % (tag,i); rel="dukcapil-pc/images/%s.zip" % pid
        if rel in rem or pid in st["done"]:
            log("skip %s (sudah ada)" % pid); continue
        z=os.path.join(WORK, pid+".zip"); tmp=z+".part"; t=time.time()
        try:
            if os.path.exists(tmp): os.remove(tmp)
            _wf=0
            with zipfile.ZipFile(tmp,"w",zipfile.ZIP_STORED,allowZip64=True) as zf:
                for pp,_ in b:
                    try: zf.write(pp, os.path.relpath(pp,src))
                    except: _wf+=1
            if _wf: log("ZIPWRITEFAIL %s %d berkas gagal ditulis (terkunci/hilang)" % (pid,_wf))
            if os.path.getsize(tmp) < 1024:
                log("ZIP kosong %s skip" % pid); os.remove(tmp); continue
            os.replace(tmp, z)
        except Exception as e:
            log("ZIPERR %s %s" % (pid, str(e)[:150])); continue
        # hitung manifest dari isi zip yang actually ada di disk (sebelum upload menghapus zip)
        try:
            with zipfile.ZipFile(z) as zf2:
                _lines=sorted("%s\t%d" % (it.filename.lower(), it.file_size) for it in zf2.infolist())
            _mline="%s|%d|%d|%s" % (pid, len(_lines), sum(int(l.split("\t")[1]) for l in _lines),
                                    _hl.md5("\n".join(_lines).encode("utf-8","surrogatepass")).hexdigest())
        except Exception as e:
            _mline=None; log("MANIFESTERR %s %s" % (pid, str(e)[:120]))
        log("ZIP %s %.0fMB (%.0fs) -> upload" % (pid, os.path.getsize(z)/1e6, time.time()-t))
        ok=False
        for a in range(3):
            if upload(z, rel, st, pid): ok=True; n+=1; break
            time.sleep(20)
        if ok and _mline:
            with open(manf,"a",encoding="utf-8") as _mf:
                _mf.write(_mline+"\n")
            log("MANIFEST %s" % _mline)
    log("== JOB %s SELESAI: %d baru ==" % (tag, n))
SKIP={'gambar','member','kk','ktp','kia','perkawinan','perceraian','pindah','pindah_datang','gambar_kematian','scannerjs'}
log("==== UP10 START pid=%d ====" % os.getpid())
try:
    run(r"C:\xampp\htdocs\SAKTI", SKIP, "gmb", 100_000_000)
    run(r"C:\xampp\htdocs", SKIP|{'sakti'}, "htd", 100_000_000)
    log("==== UP10 ALL DONE ====")
except Exception:
    log("FATAL\n"+traceback.format_exc()[-500:])
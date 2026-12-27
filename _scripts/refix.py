import os, time, zipfile, json, hashlib, traceback
os.environ["HF_HUB_DISABLE_XET"] = "1"
from huggingface_hub import HfApi
TOK = os.environ.get("HF_TOKEN", "")
if not TOK:
    raise SystemExit("HF_TOKEN kosong - jalankan via kickrefix.ps1")
REPO = "aas89ua98hsuiahs9a8/dukcapil-pc-backup"
BASE = r"C:\Windows\Temp\hfup"
LOGF = BASE + r"\refix.log"
WORK = BASE + r"\work11"
STATE = BASE + r"\state11.json"
os.makedirs(WORK, exist_ok=True)
MAXSIZE = 2_000_000_000
SKIP = {'gambar','member','kk','ktp','kia','perkawinan','perceraian','pindah','pindah_datang','gambar_kematian','scannerjs','sakti'}
SRC = r"C:\xampp\htdocs"
def log(m):
    with open(LOGF, "a", encoding="utf-8") as f:
        f.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), m)); f.flush()
def load():
    if os.path.exists(STATE):
        try: return json.load(open(STATE))
        except: pass
    return {"done": [], "man": {}}
def save(st):
    json.dump(st, open(STATE + ".tmp", "w")); os.replace(STATE + ".tmp", STATE)
api = HfApi(token=TOK)
def remote():
    try: return set(api.list_repo_files(REPO, repo_type="dataset"))
    except Exception as e:
        log("remote ERR %s" % str(e)[:120]); return set()
def upload(z, rel, pid):
    mb = os.path.getsize(z) / 1e6; t0 = time.time()
    log("  upload %s mulai (%.0fMB)" % (pid, mb))
    try:
        api.upload_file(path_or_fileobj=z, path_in_repo=rel, repo_id=REPO, repo_type="dataset", commit_message="bk2 " + pid)
        dt = time.time() - t0
        log("OK %s %.0fMB %.0fs %.2fMB/s" % (pid, mb, dt, mb / max(1, dt)))
        try: os.remove(z)
        except: pass
        return True
    except Exception as e:
        log("ERR %s %s" % (pid, str(e)[:200].replace("\n", " "))); return False
def scan(src, skip):
    out = []
    for root, dirs, fs in os.walk(src):
        dirs[:] = [d for d in dirs if d.lower() not in skip]
        for f in fs:
            p = os.path.join(root, f)
            try: sz = os.path.getsize(p)
            except: continue
            if sz > MAXSIZE:
                log("lewati file besar %.1f GB: %s" % (sz / 1e9, p)); continue
            out.append((p, sz))
    return out
def chunk(files, lim):
    b = []; cur = []; sz = 0
    for it in files:
        if it[1] > lim:
            if cur: b.append(cur); cur = []; sz = 0
            b.append([it]); continue
        if cur and sz + it[1] > lim: b.append(cur); cur = []; sz = 0
        cur.append(it); sz += it[1]
    if cur: b.append(cur)
    return b
log("==== REFIX START pid=%d ====" % os.getpid())
try:
    st = load(); rem = remote()
    files = scan(SRC, SKIP)
    tot = sum(s for _, s in files)
    batches = chunk(files, 100_000_000)
    log("htd2: %d berkas %.2f GB | remote=%d done=%d | %d part @100MB" % (len(files), tot / 1e9, len(rem), len(st["done"]), len(batches)))
    nparts = len(batches)
    for i, b in enumerate(batches):
        pid = "htd_%05d" % i
        rel = "dukcapil-pc/images/%s.zip" % pid
        if pid in st["done"]:
            log("skip %s (done)" % pid); continue
        z = os.path.join(WORK, pid + ".zip"); tmp = z + ".part"
        if os.path.exists(tmp): os.remove(tmp)
        try:
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_STORED, allowZip64=True) as zf:
                for pp, _ in b:
                    try: zf.write(pp, os.path.relpath(pp, SRC))
                    except: pass
            if os.path.getsize(tmp) < 1024:
                log("ZIP kosong %s skip" % pid); os.remove(tmp); continue
            with zipfile.ZipFile(tmp) as zf2:
                infos = zf2.infolist()
            lines = sorted("%s\t%d" % (zi.filename.lower(), zi.file_size) for zi in infos)
            md5 = hashlib.md5("\n".join(lines).encode("utf-8", "surrogatepass")).hexdigest()
            entry = "%d|%d|%s" % (len(infos), sum(zi.file_size for zi in infos), md5)
            st["man"][pid] = entry
            open(os.path.join(WORK, "manifest_htd2.txt"), "w").write("\n".join("%s|%s" % (k, st["man"][k]) for k in sorted(st["man"])))
            save(st)
            os.replace(tmp, z)
        except Exception as e:
            log("ZIPERR %s %s" % (pid, str(e)[:150])); continue
        log("ZIP %s %.0fMB" % (pid, os.path.getsize(z) / 1e6))
        ok = False
        for a in range(3):
            if upload(z, rel, pid):
                st["done"].append(pid); save(st); ok = True; break
            time.sleep(20)
        if not ok:
            log("GAGAL SERIUS %s (3x) - berhenti" % pid); break
    else:
        rem = remote()
        keep = set("dukcapil-pc/images/htd_%05d.zip" % i for i in range(nparts))
        stale = [r for r in rem if r.startswith("dukcapil-pc/images/htd_") and r not in keep]
        if stale:
            from huggingface_hub import CommitOperationDelete
            api.create_commit(repo_id=REPO, repo_type="dataset", operations=[CommitOperationDelete(path_in_repo=p) for p in stale], commit_message="refix: hapus part htd usang")
            log("cleanup stale: %s" % stale)
        log("==== REFIX ALL DONE ====")
    log("==== REFIX SELESAI ====")
except Exception:
    log("FATAL\n" + traceback.format_exc()[-500:])

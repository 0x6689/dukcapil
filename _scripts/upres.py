import os, time, zipfile, json, traceback, threading
from huggingface_hub import HfApi, HfFolder

TOK   = os.environ.get("HF_TOKEN", "REPLACE_ME")
REPO  = "aas89ua98hsuiahs9a8/dukcapil-pc-backup"
BASE  = r"C:\Windows\Temp\hfup"
STATE = os.path.join(BASE, "state.json")     # manifest part -> status
LOGF  = os.path.join(BASE, "upres.log")
WORK  = os.path.join(BASE, "work")           # zip sementara
os.makedirs(BASE, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

def log(m):
    with open(LOGF, "a", encoding="utf-8") as f:
        f.write("[%s] %s\n" % (time.strftime("%m-%d %H:%M:%S"), m))

def load_state():
    if os.path.exists(STATE):
        try: return json.load(open(STATE, encoding="utf-8"))
        except: pass
    return {"done": {}, "failed": {}}

def save_state(st):
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w", encoding="utf-8"))
    os.replace(tmp, STATE)

def api():
    return HfApi(token=TOK)

def remote_set(a):
    """daftar berkas yang SUDAH ada di HF (sumber kebenaran resume lintas-restart)"""
    try:
        return set(a.list_repo_files(REPO, repo_type="dataset"))
    except Exception as e:
        log("list_repo_files ERR %s" % str(e)[:120]); return set()

def scan(src, rel_prefix, skip_dirs):
    """hasilkan (abs_path, arc_name) untuk semua berkas di bawah src, skip folder gambar/member"""
    out = []
    for root, dirs, fs in os.walk(src):
        dirs[:] = [d for d in dirs if d.lower() not in skip_dirs]
        for f in fs:
            p = os.path.join(root, f)
            try:
                sz = os.path.getsize(p)
            except:
                continue
            out.append((p, os.path.relpath(p, src)))
    return out

def chunk_by_size(files, limit):
    """kumpulkan file jadi batch <= limit byte"""
    batches = []; cur = []; sz = 0
    for p, arc in files:
        s = 0
        try: s = os.path.getsize(p)
        except: pass
        cur.append((p, arc)); sz += s
        if sz >= limit:
            batches.append((cur, sz)); cur = []; sz = 0
    if cur: batches.append((cur, sz))
    return batches

def build_and_upload(a, job, part_id, batch, st, remote):
    """zip batch -> upload ke REPO/part_id -> update state. return True jika ok"""
    if part_id in remote:
        st["done"][part_id] = "already-remote"; save_state(st); log("SKIP %s (sudah di HF)" % part_id); return True
    z = os.path.join(WORK, part_id + ".zip")
    try:
        with zipfile.ZipFile(z, "w", zipfile.ZIP_STORED, allowZip64=True) as zf:
            for p, arc in batch:
                try: zf.write(p, arc)
                except Exception as e: log("  zip skip %s: %s" % (arc, str(e)[:80]))
    except Exception as e:
        log("ZIP ERR %s: %s" % (part_id, str(e)[:150])); return False
    mb = os.path.getsize(z)/1e6
    t = time.time()
    for attempt in range(6):
        try:
            a.upload_file(path_or_fileobj=z, path_in_repo="dukcapil-pc/images/" + part_id + ".zip",
                          repo_id=REPO, repo_type="dataset", commit_message="backup %s" % part_id)
            st["done"][part_id] = "ok"; save_state(st)
            log("OK %s %.0fMB %.0fs => %.2fMB/s" % (part_id, mb, time.time()-t, mb/max(1,time.time()-t)))
            try: os.remove(z)
            except: pass
            return True
        except Exception as e:
            msg = str(e)
            log("  retry %d %s: %s" % (attempt+1, part_id, msg[:120]))
            # koneksi/timeout/network -> tunggu lalu coba lagi; auth/404 -> coba lagi pelan
            time.sleep(min(60, 5 * (attempt + 1)))
    st["failed"][part_id] = "gagal-final"; save_state(st)
    log("FAIL %s (semua retry habis)" % part_id)
    try: os.remove(z)
    except: pass
    return False

def run_job(src, skip_dirs, tag):
    a = api()
    remote = remote_set(a)
    st = load_state()
    log("== JOB %s mulai | remote=%d berkas ==" % (tag, len(remote)))
    files = scan(src, tag, skip_dirs)
    total_bytes = 0
    for p,_ in files:
        try: total_bytes += os.path.getsize(p)
        except: pass
    log("%s: %d berkas %.2f GB" % (tag, len(files), total_bytes/1e9))
    batches = chunk_by_size(files, 200_000_000)
    log("%s: dipecah jadi %d part @200MB" % (tag, len(batches)))
    n_ok = n_skip = 0
    for i, (batch, sz) in enumerate(batches):
        part_id = "%s_%04d" % (tag, i)
        r = build_and_upload(a, job=tag, part_id=part_id, batch=batch, st=st, remote=remote)
        if r:
            if "already-remote" in (st["done"].get(part_id) or ""): n_skip += 1
            else: n_ok += 1
    log("== JOB %s SELESAI: baru_ok=%d skip(already)=%d ==" % (tag, n_ok, n_skip))

JOBS = [
    (r"C:\xampp\htdocs\SAKTI", {'gambar','member','kk','ktp','kia','perkawinan','perceraian','pindah','pindah_datang','gambar_kematian','scannerjs'}, "gambar"),
    (r"C:\xampp\htdocs",       {'gambar','member','kk','ktp','kia','perkawinan','perceraian','pindah','pindah_datang','gambar_kematian','scannerjs','sakti'}, "htdocs"),
]

if __name__ == "__main__":
    t0 = time.time()
    log("==== UPRES START ====")
    while True:
        try:
            for src, skip, tag in JOBS:
                run_job(src, skip, tag)
            log("==== SEMUA JOB SELESAI %.1f menit ====" % ((time.time()-t0)/60))
            break
        except Exception:
            log("FATAL %s" % traceback.format_exc()[-300:])
            log("tunggu 60s lalu coba lagi (resume)...")
            time.sleep(60)
    log("==== UPRES EXIT ====")

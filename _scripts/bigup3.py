import os, time, json, hashlib, sys, traceback, faulthandler
# v3: DISABLE_XET TIDAK di-set -> pakai protokol Xet bila tersedia (upres 3,11 MB/s vs LFS 0,56)
from huggingface_hub import HfApi

TOK   = os.environ.get("HF_TOKEN", "")
REPO  = "aas89ua98hsuiahs9a8/dukcapil-pc-backup"
RTYPE = "dataset"
BASE  = r"C:\Windows\Temp\hfup"
WORK  = os.path.join(BASE, "bigwork")
LOGF  = os.path.join(BASE, "bigup_%s.log" % os.environ.get("BIGUP_STREAM","A").upper())
if len(sys.argv) > 1 and sys.argv[1].upper() in ("A","B"): LOGF = os.path.join(BASE, "bigup_%s.log" % sys.argv[1].upper())
ERRF  = os.path.join(BASE, "bigup.err.log")
FAULTF = os.path.join(BASE, "bigup.fault.log")
STREAM = os.environ.get("BIGUP_STREAM", "A")
if len(sys.argv) > 1 and sys.argv[1].upper() in ("A","B"): STREAM = sys.argv[1].upper()
STATEF = os.path.join(BASE, "bigup_state_%s.json" % STREAM)
MANF_SHARED = os.path.join(BASE, "bigup_manifest.json")
MANF  = os.path.join(BASE, "bigup_manifest_%s.json" % STREAM)
os.makedirs(WORK, exist_ok=True)
try:
    _ff = open(FAULTF, "a", buffering=1)
    faulthandler.enable(file=_ff, all_threads=True)
except Exception:
    pass
CHUNK = 10_000_000_000  # 10 GB per part

def _eh(t, v, tb):
    try:
        with open(ERRF, "a", encoding="utf-8") as f:
            f.write("[%s] UNCAUGHT:\n" % time.strftime("%H:%M:%S"))
            f.write("".join(traceback.format_exception(t, v, tb))); f.flush()
    except: pass
sys.excepthook = _eh

ALLFILES = [
    (r"C:\xampp\htdocs\SAKTI_20012026.zip", "SAKTI_20012026.zip"),
    (r"C:\xampp\htdocs\SAKTI\assets\2021\img\test.7z", "test.7z"),
    (r"C:\xampp\htdocs\SAKTI\kk\alfa.zip", "alfa.zip"),
]
FILES_A = ALLFILES[0:2]
FILES_B = ALLFILES[2:3]
FILES = FILES_A if STREAM == "A" else FILES_B

def log(m):
    with open(LOGF, "a", encoding="utf-8") as f:
        f.write("[%s] %s\n" % (time.strftime("%H:%M:%S"), m)); f.flush()

def load_state():
    if os.path.exists(STATEF):
        try: return json.load(open(STATEF))
        except: pass
    return {"done": []}
def save_state(st):
    json.dump(st, open(STATEF + ".tmp", "w")); os.replace(STATEF + ".tmp", STATEF)

def load_man():
    if os.path.exists(MANF):
        try: return json.load(open(MANF))
        except: pass
    # migrasi: seed dari manifest lama yang di-share (v2) bila ada
    if os.path.exists(MANF_SHARED):
        try: return json.load(open(MANF_SHARED))
        except: pass
    return {}
def save_man(m):
    json.dump(m, open(MANF + ".tmp", "w")); os.replace(MANF + ".tmp", MANF)

api = HfApi(token=TOK)
def remote():
    try: return set(api.list_repo_files(REPO, repo_type=RTYPE))
    except Exception as e: log("remote ERR %s" % str(e)[:120]); return set()

def main():
    st = load_state(); rem = remote(); man = load_man()
    other = "B" if STREAM == "A" else "A"
    of = os.path.join(BASE, "bigup_state_%s.json" % other)
    if os.path.exists(of):
        try:
            o = json.load(open(of))
            for p in o.get("done", []):
                if p not in st["done"]: st["done"].append(p)
            save_state(st)
        except Exception: pass
    log("==== BIGUP START stream=%s pid=%d | remote=%d | done=%d ====" % (STREAM, os.getpid(), len(rem), len(st["done"])))
    done_set = set(st["done"])
    n_ok = n_skip = n_fail = 0
    for src, name in FILES:
        if not os.path.exists(src):
            log("MISSING %s" % src); n_fail += 1; continue
        sz = os.path.getsize(src)
        nparts = (sz + CHUNK - 1) // CHUNK
        log("%s: %d bytes -> %d part @%.0fGB" % (name, sz, nparts, CHUNK / 1e9))
        mrec = man.setdefault(name, {"size": sz, "nparts": nparts, "parts": {}})
        mrec["parts"] = mrec.get("parts", {})
        with open(src, "rb") as fin:
            for i in range(nparts):
                pid = "%s.part%05d" % (name, i)
                rel = "dukcapil-pc/big/" + pid
                if rel in rem or pid in done_set:
                    log("skip %s (sudah ada)" % pid); n_skip += 1; continue
                tmp = os.path.join(WORK, pid + ".tmp")
                try:
                    if os.path.exists(tmp): os.remove(tmp)
                    fin.seek(i * CHUNK)
                    h = hashlib.md5(); written = 0; remaining = CHUNK
                    with open(tmp, "wb") as fout:
                        while remaining > 0:
                            piece = fin.read(min(1 << 22, remaining))
                            if not piece: break
                            fout.write(piece); h.update(piece)
                            written += len(piece); remaining -= len(piece)
                    pmd5 = h.hexdigest()
                    log("SPLIT %s %d bytes md5=%s -> upload" % (pid, written, pmd5))
                    ok = False
                    for a in range(3):
                        try:
                            api.upload_file(path_or_fileobj=tmp, path_in_repo=rel,
                                            repo_id=REPO, repo_type=RTYPE,
                                            commit_message="bk big " + pid)
                            ok = True; break
                        except Exception as e:
                            log("ERR %s attempt %d %s" % (pid, a, str(e)[:160].replace("\n", " ")))
                            time.sleep(20)
                    if ok:
                        mrec["parts"][pid] = {"size": written, "md5": pmd5}
                        save_man(man)
                        done_set.add(pid); st["done"].append(pid); save_state(st)
                        n_ok += 1
                        log("OK %s %.1fGB" % (pid, written / 1e9))
                        try: os.remove(tmp)
                        except: pass
                    else:
                        n_fail += 1; log("FAIL %s (putus setelah 3 retry)" % pid)
                except Exception as e:
                    n_fail += 1; log("PARTERR %s %s" % (pid, str(e)[:160]))
                finally:
                    try:
                        if os.path.exists(tmp): os.remove(tmp)
                    except: pass
    # merge manifest kedua stream + manifest lama jadi satu file gabungan untuk verifikasi akhir
    merged = {}
    for mf in (MANF_SHARED, os.path.join(BASE, "bigup_manifest_A.json"), os.path.join(BASE, "bigup_manifest_B.json")):
        if os.path.exists(mf):
            try:
                for k, v in json.load(open(mf)).items():
                    tgt = merged.setdefault(k, {"size": v.get("size"), "nparts": v.get("nparts"), "parts": {}})
                    tgt["parts"].update(v.get("parts", {}))
            except Exception as e:
                log("MERGEERR %s %s" % (mf, str(e)[:120]))
    json.dump(merged, open(MANF_SHARED + ".tmp", "w")); os.replace(MANF_SHARED + ".tmp", MANF_SHARED)
    nparts = sum(len(m["parts"]) for m in merged.values())
    nbytes = sum(sum(p["size"] for p in m["parts"].values()) for m in merged.values())
    log("manifest merged -> %s | files=%d parts=%d bytes=%d" % (MANF_SHARED, len(merged), nparts, nbytes))
    log("==== BIGUP SELESAI stream=%s: ok=%d skip=%d fail=%d ====" % (STREAM, n_ok, n_skip, n_fail))
    rem2 = remote()
    big_remote = [f for f in rem2 if f.startswith("dukcapil-pc/big/")]
    log("remote big/ files = %d" % len(big_remote))
    exp = sum(len(m["parts"]) for m in man.values())
    log("manifest total parts = %d" % exp)
    log("==== BIGUP ALL DONE stream=%s ====" % STREAM)

try:
    main()
except Exception:
    log("FATAL %s" % traceback.format_exc()[:400].replace("\n", " | "))

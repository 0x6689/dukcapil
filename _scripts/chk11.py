import os, time
MAXSIZE = 2_000_000_000
SKIP = {'gambar','member','kk','ktp','kia','perkawinan','perceraian','pindah','pindah_datang','gambar_kematian','scannerjs'}
def scan(src, skip):
    big = []; out = []
    for root, dirs, fs in os.walk(src):
        dirs[:] = [d for d in dirs if d.lower() not in skip]
        for f in fs:
            p = os.path.join(root, f)
            try: sz = os.path.getsize(p)
            except: continue
            if sz > MAXSIZE:
                big.append((p, sz)); continue
            out.append((p, sz))
    return out, big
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
gmb, gmbbig = scan(r"C:\xampp\htdocs\SAKTI", SKIP)
htd, htdbig = scan(r"C:\xampp\htdocs", SKIP | {'sakti'})
for tag, files, big in (("gmb", gmb, gmbbig), ("htd", htd, htdbig)):
    bs = chunk(files, 100_000_000)
    mx = max((sum(s for _, s in b) for b in bs), default=0)
    print("CHK %s: files=%d bytes=%d parts=%d maxpart_bytes=%d big_skipped=%d" % (tag, len(files), sum(s for _, s in files), len(bs), mx, len(big)))
    for p, s in big:
        print("  LEWATI %.1fGB %s" % (s / 1e9, p))
now = time.time()
recent = []
for root, dirs, fs in os.walk(r"C:\xampp\htdocs\SAKTI"):
    dirs[:] = [d for d in dirs if d.lower() not in SKIP]
    for f in fs:
        p = os.path.join(root, f)
        try:
            mt = os.path.getmtime(p)
            if now - mt < 86400: recent.append((mt, p))
        except: pass
recent.sort(reverse=True)
print("DRIFT SAKTI modified<24h: %d" % len(recent))
for mt, p in recent[:8]:
    print("  %s %s" % (time.strftime('%m-%d %H:%M', time.localtime(mt)), p))
tp = r"C:\xampp\htdocs\testphp"
r2 = []
if os.path.isdir(tp):
    for root, dirs, fs in os.walk(tp):
        for f in fs:
            p = os.path.join(root, f)
            try:
                mt = os.path.getmtime(p)
                if now - mt < 3600: r2.append((mt, p))
            except: pass
print("DRIFT testphp modified<1h: %d" % len(r2))

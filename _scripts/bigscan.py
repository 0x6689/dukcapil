import os
roots = [r"C:\xampp\htdocs"]
hits = []
for root in roots:
    for r, d, fs in os.walk(root):
        for f in fs:
            p = os.path.join(r, f)
            try:
                sz = os.path.getsize(p)
            except Exception:
                continue
            if sz > 1_000_000_000:
                hits.append((sz, p))
hits.sort(reverse=True)
print("BIG_FILES_COUNT", len(hits))
for sz, p in hits:
    print("%.2f GB | %s" % (sz / 1e9, p))
# also explicitly probe the three known names
for p in [r"C:\xampp\htdocs\SAKTI_20012026.zip",
          r"C:\xampp\htdocs\SAKTI\assets\2021\img\test.7z",
          r"C:\xampp\htdocs\SAKTI\kk\alfa.zip"]:
    print("PROBE", p, os.path.exists(p), (os.path.getsize(p) if os.path.exists(p) else -1))

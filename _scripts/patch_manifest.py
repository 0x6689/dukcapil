import io, os
p = r"C:\Windows\Temp\hfup\up10.py"
s = open(p, "r", encoding="utf-8", errors="surrogateescape").read()
# Replace the unconditional manifest write with a guard: write only if n>0 (i.e. at least one part was uploaded this run)
# The current block writes manifest right after computing _m, BEFORE the upload loop.
# We need to MOVE the write to AFTER the upload loop, guarded by n>0.
old_write = '    open(os.path.join(WORK,"manifest_"+tag+".txt"),"w").write("\\n".join(_m))\n'
new_noop = '    # (manifest write moved to after upload loop, guarded by n>0)\n'
assert old_write in s, "old_write block not found"
s = s.replace(old_write, new_noop, 1)
# Insert the guarded write right after the SELESAI log line (end of run())
sel = '    log("== JOB %s SELESAI: %d baru ==" % (tag, n))\n'
assert sel in s, "SELESAI line not found"
guard = sel + '    if n > 0:\n        open(os.path.join(WORK,"manifest_"+tag+".txt"),"w").write("\\n".join(_m))\n'
s = s.replace(sel, guard, 1)
open(p, "w", encoding="utf-8", errors="surrogateescape").write(s)
print("PATCHED up10.py: manifest now written only when n>0")
# Show the patched region for verification
lines = s.split("\n")
for i, l in enumerate(lines):
    if "manifest_" in l and "txt" in l:
        print("  line %d: %s" % (i+1, l.strip()))

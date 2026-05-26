"""Archive and organize bb_breakout research via Claude Code"""
import subprocess, os, sys, time

workdir = r'C:\Users\86640\london_breakout'
prompt_file = os.path.join(workdir, 'archive_prompt.md')
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
start = time.time()

print(f"[{time.strftime('%H:%M:%S')}] Launching archive...")
sys.stdout.flush()

proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    stderr=subprocess.PIPE, cwd=workdir, text=True
)

stdout, stderr = proc.communicate(input=prompt, timeout=600)

elapsed = time.time() - start
print(f"Done in {elapsed:.0f}s, exit={proc.returncode}")

# Save result
with open(os.path.join(workdir, r'output\bb_breakout\archive_result.txt'), 'w', encoding='utf-8') as f:
    f.write(stdout)

# List the new structure
print("\n=== STRUCTURE ===")
for root, dirs, files in os.walk(os.path.join(workdir, 'output', 'bb_breakout')):
    level = root.replace(os.path.join(workdir, 'output', 'bb_breakout'), '').count(os.sep)
    indent = '  ' * level
    print(f"{indent}{os.path.basename(root)}/")
    subindent = '  ' * (level + 1)
    for f in files[:5]:
        fp = os.path.join(root, f)
        print(f"{subindent}{f} ({os.path.getsize(fp)} bytes)")

with open(os.path.join(workdir, r'output\bb_breakout\ARCHIVE_DONE.txt'), 'w') as f:
    f.write(f"Completed: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
print("Done")

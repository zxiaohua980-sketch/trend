"""Run breakout horizon research via Claude Code"""
import subprocess, os, sys, time

workdir = r'C:\Users\86640\london_breakout'
prompt_file = os.path.join(workdir, 'horizon_prompt.md')
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
start = time.time()

print(f"[{time.strftime('%H:%M:%S')}] Launching...")
sys.stdout.flush()

proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    stderr=subprocess.PIPE, cwd=workdir, text=True
)

stdout, stderr = proc.communicate(input=prompt, timeout=3600)

elapsed = time.time() - start
print(f"[{time.strftime('%H:%M:%S')}] Done in {elapsed:.0f}s")
print(f"Output: {len(stdout)} chars, exit={proc.returncode}")

# Save result
result_path = os.path.join(workdir, r'output\bb_breakout\horizon_result.txt')
with open(result_path, 'w', encoding='utf-8') as f:
    f.write(stdout)
print(f"Saved: {result_path}")

# List relevant files
print("\n=== FILES ===")
for root, dirs, files in os.walk(workdir):
    for f in files:
        if any(kw in f.lower() for kw in ['horizon', 'breakout_behavior', 'breakout_horizon']):
            fp = os.path.join(root, f)
            print(f"  {fp} ({os.path.getsize(fp)} bytes)")

# Done marker
done_path = os.path.join(workdir, r'output\bb_breakout\HORIZON_DONE.txt')
with open(done_path, 'w') as f:
    f.write(f"Completed: {time.strftime('%Y-%m-%d %H:%M:%S')}\nElapsed: {elapsed:.0f}s\n")
print(f"Done: {done_path}")

"""Run exhaustion reversal research via Claude Code"""
import subprocess, os, sys, time

workdir = r'C:\Users\86640\london_breakout'
prompt_file = os.path.join(workdir, 'exhaustion_prompt.md')
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
start = time.time()

print(f"[{time.strftime('%H:%M:%S')}] Launching exhaustion research...")
sys.stdout.flush()

proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    stderr=subprocess.PIPE, cwd=workdir, text=True
)

stdout, stderr = proc.communicate(input=prompt, timeout=3600)

elapsed = time.time() - start
print(f"Done in {elapsed:.0f}s, exit={proc.returncode}")
print(f"Output: {len(stdout)} chars")

# Save result
res_path = os.path.join(workdir, r'output\bb_breakout\exhaustion_result.txt')
with open(res_path, 'w', encoding='utf-8') as f:
    f.write(stdout)
print(f"Saved: {res_path}")

# List files
print("\n=== FILES ===")
for root, dirs, files in os.walk(workdir):
    for f in files:
        if any(kw in f.lower() for kw in ['exhaustion', 'forward_mean_reversion', 'reversal_confirmation']):
            fp = os.path.join(root, f)
            print(f"  {fp} ({os.path.getsize(fp)} bytes)")

with open(os.path.join(workdir, r'output\bb_breakout\EXHAUSTION_DONE.txt'), 'w') as f:
    f.write(f"Completed: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
print("Done")

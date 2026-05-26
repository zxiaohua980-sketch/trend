"""
BB Breakout Research - Runner for Claude Code
Runs Version A/B/C with 30 min timeout
"""
import subprocess, os, sys, time

workdir = r'C:\Users\86640\london_breakout'
outdir  = os.path.join(workdir, r'output\bb_breakout')
os.makedirs(outdir, exist_ok=True)

prompt_file = os.path.join(workdir, 'bb_breakout_prompt.md')
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
start = time.time()

print(f"[{time.strftime('%H:%M:%S')}] Launching Claude Code...")
sys.stdout.flush()

proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    cwd=workdir,
    text=True
)

stdout, stderr = proc.communicate(input=prompt, timeout=1800)

elapsed = time.time() - start
print(f"[{time.strftime('%H:%M:%S')}] Done in {elapsed:.0f}s")
print(f"Output: {len(stdout)} chars, exit={proc.returncode}")

# Save result
result_path = os.path.join(outdir, 'claude_result.txt')
with open(result_path, 'w', encoding='utf-8') as f:
    f.write(stdout)
print(f"Saved: {result_path}")

# List created files
print("\n=== FILES CREATED ===")
for root, dirs, files in os.walk(workdir):
    for f in files:
        fp = os.path.join(root, f)
        if any(f.endswith(x) for x in ['.py','.csv','.md','.txt','.json']):
            if 'bb_breakout' in fp:
                print(f"  {fp} ({os.path.getsize(fp)} bytes)")

if proc.returncode != 0 and stderr:
    print(f"\nStderr first 1000 chars:")
    print(stderr[:1000])

# Write a done marker
done_path = os.path.join(outdir, 'DONE.txt')
with open(done_path, 'w') as f:
    f.write(f"Completed: {time.strftime('%Y-%m-%d %H:%M:%S')}\nElapsed: {elapsed:.0f}s\nExit: {proc.returncode}\nOutput: {len(stdout)} chars\n")
print(f"Saved: {done_path}")

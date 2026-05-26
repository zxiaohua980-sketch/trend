"""Run edge validation research via Claude Code"""
import subprocess, os, sys, time

workdir = r'C:\Users\86640\london_breakout'
outdir = os.path.join(workdir, r'output\bb_breakout\reports')
os.makedirs(outdir, exist_ok=True)

prompt_file = os.path.join(workdir, 'edge_validation_prompt.md')
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
start = time.time()

print(f"[{time.strftime('%H:%M:%S')}] Launching Claude Code...")
sys.stdout.flush()

proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    stderr=subprocess.PIPE, cwd=workdir, text=True
)

stdout, stderr = proc.communicate(input=prompt, timeout=3600)  # 1 hour

elapsed = time.time() - start
print(f"[{time.strftime('%H:%M:%S')}] Done in {elapsed:.0f}s")
print(f"Output: {len(stdout)} chars, exit={proc.returncode}")

# Save result
result_path = os.path.join(workdir, r'output\bb_breakout\claude_edge_result.txt')
with open(result_path, 'w', encoding='utf-8') as f:
    f.write(stdout)
print(f"Saved: {result_path}")

# List created files
print("\n=== FILES CREATED/FOUND ===")
for root, dirs, files in os.walk(workdir):
    for f in files:
        if any(kw in f.lower() for kw in ['edge', 'failure', 'monte_carlo', 'parameter_stability',
                                           'mfe_mae', 'holding_time', 'session_analysis',
                                           'production_readiness', 'final_research']):
            fp = os.path.join(root, f)
            print(f"  {fp} ({os.path.getsize(fp)} bytes)")
        elif 'bb_breakout' in root and f.endswith('.py'):
            fp = os.path.join(root, f)
            print(f"  {fp} ({os.path.getsize(fp)} bytes)")

# Done marker
done_path = os.path.join(workdir, r'output\bb_breakout\EDGE_DONE.txt')
with open(done_path, 'w') as f:
    f.write(f"Completed: {time.strftime('%Y-%m-%d %H:%M:%S')}\nElapsed: {elapsed:.0f}s\nExit: {proc.returncode}\n")
print(f"Done marker: {done_path}")

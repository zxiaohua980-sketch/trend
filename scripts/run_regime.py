import subprocess, sys, os

prompt_file = r'C:\Users\86640\london_breakout\regime_filter_prompt.md'
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
workdir = r'C:\Users\86640\london_breakout'
outdir = workdir + r'\output\regime_filter'
os.makedirs(outdir, exist_ok=True)

proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    cwd=workdir,
    text=True
)

stdout, stderr = proc.communicate(input=prompt, timeout=1200)

out_path = outdir + r'\result.txt'
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(stdout)
print(f'Output: {len(stdout)} chars, exit={proc.returncode}')
if proc.returncode != 0 and stderr:
    print(f'Stderr: {stderr[:500]}')

print('\n=== REGIME FILTER FILES ===')
for root, dirs, files in os.walk(workdir):
    for f in files:
        if 'regime' in f.lower() or 'conditional' in f.lower() or 'runner' in f.lower() or 'compression' in f.lower() or 'monte' in f.lower():
            fp = os.path.join(root, f)
            print(f'  {fp} ({os.path.getsize(fp)} bytes)')

import subprocess, sys, os

prompt_file = r'C:\Users\86640\london_breakout\audit_prompt.md'
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
workdir = r'C:\Users\86640\london_breakout'
os.makedirs(workdir + r'\output\audit', exist_ok=True)

proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    cwd=workdir,
    text=True
)

stdout, stderr = proc.communicate(input=prompt, timeout=600)

out_path = workdir + r'\output\audit\audit_result.txt'
with open(out_path, 'w', encoding='utf-8') as f:
    f.write(stdout)
print(f'Output: {len(stdout)} chars, exit={proc.returncode}')
if proc.returncode != 0 and stderr:
    print(f'Stderr: {stderr[:500]}')

# List audit files created
print('\n=== AUDIT FILES CREATED ===')
for root, dirs, files in os.walk(workdir):
    for f in files:
        fp = os.path.join(root, f)
        if 'audit' in fp.lower() or 'usdcad' in f.lower() or 'robustness' in f.lower():
            print(f'  {fp} ({os.path.getsize(fp)} bytes)')

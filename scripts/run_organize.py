"""Organize bb_breakout output files via Claude Code"""
import subprocess, os

workdir = r'C:\Users\86640\london_breakout'
prompt_file = os.path.join(workdir, 'organize_prompt.md')
with open(prompt_file, 'r', encoding='utf-8') as f:
    prompt = f.read()

claude = r'C:\Users\86640\AppData\Roaming\npm\claude.cmd'
proc = subprocess.Popen(
    [claude, '-p', '--dangerously-skip-permissions'],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    stderr=subprocess.PIPE, cwd=workdir, text=True
)
stdout, stderr = proc.communicate(input=prompt, timeout=120)
print(f'Done. Exit={proc.returncode}, Output={len(stdout)} chars')
if stderr:
    print('Stderr:', stderr[:300])

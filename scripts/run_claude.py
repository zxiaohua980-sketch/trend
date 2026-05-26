import subprocess, sys

with open(r'C:\Users\86640\london_breakout\prompt_v2.md', 'r', encoding='utf-8') as f:
    prompt = f.read()

proc = subprocess.run(
    ['claude', '-p', '--dangerously-skip-permissions', prompt],
    capture_output=True, text=True, timeout=600
)

out = proc.stdout
if len(out) > 0:
    with open(r'C:\Users\86640\london_breakout\output\claude_result.txt', 'w', encoding='utf-8') as f:
        f.write(out)
    print(f'Output saved: {len(out)} chars, exit={proc.returncode}')
else:
    print(f'No output, exit={proc.returncode}, stderr={proc.stderr[:500]}')

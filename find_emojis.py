r"""
import sys
with open('src/aitk/cli/main.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
    for i, line in enumerate(lines):
        if '\U0001f4ca' in line or '\U0001f50d' in line or '\u26a0' in line or '\U0001' in line:
            print(f'{i+1}: {repr(line)}')
"""

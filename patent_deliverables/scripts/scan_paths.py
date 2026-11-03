import os, re

regex_paths = re.compile(r'(?:[A-Za-z]:[\\/]|/(?:Users|home|private)/)[^\"\'\s<>]+', re.IGNORECASE)
regex_users = re.compile(r'(?:[A-Za-z]:[\\/]Users[\\/][^\\/\s\"\']+|/Users/[^/\s\"\']+)', re.IGNORECASE)

ignore_dirs = {'.git', 'node_modules', '.idea', '.vscode', 'dist', 'build'}

found_paths = []
found_user_paths = []

for root, dirs, files in os.walk('.'):
    dirs[:] = [d for d in dirs if d not in ignore_dirs]
    for file in files:
        if file.endswith(('.png', '.ico', '.jpg', '.jpeg', '.svg', '.bin', '.heapsnapshot', '.woff', '.woff2', '.ttf')):
            continue
        p = os.path.join(root, file)
        try:
            with open(p, 'r', encoding='utf-8', errors='ignore') as f:
                for line_no, line in enumerate(f, 1):
                    m_user = regex_users.findall(line)
                    if m_user:
                        for mu in m_user:
                            found_user_paths.append((p, line_no, mu, line.strip()))
        except Exception as e:
            pass

print(f'Total user machine paths found: {len(found_user_paths)}')
for p, lno, mu, line in found_user_paths[:50]:
    print(f'{p}:{lno} -> {mu}')

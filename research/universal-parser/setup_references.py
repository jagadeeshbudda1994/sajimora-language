import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PACKAGES = ['@lezer/common@1.5.5', '@lezer/javascript@1.5.6', '@lezer/java@1.1.5',
            '@lezer/python@1.1.19', '@lezer/rust@1.0.3', '@lezer/cpp@1.1.6']


def main():
    args = argparse.ArgumentParser()
    args.add_argument('--node', default=shutil.which('node'))
    args.add_argument('--electron-node', action='store_true')
    options = args.parse_args()
    if not options.node:
        args.error('Provide a Node executable with --node')
    npm = shutil.which('npm.cmd' if os.name == 'nt' else 'npm')
    if not npm:
        args.error('npm is required to install the isolated reference grammars')
    dependencies = Path(tempfile.mkdtemp(prefix='supe-'))
    subprocess.run([sys.executable, '-m', 'pip', 'install', '--target', str(dependencies / 'python'),
                    '-r', str(ROOT / 'requirements-reference.txt')], check=True)
    node_dir = dependencies / 'node'
    node_dir.mkdir()
    lock = ROOT / 'npm-reference-lock.json'
    if lock.exists():
        shutil.copyfile(lock, node_dir / 'package-lock.json')
        package = json.loads(lock.read_text(encoding='utf-8'))['packages']['']
        (node_dir / 'package.json').write_text(json.dumps({
            'name': 'supe-temporary-references', 'private': True,
            'dependencies': package['dependencies']}, indent=2) + '\n')
        command = [npm, 'ci', '--prefix', str(node_dir), '--ignore-scripts', '--no-audit', '--no-fund']
    else:
        command = [npm, 'install', '--prefix', str(node_dir), '--ignore-scripts', '--no-audit', '--no-fund', '--save-exact', *PACKAGES]
    subprocess.run(command, check=True)
    environment = dict(dependency_root=str(dependencies), node_executable=options.node,
                       node_environment={'ELECTRON_RUN_AS_NODE': '1'} if options.electron_node else {})
    (ROOT / 'environment.json').write_text(json.dumps(environment, indent=2) + '\n')
    print(f'Installed temporary reference dependencies at {dependencies}')


if __name__ == '__main__':
    main()

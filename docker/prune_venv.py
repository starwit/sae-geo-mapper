"""
Prints the names of all installed distributions that are not needed at runtime.

cameratransform 1.2.1 declares its optional extras (opencv, matplotlib, sphinx, nbsphinx/jupyter, pillow, requests)
as hard dependencies, which adds ~400MB to the image. This script computes the dependency closure of the
project's main dependencies with cameratransform's requirements replaced by the ones it actually needs
(mirrors its fixed upstream pyproject.toml), and prints everything outside that closure.

Usage: python prune_venv.py pyproject.toml | xargs -r pip uninstall -y
"""

import re
import sys
import tomllib
from importlib.metadata import distributions

OVERRIDES = {
    'cameratransform': ['numpy', 'pandas', 'scipy', 'tqdm'],
}


def normalize(name: str) -> str:
    return re.sub(r'[-_.]+', '-', name).lower()


def requirement_name(req: str) -> str:
    return normalize(re.match(r'\s*([A-Za-z0-9][A-Za-z0-9._-]*)', req).group(1))


def main(pyproject_path: str) -> None:
    with open(pyproject_path, 'rb') as f:
        pyproject = tomllib.load(f)
    roots = [normalize(n) for n in pyproject['tool']['poetry']['dependencies'] if n != 'python']

    installed = {normalize(d.metadata['Name']): d for d in distributions()}

    def requirements(name: str) -> list[str]:
        if name in OVERRIDES:
            return OVERRIDES[name]
        # Requirements behind an extra are skipped; other markers are kept (over-inclusion is harmless)
        return [requirement_name(r) for r in (installed[name].requires or []) if 'extra ==' not in r]

    needed = set()
    stack = [r for r in roots if r in installed]
    missing = [r for r in roots if r not in installed]
    if missing:
        sys.exit(f'Top-level dependencies not installed: {missing}')
    while stack:
        name = stack.pop()
        if name in needed:
            continue
        needed.add(name)
        stack.extend(r for r in requirements(name) if r in installed and r not in needed)

    for name in sorted(set(installed) - needed):
        print(name)


if __name__ == '__main__':
    main(sys.argv[1])

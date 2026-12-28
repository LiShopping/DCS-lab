"""Check the public record, and optionally a local presentation or Git references."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


HERE = Path(__file__).resolve().parent
BASE = HERE.parent / 'scroll-v19'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def verify_file(path, digest):
    with path.open('rb') as stream:
        actual = hashlib.file_digest(stream, 'sha256').hexdigest()
    require(actual == digest, f'SHA-256 mismatch: {path.name}')


def check_report(manifest):
    for name in ('version.json', 'restore.py'):
        verify_file(BASE / name, manifest['tools'][name])
    v = read_json(BASE / 'version.json')
    p = manifest['playback']
    lab = v['lab']
    require(manifest['tag'] == 'film/v1.0' and manifest['version'] == '1.0', 'Wrong report')
    require(manifest['content'] == v['version'] == 'v19', 'Wrong content')
    require(manifest['html'] == v['output'], 'HTML metadata mismatch')
    require((p['width'], p['height'], p['fps']) == (*lab['size'], lab['fps']), 'Video format')
    require(p['tour'] == lab['movieVersion'] and p['videoSHA256'] == lab['movieSha256'], 'Video')
    steps = v['main'] + lab['stops'] + v['extension']
    ids = list(range(1, 36))
    require([s['step'] for s in steps] == ids and p['totalStops'] == v['totalStops'] == 35, 'Stops')
    require([i for a, b in p['sections'] for i in range(a, b + 1)] == ids, 'Sections')
    frames = [s['nativeFrame'] for s in lab['stops']]
    require(len(frames) == 11 and frames == sorted(set(frames)) == p['nativeFrames'], 'Lab stops')
    require(0 <= frames[0] <= frames[-1] < lab['frames'], 'Frame range')
    require(steps[21]['title'] == 'AGV 机器人接板' and 'AGV' in steps[21]['caption'], 'Step 22')
    text = (HERE / 'stops.md').read_text(encoding='utf-8')
    rows = re.findall(r'^\| (\d{2}) \| ([^|\n]+) \|', text, re.M)
    require([int(a) for a, b in rows] == ids, 'Guide order')
    require([int(b) for a, b in rows[15:26]] == frames, 'Guide frames')
    require(steps[21]['caption'] in text, 'Guide caption')
    print('PASS film/v1.0 / v19 / 35 stops / 11 lab frames')


def git_id(spec):
    return subprocess.check_output(
        ['git', 'rev-parse', '--verify', '--end-of-options', spec],
        cwd=HERE, text=True
    ).strip()


def check_references(manifest):
    refs = manifest['references']
    require(len(refs) == 8, 'Reference count')
    for ref in refs:
        commit, path = ref['commit'], ref['path']
        require(re.fullmatch('[0-9a-f]{40}', commit), 'Expected a full Git commit')
        require(git_id(commit + '^{commit}') == commit, ref['name'])
        require(git_id(commit + ':' + path) == ref['object'], path)
        if ref['role'] == 'base':
            require(git_id(manifest['main'] + ':' + path) == ref['object'], path)
            require(git_id('HEAD:' + path) == ref['object'], 'Changed since film/v1.0: ' + path)
    print('PASS 8 pinned references / original Blender and v19 directories')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--html', type=Path, help='Check a local HTML without opening it')
    parser.add_argument('--git', action='store_true', help='Check Git objects in a release checkout')
    args = parser.parse_args()
    manifest = read_json(HERE / 'manifest.json')
    check_report(manifest)
    if args.html is not None:
        require(args.html.stat().st_size == manifest['html']['bytes'], 'Unexpected HTML size')
        verify_file(args.html, manifest['html']['sha256'])
        print('PASS HTML', manifest['html']['sha256'])
    if args.git:
        check_references(manifest)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as exc:
        raise SystemExit(str(exc)) from exc

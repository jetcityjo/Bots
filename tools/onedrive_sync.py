#!/usr/bin/env python3
"""Two-way sync check between GitHub library/ and the OneDrive Obsidian mirror.

Mirror rules: OneDrive '3 Resources/AI Characters' == repo library/, minus every
'raw/' folder and 'library/_sources/' (GitHub only), and minus OneDrive '_Inbox/'
(OneDrive only).

Baseline = the last state both sides agreed on, stored at
library/_sources/onedrive_sync_baseline.md5 (md5sum format, paths relative).

  plan   <repo> <onedrive_manifest> <outdir>
         Compares baseline, GitHub and OneDrive. Writes <outdir>/plan.json,
         <outdir>/to_onedrive.tar (files GitHub changed) and
         <outdir>/pull_from_onedrive.txt (files OneDrive changed, for the device to tar).
  apply  <repo> <outdir> <onedrive_files_dir>
         Copies OneDrive-changed files (extracted into <onedrive_files_dir>) into the repo,
         saves conflict copies, then rewrites the baseline from the repo's mirror state.
Nothing is ever deleted: deletions on either side are only reported.
"""
import hashlib, json, os, shutil, sys, tarfile, datetime

BASE_REL = 'library/_sources/onedrive_sync_baseline.md5'

def mirrored(rel):
    parts = rel.split('/')
    return not (parts[0] == '_sources' or 'raw' in parts[:-1] or parts[0] == '_Inbox')

def read_manifest(path):
    m = {}
    if not os.path.exists(path): return m
    for line in open(path, encoding='utf-8'):
        line = line.rstrip('\n')
        if len(line) > 34 and line[32:34] == '  ':
            rel = line[34:]
            if rel.startswith('./'): rel = rel[2:]
            if mirrored(rel): m[rel] = line[:32]
    return m

def repo_manifest(repo):
    lib = os.path.join(repo, 'library'); m = {}
    for dp, dn, fn in os.walk(lib):
        for f in fn:
            rel = os.path.relpath(os.path.join(dp, f), lib).replace(os.sep, '/')
            if mirrored(rel):
                m[rel] = hashlib.md5(open(os.path.join(dp, f), 'rb').read()).hexdigest()
    return m

def write_manifest(m, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        for rel in sorted(m): f.write(f'{m[rel]}  {rel}\n')

def conflict_name(rel, side):
    stem, ext = os.path.splitext(rel)
    return f'{stem} ({side} conflict {datetime.date.today()}){ext}'

def plan(repo, od_path, outdir):
    os.makedirs(outdir, exist_ok=True)
    base = read_manifest(os.path.join(repo, BASE_REL))
    gh, od = repo_manifest(repo), read_manifest(od_path)
    P = {k: [] for k in ('to_onedrive', 'to_github', 'conflicts', 'deleted_on_github', 'deleted_on_onedrive', 'in_sync')}
    for rel in sorted(set(base) | set(gh) | set(od)):
        b, g, o = base.get(rel), gh.get(rel), od.get(rel)
        if g == o: P['in_sync'].append(rel) if g else None; continue
        if o == b:            # only GitHub changed
            (P['to_onedrive'] if g else P['deleted_on_github']).append(rel)
        elif g == b:          # only OneDrive changed
            (P['to_github'] if o else P['deleted_on_onedrive']).append(rel)
        else:                 # both changed differently
            if g and o: P['conflicts'].append(rel)
            elif g: P['to_onedrive'].append(rel)      # OneDrive deleted, GitHub edited: keep GitHub's
            else: P['to_github'].append(rel)          # GitHub deleted, OneDrive edited: keep OneDrive's
    # conflicts: GitHub's version goes to OneDrive as the main file; OneDrive's version is pulled
    send = P['to_onedrive'] + P['conflicts']
    # split into tars of at most ~28 MB (device transfers cap each file at 30 MB, 100 MB per call)
    chunk, size, n = [], 0, 0
    def flush(chunk, n):
        with tarfile.open(os.path.join(outdir, f'to_onedrive_{n:02d}.tar'), 'w') as t:
            for rel in chunk: t.add(os.path.join(repo, 'library', rel), arcname=rel)
    for rel in send:
        sz = os.path.getsize(os.path.join(repo, 'library', rel))
        if chunk and size + sz > 28_000_000: flush(chunk, n); chunk, size, n = [], 0, n + 1
        chunk.append(rel); size += sz
    if chunk: flush(chunk, n)
    with open(os.path.join(outdir, 'pull_from_onedrive.txt'), 'w', encoding='utf-8') as f:
        for rel in P['to_github'] + P['conflicts']: f.write(rel + '\n')
    summary = {k: (len(v) if k == 'in_sync' else v) for k, v in P.items()}
    json.dump(summary, open(os.path.join(outdir, 'plan.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: len(v) for k, v in P.items()}))

def apply(repo, outdir, od_files):
    P = json.load(open(os.path.join(outdir, 'plan.json'), encoding='utf-8'))
    lib = os.path.join(repo, 'library')
    for rel in P['to_github']:
        os.makedirs(os.path.dirname(os.path.join(lib, rel)), exist_ok=True)
        shutil.copy2(os.path.join(od_files, rel), os.path.join(lib, rel))
    conflict_copies = []
    for rel in P['conflicts']:
        cname = conflict_name(rel, 'OneDrive')
        shutil.copy2(os.path.join(od_files, rel), os.path.join(lib, cname))
        conflict_copies.append(cname)
    json.dump(conflict_copies, open(os.path.join(outdir, 'conflict_copies.json'), 'w'), ensure_ascii=False)
    write_manifest(repo_manifest(repo), os.path.join(repo, BASE_REL))
    print(json.dumps({'copied_to_github': len(P['to_github']), 'conflict_copies': conflict_copies}))

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'plan': plan(*sys.argv[2:5])
    elif cmd == 'apply': apply(*sys.argv[2:5])
    elif cmd == 'baseline': write_manifest(repo_manifest(sys.argv[2]), os.path.join(sys.argv[2], BASE_REL)); print('baseline written')
    else: sys.exit(__doc__)

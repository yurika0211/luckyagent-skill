#!/usr/bin/env python3
"""Export every chat of a decrypted QQNT nt_msg.db to text, with media.

usage: qqnt_export_all.py <plain.db> <outdir> [--qq-root <.../nt_qq/nt_data>]
                         [--no-media] [--groups-only|--c2c-only] [--limit N]

Writes one txt per chat plus manifest.csv. Media files referenced by any chat
are copied once into <outdir>/_media/ (named <hexid>.<ext>) and referenced from
the txt as `_media/<hexid>.<ext>`. Anything absent from the local cache is
reported inline as `未缓存`.
"""
import sqlite3, sys, os, re, shutil, csv, datetime, time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from qqnt_export_chat import (build_index, clean_text, elements, varint,  # noqa: E402
                              KIND, MEDIA, NOISE, MENT, TITLE, SELF_UID,
                              default_root, account_uin)


def safe(s):
    s = re.sub(r'[\\/:*?"<>|\r\n\t]+', '_', s or '').strip(' .')
    return s[:40] or 'noname'


def main():
    args = sys.argv[1:]
    db, outdir = args[0], args[1]
    root = args[args.index('--qq-root') + 1] if '--qq-root' in args else default_root()
    want_media = '--no-media' not in args
    limit = int(args[args.index('--limit') + 1]) if '--limit' in args else 0
    groups_only = '--groups-only' in args
    c2c_only = '--c2c-only' in args

    os.makedirs(outdir, exist_ok=True)
    mdir = os.path.join(outdir, '_media')
    c = sqlite3.connect('file:%s?mode=ro' % db, uri=True)

    names = {}
    for uid, nm, al in c.execute("select [40021],[40094],[41135] from recent_contact_v3_table"):
        if uid:
            names[str(uid)] = (nm or '', al or '')

    chats = []
    if not c2c_only:
        for (uid,) in c.execute("select distinct [40027] from group_msg_table "
                               "indexed by group_msg_table_idx40027_40003"):
            nm, al = names.get(str(uid), ('', ''))
            chats.append(('group', uid, nm or al or '群%s' % uid))
    if not groups_only:
        for (uid,) in c.execute("select distinct [40021] from c2c_msg_table"):
            nm, al = names.get(str(uid), ('', ''))
            chats.append(('c2c', uid, al or nm or uid))
    if limit:
        chats = chats[:limit]

    print('chats', len(chats), flush=True)
    t0 = time.time()
    idx = build_index(root) if want_media and os.path.isdir(root) else {}
    print('media index', len(idx), 'in %.0fs' % (time.time() - t0), flush=True)

    todo_copy = {}
    def save_media(hexid, ext):
        if not hexid or hexid not in idx:
            return None
        src = idx[hexid]
        dst = os.path.join(mdir, '%s.%s' % (hexid, ext))
        if hexid not in todo_copy:
            todo_copy[hexid] = (src, dst)
        return '_media/%s.%s' % (hexid, ext)

    rows_manifest = []
    for ci, (kind, uid, label) in enumerate(chats, 1):
        if kind == 'group':
            q = ("select [40050],[40020],[40800] from group_msg_table "
                 "indexed by group_msg_table_idx40027_40003 where [40027]=?")
        else:
            q = "select [40050],[40020],[40800] from c2c_msg_table where [40021]=? order by [40001]"
        try:
            rows = c.execute(q, (uid,)).fetchall()
        except Exception as e:
            print('SKIP', kind, uid, e, flush=True)
            continue
        if not rows:
            continue
        rows.sort(key=lambda r: r[0])
        out = os.path.join(outdir, '%s_%s_%s.txt' % (kind, safe(label), uid))
        saved = miss = 0
        lines = []
        for n, (ts, sender, blob) in enumerate(rows, 1):
            body = clean_text(blob)
            att = []
            for el in (elements(blob) if blob else []):
                fn = el.get(45402)
                if not isinstance(fn, bytes):
                    continue
                fname = fn.decode('utf-8', 'replace')
                ext = fname.rsplit('.', 1)[-1].lower()
                k = KIND.get(ext, '文件')
                hexid = el[45406].hex() if isinstance(el.get(45406), bytes) and len(el[45406]) == 16 else None
                rel = save_media(hexid, ext) if want_media else None
                if rel:
                    saved += 1
                    att.append('[%s] %s' % (k, rel))
                else:
                    miss += 1
                    att.append('[%s 未缓存 %s]' % (k, fname))
            txt = ' '.join([body] + att).strip() or '[空]'
            who = '我' if sender == SELF_UID else label
            lines.append('%s %s: %s' % (datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S'), who, txt))
        with open(out, 'w') as f:
            span = '%s ~ %s' % (datetime.datetime.fromtimestamp(rows[0][0]).strftime('%Y-%m-%d'),
                                datetime.datetime.fromtimestamp(rows[-1][0]).strftime('%Y-%m-%d'))
            f.write('# QQ %s <-> %s (%s %s) 共 %d 条\n# 时间 %s\n# 媒体 %d 已导出, %d 未缓存\n\n'
                    % (account_uin(root), label, kind, uid, len(rows), span, saved, miss))
            f.write('\n'.join(lines) + '\n')
        rows_manifest.append([kind, uid, label, len(rows), span, saved, miss, os.path.basename(out)])
        print('[%d/%d] %s %s %d msgs media=%d/%d (%.0fs)'
              % (ci, len(chats), kind, label, len(rows), saved, saved + miss, time.time() - t0), flush=True)

    with open(os.path.join(outdir, 'manifest.csv'), 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['type', 'id', 'name', 'msgs', 'span', 'media_saved', 'media_missing', 'file'])
        w.writerows(rows_manifest)

    print('copying %d unique media files' % len(todo_copy), flush=True)
    os.makedirs(mdir, exist_ok=True)
    done = [0]
    def cp(item):
        src, dst = item
        try:
            if not os.path.exists(dst):
                shutil.copy2(src, dst)
        except Exception as e:
            print('copy fail', src, e, flush=True)
        done[0] += 1
        if done[0] % 200 == 0:
            print('  copied %d/%d' % (done[0], len(todo_copy)), flush=True)
    with ThreadPoolExecutor(max_workers=16) as ex:
        list(ex.map(cp, todo_copy.values()))
    print('DONE chats=%d media=%d total=%.0fs' % (len(rows_manifest), len(todo_copy), time.time() - t0), flush=True)


if __name__ == '__main__':
    main()
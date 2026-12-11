#!/usr/bin/env python3
"""Dump one QQNT chat from a decrypted nt_msg.db (see qqnt_db_decrypt.go)."""
import sqlite3, sys, datetime, argparse, json

def varint(b, i):
    r = s = 0
    while i < len(b):
        c = b[i]; i += 1
        r |= (c & 0x7f) << s
        if not c & 0x80: return r, i
        s += 7
    return None, i

def walk(b, out, depth=0):
    i = 0
    while i < len(b):
        tag, j = varint(b, i)
        if tag is None: return
        w = tag & 7; f = tag >> 3
        i = j
        if w == 0:
            v, i = varint(b, i)
            if v is None: return
        elif w == 2:
            n, i = varint(b, i)
            if n is None or i + n > len(b): return
            payload = b[i:i+n]; i += n
            if depth < 3:
                walk(payload, out, depth+1)
            try:
                s = payload.decode('utf-8')
                if s and min(s) >= ' ' and len(s) > 0:
                    out.append((f, s))
            except Exception:
                pass
        elif w == 5: i += 4
        elif w == 1: i += 8
        else: return

def text_of(blob):
    out = []
    if blob: walk(blob, out)
    seen, res = set(), []
    for f, s in out:
        if s not in seen:
            seen.add(s); res.append(s)
    return res

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('db'); ap.add_argument('chat'); ap.add_argument('-n', type=int, default=0)
    ap.add_argument('--group', action='store_true')
    a = ap.parse_args()
    c = sqlite3.connect('file:%s?mode=ro' % a.db, uri=True)
    if a.group:
        q = ("select [40050],[40020],[40800],[40033],[40021] from group_msg_table indexed by group_msg_table_idx40027_40003 where [40027]=?")
    else:
        q = ("select [40050],[40020],[40800],[40033],[40021] from c2c_msg_table where [40021]=? order by [40001]")
    n = 0
    for ts, sender, blob, uin, *rest in c.execute(q, (a.chat,)):
        t = text_of(blob)
        body = ' '.join(t)
        if not body: continue
        print(datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S'), sender, '|', body[:400])
        n += 1
        if a.n and n >= a.n: break

if __name__ == '__main__':
    main()

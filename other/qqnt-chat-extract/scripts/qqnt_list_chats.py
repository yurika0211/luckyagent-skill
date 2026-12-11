#!/usr/bin/env python3
"""Index every chat in a decrypted QQNT nt_msg.db -> CSV.

usage: qqnt_list_chats.py <plain.db> [out.csv]

Columns: type,id,name,alias,msgs,first,last
  group rows: id = group uin  (group_msg_table [40027])
  c2c rows  : id = peer uid   (c2c_msg_table [40021])
Note: full-table scans can fail on corrupted pages, so the group side is
counted in [40001] windows and failures are skipped (count may be low).
"""
import sqlite3, sys, csv, datetime, os

STEP = 10 ** 13


def main():
    db = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else 'chats.csv'
    c = sqlite3.connect('file:%s?mode=ro' % db, uri=True)
    names = {}
    for uid, nm, alias in c.execute(
            "select [40021],[40094],[41135] from recent_contact_v3_table"):
        if uid:
            names[str(uid)] = (nm, alias)
    lo, hi = c.execute("select min([40001]),max([40001]) from group_msg_table").fetchone()
    g = {}
    last = lo - 1
    skipped = 0
    while last < hi:
        nxt = last + STEP
        try:
            for uid, n, mn, mx in c.execute(
                    "select [40027],count(*),min([40050]),max([40050]) from group_msg_table "
                    "where [40001]>? and [40001]<=? group by [40027]", (last, nxt)):
                a = g.setdefault(uid, [0, 0, 0])
                a[0] += n
                if mn and (not a[1] or mn < a[1]):
                    a[1] = mn
                if mx > a[2]:
                    a[2] = mx
        except Exception:
            skipped += 1
        last = nxt
    c2 = {}
    try:
        for uid, n, mn, mx in c.execute(
                "select [40021],count(*),min([40050]),max([40050]) from c2c_msg_table "
                "group by [40021]"):
            c2[uid] = [n, mn, mx]
    except Exception:
        pass
    fmt = lambda t: datetime.datetime.fromtimestamp(t).strftime('%Y-%m-%d %H:%M') if t else ''
    with open(out, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['type', 'id', 'name', 'alias', 'msgs', 'first', 'last'])
        for uid, (n, mn, mx) in sorted(g.items(), key=lambda x: -x[1][0]):
            nm, al = names.get(str(uid), (None, None))
            w.writerow(['group', uid, nm, al, n, fmt(mn), fmt(mx)])
        for uid, (n, mn, mx) in sorted(c2.items(), key=lambda x: -x[1][0]):
            nm, al = names.get(str(uid), (None, None))
            w.writerow(['c2c', uid, nm, al, n, fmt(mn), fmt(mx)])
    print(out, 'groups', len(g), 'c2c', len(c2),
          'skipped_windows', skipped, 'rows', os.path.getsize(out))


if __name__ == '__main__':
    main()

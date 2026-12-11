#!/usr/bin/env python3
"""Export one QQNT chat from a decrypted nt_msg.db to a readable txt, with media.

usage: qqnt_export_chat.py <plain.db> <chat> <out.txt> [--group] [--me UID]
                          [--name NAME] [--qq-root <.../nt_qq/nt_data>] [--no-media]

  c2c chat  : <chat> = 对方 uid (c2c_msg_table [40021])
  group chat: <chat> = 群号 uin (group_msg_table [40027]), add --group

Media (images / video / voice / files / stickers) is looked up by the 32-hex id
carried in the message element (field 45406) inside <nt_data>/{Pic,Video,Ptt,
File,Emoji} and copied into a sibling directory <out>_media/. Whatever is not in
the local cache is reported as uncached instead of being silently dropped.
Merged-forward (合并转发) messages have no local payload; their title lines are
kept.
"""
import sqlite3, sys, os, re, shutil, datetime

SELF_UID = os.environ.get('QQNT_SELF_UID', '')
DEFAULT_ROOT = ''          # resolved by default_root(); override with --qq-root or QQNT_ROOT
MEDIA_DIRS = ('Pic', 'Video', 'Ptt', 'File', 'Emoji')


def default_root():
    """Locate <...>/Tencent Files/<uin>/nt_qq/nt_data without hardcoding an account.

    QQNT is Windows-only, so under WSL the drive letter varies per machine and the
    account uin is a per-user number. Probe the usual layouts instead of baking one in.
    """
    env = os.environ.get('QQNT_ROOT')
    if env:
        return env
    import glob
    patterns = [
        '/mnt/*/Tencent Files/*/nt_qq/nt_data',
        '/mnt/*/*/Tencent Files/*/nt_qq/nt_data',
        '/mnt/*/*/*/Tencent Files/*/nt_qq/nt_data',
        os.path.expanduser('~') + '/Documents/Tencent Files/*/nt_qq/nt_data',
    ]
    for pattern in patterns:
        hits = sorted(glob.glob(pattern))
        if hits:
            return hits[0]
    return ''


def account_uin(root):
    """Extract the account number from <...>/Tencent Files/<uin>/nt_qq/nt_data."""
    parts = root.replace('\\', '/').rstrip('/').split('/')
    if 'nt_data' in parts:
        i = parts.index('nt_data')
        if i >= 2:
            return parts[i - 2]
    return '?'

def detect_self_uid(conn):
    """Infer the account owner's uid: in c2c_msg_table a sent message has a sender
    different from its peer, while a received one has sender == peer [40021]."""
    try:
        row = conn.execute(
            'select [40020] from c2c_msg_table where [40020] is not null '
            'and [40020] != [40021] limit 1').fetchone()
    except sqlite3.Error:
        return ''
    return row[0] if row and isinstance(row[0], str) else ''


NOISE = re.compile(r'multimedia\.nt\.qq\.com\.cn|/download\?appid|^Eh[A-Za-z0-9_\-]{20,}$'
                   r'|^[A-Za-z0-9_\-+/=]{32,}$|^nt_\d+$')
MENT = re.compile(r'u_[A-Za-z0-9_\-]{20,}\s*')
MEDIA = re.compile(r'.+\.(jpg|jpeg|png|gif|webp|bmp|mp4|amr|silk|mp3|pdf|docx?|xlsx?|pptx?|zip|7z|rar)$', re.I)
TITLE = re.compile(r'<title[^>]*>(.*?)</title>', re.S)

KIND = {'jpg': '图片', 'jpeg': '图片', 'png': '图片', 'gif': '图片', 'webp': '图片', 'bmp': '图片',
        'mp4': '视频', 'mp3': '语音', 'amr': '语音', 'silk': '语音'}


def varint(b, i):
    r = s = 0
    while i < len(b):
        c = b[i]; i += 1
        r |= (c & 0x7f) << s
        if not c & 0x80:
            return r, i
        s += 7
    return None, i


def walk(b, out, depth=0):
    i = 0
    while i < len(b):
        tag, j = varint(b, i)
        if tag is None:
            return
        w = tag & 7
        i = j
        if w == 0:
            v, i = varint(b, i)
            if v is None:
                return
        elif w == 2:
            n, i = varint(b, i)
            if n is None or i + n > len(b):
                return
            p = b[i:i + n]; i += n
            if depth < 3:
                walk(p, out, depth + 1)
            try:
                s = p.decode('utf-8')
                if s and min(s) >= ' ':
                    out.append(s)
            except Exception:
                pass
        elif w == 5:
            i += 4
        elif w == 1:
            i += 8
        else:
            return


def elements(b):
    """Top-level message elements (dict of field -> int/bytes)."""
    out = []

    def rec(buf, d):
        i = 0
        cur = {}
        while i < len(buf):
            tag, j = varint(buf, i)
            if tag is None:
                return
            w = tag & 7
            f = tag >> 3
            i = j
            if w == 0:
                v, i = varint(buf, i)
                if v is None:
                    return
                cur[f] = v
            elif w == 2:
                n, i = varint(buf, i)
                if n is None or i + n > len(buf):
                    return
                p = buf[i:i + n]; i += n
                cur[f] = p
                if d < 2 and f == 40800:
                    rec(p, d + 1)
            elif w == 5:
                i += 4
            elif w == 1:
                i += 8
            else:
                return
        out.append(cur)

    rec(b, 0)
    return out


def build_index(root):
    idx = {}
    for sub in MEDIA_DIRS:
        base = os.path.join(root, sub)
        for dirpath, _, files in os.walk(base):
            for fn in files:
                key = fn.split('_')[0].split('.')[0].lower()
                if len(key) >= 16:
                    idx.setdefault(key, os.path.join(dirpath, fn))
    return idx


def clean_text(blob):
    out = []
    if blob:
        walk(blob, out)
    keep = []
    for s in out:
        if '<msg ' in s or 'serviceID=' in s:
            titles = [re.sub(r'<[^>]+>', '', t).strip() for t in TITLE.findall(s)]
            titles = [t for t in titles if t][:3]
            keep.append('[合并转发] ' + ' / '.join(titles) if titles else '[合并转发]')
            continue
        if NOISE.search(s):
            continue
        if MEDIA.match(s) or '[动画表情]' in s:
            continue
        s = MENT.sub('', s).strip()
        if not s or s in keep:
            continue
        keep.append(s)
    return ' '.join(keep).strip()


def main():
    args = [a for a in sys.argv[1:]]
    db, chat, out = args[0], args[1], args[2]
    group = '--group' in args
    me_arg = args[args.index('--me') + 1] if '--me' in args else SELF_UID
    name = args[args.index('--name') + 1] if '--name' in args else '对方'
    root = args[args.index('--qq-root') + 1] if '--qq-root' in args else default_root()
    want_media = '--no-media' not in args

    idx = build_index(root) if want_media and os.path.isdir(root) else {}
    mdir = os.path.splitext(out)[0] + '_media'
    c = sqlite3.connect('file:%s?mode=ro' % db, uri=True)
    me = me_arg or detect_self_uid(c)
    if not me:
        sys.stderr.write('warning: 无法判断本人 uid，所有消息都会显示为对方名；'
                         '用 --me <uid> 或 QQNT_SELF_UID 指定\n')
    if group:
        q = ("select [40050],[40020],[40800] from group_msg_table "
             "indexed by group_msg_table_idx40027_40003 where [40027]=?")
        title = '群 %s' % chat
    else:
        q = "select [40050],[40020],[40800] from c2c_msg_table where [40021]=? order by [40001]"
        title = name
    rows = c.execute(q, (chat,)).fetchall()
    rows.sort(key=lambda r: r[0])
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
            kind = KIND.get(ext, '文件')
            hexid = None
            if isinstance(el.get(45406), bytes) and len(el[45406]) == 16:
                hexid = el[45406].hex()
            src = idx.get(hexid) if hexid else None
            if src and want_media:
                os.makedirs(mdir, exist_ok=True)
                dst = os.path.join(mdir, '%05d_%s' % (n, os.path.basename(src)))
                if not os.path.exists(dst):
                    shutil.copy2(src, dst)
                saved += 1
                att.append('[%s] %s' % (kind, os.path.basename(mdir) + '/' + os.path.basename(dst)))
            else:
                miss += 1
                att.append('[%s 未缓存 %s]' % (kind, fname))
        txt = ' '.join([body] + att).strip() or '[空]'
        who = '我' if sender == me else name
        lines.append('%s %s: %s' % (datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S'), who, txt))
    with open(out, 'w') as f:
        span = ('%s ~ %s' % (datetime.datetime.fromtimestamp(rows[0][0]).strftime('%Y-%m-%d'),
                             datetime.datetime.fromtimestamp(rows[-1][0]).strftime('%Y-%m-%d'))) if rows else '-'
        f.write('# QQ %s <-> %s 共 %d 条\n# 时间 %s\n# 媒体 %d 个已导出, %d 个未缓存\n\n'
                % (account_uin(root), title, len(rows), span, saved, miss))
        f.write('\n'.join(lines) + '\n')
    print('%s msgs=%d media_saved=%d media_missing=%d span=%s' % (out, len(rows), saved, miss, span))


if __name__ == '__main__':
    main()
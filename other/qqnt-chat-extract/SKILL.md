---
name: qqnt-chat-extract
description: Recover and read QQNT (Windows QQ 9.x) local chat history offline. Use when the task is to view, export, or search a QQ account's conversations from its on-disk nt_msg.db, or when a QQ .bak / MsgBackup export must be inspected and the SQLCipher key is unknown.
metadata:
  version: "1"
---

# QQNT chat extract

Goal: turn a live QQNT install into readable text chat logs, without logging in
through the GUI. Four stages, each independently useful:

1. find the account data dir and DB,
2. recover the 16-char SQLCipher key from the running `QQ.exe` memory,
3. decrypt `nt_msg.db` to plaintext SQLite,
4. index chats and export one chat to `txt`.

Scope: only run this on an account and machine the user owns or is authorized to
inspect. Do not install software; everything here uses Go and Python stdlib plus
built-in Windows PowerShell.

## 1. Locate data

```bash
# QQ 9.x keeps one directory per account, named after the uin. The install drive
# and directory vary per machine, so find it rather than assuming:
ls "/mnt/<drive>/<QQ install dir>/Tencent Files/"          # subdirs = account numbers
ls "/mnt/<drive>/<QQ install dir>/Tencent Files/<uin>/nt_qq/nt_db/"
```

The scripts probe the usual layouts themselves; override with `--qq-root` or the
`QQNT_ROOT` environment variable when your install lives somewhere else. Likewise
point `QQNT_SELF_UID` (or `--me`) at the account owner's uid if it can't be
detected, so sent messages are attributed to 我 instead of the peer.

`nt_msg.db` (message store, can be many GB) plus `nt_db/*.db` (contacts, groups)
contain the data. `MsgBackup/` holds GUI-export working copies; a user-supplied
`*.bak` is a ZIP whose `db/*` members are `MSG0` containers, see
`references/schema.md#bak-containers` — those are server-sealed and cannot be
decrypted with the local key.

Copy nothing out of the Windows drive if it is nearly full: decrypt on the Linux
side (`/tmp`) instead.

## 2. Recover the key from memory

QQNT keeps the key material in process memory as plain ASCII, but not as a
standalone string, so a substring scan for known constants fails. Dump short
ASCII runs from every `QQ.exe` process, then brute-force 16-byte windows against
the DB's own HMAC.

From WSL (paths must be reachable by Windows PowerShell via `\\wsl.localhost`):

```bash
# scripts/strings2.ps1 references \\wsl.localhost\Ubuntu\tmp\memstr2.cs and writes C:\...\Temp\qmem\k16_<pid>.txt
cp scripts/memstr2.cs /tmp/memstr2.cs
/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe -NoProfile \
  -ExecutionPolicy Bypass -File "$(wslpath -w scripts/strings2.ps1)"
```

Only the process that opened the DB will contain the right window; the scan may
look empty for others. Then:

```bash
cd scripts && GOWORK=off go build -o /tmp/keyscan qqnt_key_scan.go
/tmp/keyscan "<path to nt_msg.db>" /mnt/c/Users/<user>/AppData/Local/Temp/qmem/k16_*.txt
# -> HIT: <16 chars>   or   no hit
```

`qqnt_key_scan.go` slides a 16-byte window over the dumps, derives
`PBKDF2-HMAC-SHA512(key, salt, 4000, 32)` where `salt = file[0x400:0x410]`,
computes the HMAC-SHA1 of page 1, and exits on the first match.

If nothing matches, widen the input: dump wider printable runs (8–80 bytes,
`memstr.cs`) and also 8 KB contexts around `HMAC_SHA1` strings
(`memscan.cs` + `scan3.ps1`). If the DB has migrated to a different KDF, see
`references/schema.md#sqlcipher-parameters` for the variants to try
(iterations 64000/256000, SHA1/SHA256, reserve 80).

## 3. Decrypt the DB

```bash
cd scripts && GOWORK=off go build -o /tmp/qqdec_bin qqnt_db_decrypt.go
/tmp/qqdec_bin -in "<nt_msg.db>" -out /tmp/dec/nt_msg.plain.db -key '<KEY>'
# stderr: pages=N bad=0
```

Expect `bad=0`; a single `badHMAC page=<n>` almost always means a sparse/zero
page in the source (a normal NTFS hole), not a wrong key.

Page reconstruction rules that make the output a valid SQLite file:

- every output page is a full 4096 bytes,
- the last 48 bytes of each page (IV + HMAC) are overwritten with zeros,
- page 1 gets `SQLite format 3\0` written at offset 0 (the 16 salt bytes are not
  part of the plaintext page),
- plaintext page 1 keeps `reserved space = 80` in its header; the DB stays
  readable with 4096-byte pages because sqlite honours that header value.

Sanity check the result:

```bash
python3 -c "import sqlite3;c=sqlite3.connect('file:/tmp/dec/nt_msg.plain.db?mode=ro',uri=True);print(c.execute('select count(*) from sqlite_master').fetchone())"
```

## 4. Index chats and export

```bash
python3 scripts/qqnt_list_chats.py /tmp/dec/nt_msg.plain.db /tmp/dec/chats.csv
column -s, -t < /tmp/dec/chats.csv | head -30
```

Columns: `type,id,name,alias,msgs,first,last`. `name` is the QQ nickname
(`[40094]`), `alias` the name the user may actually know them by (`[41135]`,
often a group card or a second remark) — match the user's wording against both.

Export one chat:

```bash
# single chat: id = peer uid
python3 scripts/qqnt_export_chat.py /tmp/dec/nt_msg.plain.db '<u_XXX>' out.txt --name 对方名
# group: id = group uin
python3 scripts/qqnt_export_chat.py /tmp/dec/nt_msg.plain.db '<group uin>' out.txt --group --name 群名
```

Output format: `YYYY-MM-DD HH:MM:SS 我|对方: text`, media collapsed to `[媒体]`,
merged-forward XML collapsed to its `brief`. Add `--me <uid>` when the account
owner's uid differs from the default in the script (`SELF_UID`).

To write the export somewhere the user can open from Windows, use a project dir
and hand over both paths:

```bash
wslpath -w /path/to/out.txt      # \\wsl.localhost\Ubuntu\...
```

`scripts/qqnt_dump_chat.py` is a thinner variant that prints to stdout
(useful for a quick peek with `-n 20`).

## Pitfalls

- **Corrupt pages break full scans.** `select ... from group_msg_table order by ...`
  or `group by` without an index returns `database disk image is malformed`.
  Count/index with `indexed by group_msg_table_idx40027_40003` (groups) and let
  the chunked windows in `qqnt_list_chats.py` skip unreadable ranges; report the
  skipped windows instead of pretending the count is complete.
- **`[40002]` is not a chat id.** In both message tables it is a random 60-bit
  per-message id. Groups are keyed by `[40027]`, single chats by `[40021]`.
- **Message text is protobuf, not a column.** Bodies live in the `[40800]` BLOB;
  walk it as protobuf and collect length-delimited UTF-8 fields. `[40020]` holds
  the sender uid, not text.
- **Timestamps** are `[40050]` unix seconds; ordering by `[40001]` is
  approximately chronological but sort by timestamp before writing.
- Read the DB with `mode=ro` and `immutable`-style access; never write to the
  source or to a `MsgBackup` directory.
- Column numbers, sender/direction fields, and the `.bak` container layout are
  in `references/schema.md`.
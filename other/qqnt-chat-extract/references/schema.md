# QQNT on-disk layout and schema (QQ 9.9.x, Windows)

Evidence: QQ `9.9.33-52230` on a QQ 9.9.x Windows install; `nt_msg.db` =
5,689,671,680 bytes (1,389,220 pages of 4096). Layout is
`<install>\Tencent Files\<uin>\nt_qq\nt_data`; account numbers and machine
paths are omitted on purpose.

## SQLCipher parameters

- page size 4096, reserve 48 bytes per page
- salt = raw file bytes `[0x400:0x410]` (first 16 bytes of page 1 ciphertext)
- key = `PBKDF2-HMAC-SHA512(key_or_password, salt, 4000, 32)`
- HMAC key = `PBKDF2-HMAC-SHA512(key, salt ^ 0x3a, 2, 32)`
- page 1: ciphertext starts at offset 16 (the salt is stored in the clear there),
  other pages start at 0
- page tail: `IV(16) || HMAC-SHA1(20)`, MAC input = `ciphertext || iv || LE32(pageNo)`
- decrypted page: write 4096 bytes, zero the last 48, and put
  `SQLite format 3\0` at page-1 offset 0

Variants worth trying when the HMAC does not verify: iterations
{4000, 64000, 256000}, SHA1/SHA256 PRF, reserve {16, 32, 36, 48, 80}, or a key
that is already the raw 32-byte derived key.

Brute-force check is page 1 only:

```
k  = pbkdf2_sha512(candidate, salt, 4000, 32)
hk = pbkdf2_sha512(k, salt^0x3a, 2, 32)
HMAC_SHA1(hk, ct || iv || 01 00 00 00) == page[4096-32 : 4096-12]
```

## Message tables

`c2c_msg_table` and `group_msg_table` share the same numeric columns (schema
captured from `sqlite_master`, values are INTEGER unless noted):

| column | meaning |
| --- | --- |
| `[40001]` | PK, message id (increases with time, ~6e18) |
| `[40002]` | random 60-bit per-message id — **not** a chat id |
| `[40003]` | sequence inside the conversation |
| `[40010]` | chat type (1 = c2c, 2 = group) |
| `[40011]`, `[40012]`, `[40013]` | element / message type and direction flags |
| `[40020]` | sender uid (`u_xxx` for c2c, `u_xxx` or empty for group) |
| `[40021]` | **c2c: conversation peer uid**; also the key in `recent_contact` |
| `[40027]` | **group: group uin**; c2c rows carry a small type value |
| `[40030]`, `[40033]` | sender uin |
| `[40050]` | unix seconds |
| `[40090]` | TEXT, usually empty |
| `[40800]` | BLOB, protobuf body — this is where the message text is |
| `[40900]` and other `xxx` BLOBs | attachments / previews |

Reading the body: walk `[40800]` as protobuf wire format and keep all
length-delimited fields that decode as UTF-8. Text field number seen around
47713, but it varies, so collect generically. Media messages also carry
`filenames`, `/download?appid=...` URLs and `Eh...` fileid blobs; drop those and
label the message `[媒体]`. Merged forwards appear as `serviceID="35"` XML with a
`brief="[聊天记录]"` attribute.

Indexes present: `group_msg_table_idx40027_40003`,
`group_msg_table_idx40027_40002_40005`, `c2c_msg_table_idx40027_40003`,
`c2c_msg_table_idx40011_40012_40027`. Use them explicitly — a plain full scan
raises `database disk image is malformed` when an unreadable page is reached.

## Conversation index table

`recent_contact_v3_table` (663 rows on this account): `[40021]` = uid or group
uin as text, `[40094]` = nickname / group name, `[40093]` = remark,
`[41135]` = secondary name (group card or a second alias, usually the name the
user recognizes), `[41110]` = avatar path, `[40050]` = last activity,
`[41102]` = PK.

Note `[41135]` is what the user's everyday name for a contact often matches:
uid `u_URbpBR9koLWv2fuDOJHVvg` had `[40094] = Apple Candy` but
`[41135] = 善良的蛆`; uid `u_IfaandL9mxBkYc1nxVSFUQ` had `[40094] = 魔王` but
`[41135] = 涵豆糖 0106`.

## .bak containers

A GUI export (`*.bak` from 消息管理器) is a ZIP with `db/<32 hex>` members plus
`files/*`. Each `db/` member starts with:

```
00: "SQLite header 3\0" 04 00 20 00
20: "MSG0" LE32 len, then protobuf-ish {field2: 128 hex chars, field3: varint}
40: zeros up to 0x400
400: high-entropy body, length a multiple of 4096
```

The 128-hex blob differs per member, so it looks like a per-file salt, but
neither it nor the live key verifies any page HMAC, and no plaintext SQLite
structures appear after decryption with the SQLCipher parameters above. The
matching working copies under `MsgBackup/<hash>/` (larger, freshly written) are
`MSG0` structs whose UTF-16LE column names are XORed with the following byte
(keys `0xeb`, `0xe5`, ...); decoding them yields `bValidInit` and
`bufSvrSealEnc`, i.e. the exported payload is sealed with server-side material.
Practical conclusion: a `.bak` can only be read after QQ imports it; recover the
same history from the live `nt_msg.db` instead.

## Known corruption shape

On this 5.69 GB DB one source page was an all-zero hole (ciphertext page 262144,
1-indexed), and two `group_msg_table` PK ranges are unreadable:
`(7535276024253096465, 7536603117419212606)` and
`(7715760694844891641, 7717087788011007782)`, ~143k rows. Replacing the
all-zero page with zeros in the output does not repair the b-tree; per-chat
indexed queries still work.
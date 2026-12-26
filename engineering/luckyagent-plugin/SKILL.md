---
name: luckyagent-plugin
description: Build a LuckyAgent plugin end to end — decide the shape (MCP server, skill, command, agent, hook), write the plugin.json manifest, implement a zero-dependency stdio MCP server, wire OAuth or API keys, add an offline test harness, then validate, install and ship it. Use when the user wants to "make a plugin for X", wrap an API as LuckyAgent tools, extend LuckyAgent with a new integration, or review and optimize MCP tool catalogs, permissions and token costs.
---

# Building a LuckyAgent plugin

A plugin is a **declarative bundle**: a directory with a `plugin.json` manifest plus the resources it names. LuckyAgent reads the manifest, validates it, and loads whatever it points at. Nothing runs at install time — the manifest is data, not code.

The single most common mistake is treating this as "write an MCP server". The manifest decides *what* gets loaded; the MCP server is only one of five possible payloads. Pick the payload first, then write it.

For MCP development or optimization, follow [catalog design and offline checks](references/catalog.md) before changing handlers. Keep deployment separate from local verification.

## Step 0 — Pick the shape

| The user wants… | Payload | Cost |
|---|---|---|
| Real capabilities: call an API, touch the filesystem, run a command | **MCP server** | High — you write and test a server |
| A reusable workflow the agent should follow | **skill** (`skills/`) | Low — Markdown |
| A slash command with fixed arguments | **command** (`commands/`) | Low — Markdown + frontmatter |
| A named sub-agent persona | **agent** (`agents/`) | Low — Markdown |
| To react to lifecycle events | **hook** (`hooks`) | Medium — runs on every event |

Most "make a plugin for X" requests mean **MCP server**. Confirm before building: a skill is often the better answer when the capability is judgement, not an API call.

A plugin may combine payloads. A server plus a skill that teaches the agent when to use its tools is the strongest combination — the skill carries the judgement, the server carries the capability.

## Step 1 — Lay out the directory

```
luckyagent-plugin-<name>/
├── plugin.json          # manifest — required
├── README.md            # install + auth + tool table
├── LICENSE              # MIT unless the upstream forbids it
├── .gitignore           # token.json, node_modules/, *.tmp
├── scripts/
│   ├── run-mcp.sh       # launcher — resolves node itself
│   ├── <name>-mcp.mjs   # stdio JSON-RPC server
│   ├── auth.mjs         # only if the API needs OAuth
│   └── lib/
│       ├── config.mjs   # paths, token storage, 0600
│       └── <name>-api.mjs  # HTTP client + response shaping
└── tests/
    ├── run-all.sh       # syntax + smoke + manifest
    └── smoke.mjs        # offline, no credentials
```

Keep the plugin **self-contained**. Zero npm dependencies is the default and it is not hard: `fetch` is built in, and every API you are likely to wrap speaks JSON over HTTPS. A plugin with a `node_modules` is a plugin that breaks on someone else's machine.

## Step 2 — Write the manifest

`plugin.json` at the bundle root. Required: `name` (lowercase slug, ≤48 chars, single hyphens) and `version` (strict semver).

```json
{
  "name": "tencent-map",
  "version": "0.1.0",
  "description": "Tencent Map tools as a local stdio MCP server: geocode, POI search, routing, weather. Zero npm dependencies.",
  "license": "MIT",
  "keywords": ["tencent", "map", "geocode", "mcp", "luckyagent"],
  "mcpServers": {
    "tencent-map": {
      "type": "stdio",
      "command": "/bin/sh",
      "args": ["${LUCKY_PLUGIN_ROOT}/scripts/run-mcp.sh"],
      "env": { "NODE_NO_WARNINGS": "1" },
      "timeout_seconds": 60
    }
  }
}
```

`${LUCKY_PLUGIN_ROOT}` expands to the bundle root at load time. Use it for every path — absolute paths break the moment the plugin moves, and they leak the author's home directory into a public repo.

See [references/manifest.md](references/manifest.md) for the full field list, the MCP server schema, and the exact validation rules.

## Step 3 — Launch through a shell script

Never put `node` directly in `command`. LuckyAgent spawns plugins with a minimal environment, and `node` is frequently not on that `PATH` — the plugin silently fails to start and the tools just do not appear.

`scripts/run-mcp.sh` resolves the interpreter itself:

```sh
#!/bin/sh
set -eu
ROOT=${LUCKY_PLUGIN_ROOT:-$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)}

find_node() {
    [ -n "${MYPLUGIN_NODE_BIN:-}" ] && [ -x "${MYPLUGIN_NODE_BIN}" ] && { printf '%s' "${MYPLUGIN_NODE_BIN}"; return 0; }
    for candidate in "$(command -v node 2>/dev/null || true)" \
        "$HOME/.local/bin/node" "$HOME/.nvm/versions/node/"*/bin/node \
        /usr/local/bin/node /usr/bin/node; do
        [ -n "$candidate" ] || continue
        [ -x "$candidate" ] || continue
        printf '%s' "$candidate"; return 0
    done
    return 1
}

NODE_BIN=$(find_node) || { echo "plugin: cannot find node; set MYPLUGIN_NODE_BIN" >&2; exit 127; }
exec "$NODE_BIN" "$ROOT/scripts/<name>-mcp.mjs"
```

`exec` matters: it replaces the shell so signals reach the server directly and the process tree stays one level deep.

## Step 4 — Implement the stdio server

JSON-RPC 2.0 over stdio. **stdout is the protocol channel** — one JSON object per line. Every diagnostic goes to stderr. A stray `console.log` corrupts the stream and produces a confusing parse error far from its cause.

Handle these protocol methods: `initialize`, `notifications/initialized`, `ping`, `tools/list`, `tools/call`. Unknown methods return `-32601`.

The error discipline that separates a usable plugin from a frustrating one:

- **Tool failures return `isError: true` with a readable message**, never a thrown crash. The agent can read an error and retry; it cannot read a stack trace.
- **Include a `how to fix` hint.** `401` → "run `node scripts/auth.mjs`". A missing key → the exact URL to get one. This is the difference between a plugin the user can unblock alone and one that needs you.
- **Never leak the token** into an error message or a status response. Report `access_token: 有/无`, never the value.

See [references/mcp-stdio.md](references/mcp-stdio.md) for the framing reader, the dispatch switch, and the error-shape helper.

## Step 5 — Handle credentials

Two shapes, and they are not interchangeable:

**API key** — store at `~/.<name>-mcp/key.json`, `chmod 0700` on the directory and `0600` on the file. Also accept an environment variable (`MYPLUGIN_KEY`) so CI and ephemeral setups work. Provide `scripts/config.mjs set-key <key>` and a `test` subcommand that proves the key works.

**OAuth** — loopback flow with PKCE: bind an ephemeral port on `127.0.0.1`, build the authorize URL with `code_challenge`, open the browser, catch the redirect, exchange the code. Always offer `--manual` for headless and remote machines. Persist `access_token`, `refresh_token`, `expires_at`, and refresh proactively before expiry rather than after a 401.

Request the **narrowest scope that works**. `calendar.events` + `calendar.readonly` instead of full `calendar`; `gmail.readonly` + `gmail.send` instead of `mail.google.com`. A user is far more likely to authorize a plugin that cannot read their entire mailbox.

See [references/auth.md](references/auth.md) for both flows.

## Step 6 — Test offline

The test suite must pass **without network and without credentials**. Anything else is a test that fails in CI and rots.

Spawn the real server as a child process and drive JSON-RPC over its stdin. Assert on:

- `initialize` returns the right `serverInfo` and a supported `protocolVersion`
- `tools/list` returns the expected tool count and every tool has an `inputSchema`
- unknown method → `-32601`; malformed JSON → `-32700`
- a tool called without credentials → `isError: true` with an actionable message, **not a crash**
- token file lands at `0600`

Point the plugin at a temp directory via its config env var so the suite never touches the real `~/.<name>-mcp/`.

`tests/run-all.sh` runs `node --check` on every file, then the smoke suite, then validates the manifest. See [references/testing.md](references/testing.md) for the harness.

## Step 7 — Validate, install, ship

```sh
lh plugin validate .                      # manifest + resources
sh tests/run-all.sh                      # must be green
```

Only install or change trust when explicitly authorized. For authorized deployment use the positional source path.

```sh
lh plugin install . --trust
lh plugin list                           # confirm enabled + trusted
```

`--trust` is required: it is the explicit acknowledgement that this version's MCP commands and hooks may execute. Without it the server is registered but never started.

**Install does not hot-reload.** The CLI prints `插件变更已保存；当前运行实例未重载，请重启 LuckyAgent 运行实例后生效。` — the tools will not exist in the current session until LuckyAgent restarts. Say so explicitly; otherwise the user tests, sees nothing, and assumes the plugin is broken.

## Anti-patterns

- **`--path` flag.** It does not exist. `lh plugin install <source>` takes the path positionally.
- **Absolute paths in `plugin.json`.** Use `${LUCKY_PLUGIN_ROOT}`. Absolute paths break on move and leak the home directory.
- **`command: "node"`.** Minimal spawn environment, no `PATH` guarantee. Use the launcher script.
- **Logging to stdout.** Corrupts the JSON-RPC stream. stderr only.
- **Throwing on tool errors.** Return `isError: true` with a hint. A crash tells the agent nothing.
- **Committing `token.json`.** Put it in `.gitignore` before the first commit, not after.
- **Over-broad OAuth scopes.** Requesting full account access for one feature is how plugins get distrusted.
- **Skipping the restart note.** The most common "your plugin doesn't work" report is a missing restart.
- **Tests that need a real account.** They will not run anywhere but your machine.

## Shipping checklist (installation and restart only when authorized)

- [ ] `lh plugin validate .` → `Valid: <name>@<version>`
- [ ] `sh tests/run-all.sh` → all green, offline
- [ ] `lh plugin install . --trust` → enabled + trusted
- [ ] `lh plugin list` shows the plugin with no `ERROR` column
- [ ] `.gitignore` covers token files
- [ ] No secrets, no absolute paths, no `node_modules` in the repo
- [ ] README documents the auth step and the restart requirement
- [ ] Told the user to restart LuckyAgent

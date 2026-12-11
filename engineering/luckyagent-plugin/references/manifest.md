# plugin.json manifest reference

Verified against `luckyagent-plugins/manifest.go`. The loader reads the manifest as data — no plugin code runs during validation.

## Discovery order

`Read(root)` checks these paths in order and takes the **first that exists**:

1. `.lucky-plugin/plugin.json` — `lucky` format
2. `plugin.json` — `lucky` format
3. `.codex-plugin/plugin.json` — `codex`
4. `.claude-plugin/plugin.json` — `claude`

An invalid preferred manifest is an **error**, never silently replaced by a later format. If `.lucky-plugin/plugin.json` exists but is broken, the plugin fails to load rather than falling back.

## Top-level fields

**Required:** `name`, `version`.

| Field | Type | Rules |
|---|---|---|
| `name` | string | Lowercase slug, 1–48 chars, `^[a-z0-9]+(?:-[a-z0-9]+)*$` |
| `version` | string | Strict semver `1.2.3`, optional `-prerelease` / `+build` |
| `description` | string | Shown in `lh plugin list` |
| `author` / `authors` | string / array | Free-form |
| `homepage` | string | URL |
| `repository` | string | URL |
| `license` | string | SPDX id, `MIT` by default |
| `keywords` | array | Discovery |
| `category` | string | Grouping |
| `displayName` | string | Human-facing name |
| `interface` | object | UI hints |
| `skills` | array/string | Paths, default `skills` |
| `commands` | array/string | Paths, default `commands` |
| `agents` | array/string | Paths, default `agents` |
| `hooks` | object | Lifecycle hooks |
| `mcpServers` | object | MCP server map |

### Unknown fields are rejected

Any **non-empty** field outside that list is a hard error:

```
plugin manifest field "capabilities" is unsupported; this capability will not be loaded
```

Empty values (`""`, `[]`, `{}`, `null`, `0`, `false`) are ignored, so a placeholder is harmless. The rejection exists because an unknown field may describe an execution capability the runtime does not implement — accepting it would falsely promise compatibility.

## Resource paths

`skills`, `commands`, `agents` accept either a string or an array of strings, resolved relative to the bundle root. Omit the field and the loader looks for a directory of that name; if absent, the resource is simply empty (not an error).

Each collected Markdown file may carry YAML frontmatter. In v0.1 the **only** supported keys are:

```
name  description  argument-hint  title  author  license  tags
```

Anything else fails validation — including `model`, `tools`, `allowed-tools`.

## mcpServers

Either inline, or a string path to a JSON file:

```json
{ "mcpServers": "./mcp.json" }
```

An inline wrapper form is also accepted when it is the **only** key:

```json
{ "mcpServers": { "mcpServers": { "myserver": { ... } } } }
```

`mcp_servers` is an accepted alias for `mcpServers`, but using **both** is an error.

Server names must match `^[a-zA-Z0-9][a-zA-Z0-9_.-]{0,63}$`.

### Server fields

| Field | Type | Notes |
|---|---|---|
| `transport` | `stdio` \| `http` | Alias: `type`. Inferred from `url` if omitted |
| `command` | string | stdio only, required |
| `args` | array | stdio only |
| `env` | object | stdio only |
| `cwd` | string | stdio only |
| `url` | string | http only, required |
| `credential_ref` | string | http only. Alias: `credentialRef` |
| `timeout_seconds` | number | 0–3600. Alias: `timeoutSeconds` |
| `disabled` | bool | Skip this server |

Unsupported fields are rejected with:

```
unsupported field "headers" (only stdio/http without headers or OAuth are supported)
```

### Transport rules

- **stdio** — needs `command`, must not set `url`, must not set `credential_ref`.
- **http** — needs `url`, must not set `command`/`args`/`env`/`cwd`.
- `timeout_seconds` outside `0..3600` is an error.
- Env var names may not be empty or contain `=` or NUL; values may not contain NUL.

### Path expansion

`command`, `url`, every `args` entry, and every `env` value are run through `expandRoot`, which substitutes:

```
${LUCKY_PLUGIN_ROOT}    ${CODEX_PLUGIN_ROOT}    ${CLAUDE_PLUGIN_ROOT}
```

All three resolve to the bundle root, so a plugin stays portable across hosts. **Use `${LUCKY_PLUGIN_ROOT}`** — absolute paths break on move and leak the author's home directory.

## Trust

`mcpServers` and `hooks` are **execution** capabilities. They load only for trusted plugins:

```sh
lh plugin install . --trust
```

Without `--trust` the manifest validates and the bundle is recorded, but the server is never spawned and its tools never appear. `lh plugin list` shows a `TRUSTED` column — `false` there explains "the plugin is installed but I have no tools".

## Minimal working manifest

```json
{
  "name": "my-api",
  "version": "0.1.0",
  "description": "My API tools as a local stdio MCP server.",
  "license": "MIT",
  "keywords": ["my-api", "mcp", "luckyagent"],
  "mcpServers": {
    "my-api": {
      "type": "stdio",
      "command": "/bin/sh",
      "args": ["${LUCKY_PLUGIN_ROOT}/scripts/run-mcp.sh"],
      "env": { "NODE_NO_WARNINGS": "1" },
      "timeout_seconds": 60
    }
  }
}
```

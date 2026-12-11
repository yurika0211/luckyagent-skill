# Offline test harness reference

The suite must pass **with no network and no credentials**. A test that needs a real account runs on exactly one machine and rots everywhere else — including CI, where it will be skipped until someone deletes it.

Spawn the real server as a child process and drive JSON-RPC over its stdin. That tests the actual protocol surface, not a mock of it.

## Client harness

```js
import { spawn } from 'node:child_process';

class Client {
    constructor(env) {
        this.proc = spawn(process.execPath, [SERVER], {
            env: { ...process.env, ...env },
            stdio: ['pipe', 'pipe', 'pipe'],
        });
        this.buffer = '';
        this.pending = new Map();
        this.nextId = 1;
        this.stderr = '';

        this.proc.stdout.on('data', (chunk) => {
            this.buffer += chunk.toString('utf8');
            let index;
            while ((index = this.buffer.indexOf('\n')) !== -1) {
                const line = this.buffer.slice(0, index).trim();
                this.buffer = this.buffer.slice(index + 1);
                if (!line) continue;
                let message;
                try {
                    message = JSON.parse(line);
                } catch {
                    continue;                       // not ours to judge here
                }
                const waiter = this.pending.get(message.id);
                if (waiter) {
                    this.pending.delete(message.id);
                    waiter(message);
                }
            }
        });
        this.proc.stderr.on('data', (chunk) => {
            this.stderr += chunk.toString('utf8');
        });
    }

    request(method, params) {
        const id = this.nextId++;
        const payload = { jsonrpc: '2.0', id, method, ...(params ? { params } : {}) };
        return new Promise((resolve, reject) => {
            const timer = setTimeout(() => {
                this.pending.delete(id);
                reject(new Error(`timeout waiting for ${method}`));
            }, 10_000);
            this.pending.set(id, (message) => {
                clearTimeout(timer);
                resolve(message);
            });
            this.proc.stdin.write(JSON.stringify(payload) + '\n');
        });
    }

    notify(method, params) {
        this.proc.stdin.write(JSON.stringify({ jsonrpc: '2.0', method, ...(params ? { params } : {}) }) + '\n');
    }

    close() {
        this.proc.stdin.end();
        return new Promise((resolve) => this.proc.once('exit', resolve));
    }
}
```

The per-request timeout is not optional. A server that deadlocks on a malformed message otherwise hangs the suite until CI's job timeout, and the failure looks like infrastructure rather than a bug.

## Isolation

Point the plugin at a temp directory so the suite never touches the real `~/.<name>-mcp/`:

```js
const home = fs.mkdtempSync(path.join(os.tmpdir(), 'plugin-smoke-'));
const env = {
    MYPLUGIN_HOME: home,
    MYPLUGIN_TOKEN_PATH: path.join(home, 'token.json'),
    MYPLUGIN_OAUTH_KEYS: path.join(home, 'missing-keys.json'),
    MYPLUGIN_CLIENT_ID: '',
    MYPLUGIN_CLIENT_SECRET: '',
};
```

Blank the credential env vars explicitly. A developer with `MYPLUGIN_KEY` exported would otherwise get a green suite that proves nothing about the unauthenticated path — which is the path every new user hits first.

## What to assert

```js
// 1. handshake
const init = await client.request('initialize', {
    protocolVersion: '2025-06-18',
    capabilities: {},
    clientInfo: { name: 'smoke', version: '0.0.0' },
});
assert('initialize returns serverInfo', init.result?.serverInfo?.name === SERVER_NAME);
assert('initialize picks a supported protocol',
    SUPPORTED_PROTOCOLS.includes(init.result?.protocolVersion));

client.notify('notifications/initialized');

// 2. tool inventory
const list = await client.request('tools/list');
const tools = list.result?.tools || [];
assert('tools/list returns N tools', tools.length === EXPECTED_TOOL_COUNT, `got ${tools.length}`);
for (const expected of EXPECTED_TOOLS) {
    assert(`tool present: ${expected}`, tools.some((t) => t.name === expected));
}
assert('every tool has an inputSchema',
    tools.every((t) => t.inputSchema && t.inputSchema.type === 'object'));

// 3. protocol errors
assert('unknown method → -32601', (await client.request('does/not/exist')).error?.code === -32601);

// 4. unauthenticated status: actionable, not a crash
const status = await client.request('tools/call', { name: 'myapi_status', arguments: {} });
const text = status.result?.content?.[0]?.text || '';
assert('status succeeds without credentials', status.result?.isError === false);
assert('status explains how to authorize', /auth\.mjs/.test(text));

// 5. a real API tool with no credentials: clean error
const call = await client.request('tools/call', { name: 'myapi_search', arguments: { query: 'x' } });
assert('API tool without credentials is an error result', call.result?.isError === true);

// 6. unknown tool
const bad = await client.request('tools/call', { name: 'myapi_nope', arguments: {} });
assert('unknown tool → isError', bad.result?.isError === true);

// 7. missing required argument → validation error, not a crash
const invalid = await client.request('tools/call', {
    name: 'myapi_create',
    arguments: { start: '2026-12-12' },
});
assert('missing required arg is an error', invalid.result?.isError === true);
```

Cases 4–7 are the ones that catch real bugs. A plugin that crashes on a missing credential or a missing argument is a plugin the agent cannot recover from — it just stops working with no explanation.

## Malformed input

```js
const malformed = await new Promise((resolve) => {
    const proc = spawn(process.execPath, [SERVER], { env: { ...process.env, ...env }, stdio: ['pipe', 'pipe', 'pipe'] });
    let out = '';
    proc.stdout.on('data', (chunk) => { out += chunk.toString('utf8'); });
    proc.stdin.write('this is not json\n');
    setTimeout(() => {
        proc.stdin.end();
        resolve(out.trim());
    }, 700);
});
assert('malformed JSON → -32700 parse error', malformed.includes('-32700'));
```

## Pure functions

Anything that parses input is worth testing without a server at all:

```js
const { parseWhen, timeParam } = await import(path.join(ROOT, 'scripts', 'lib', 'myapi-api.mjs'));

assert('date only → {date}', parseWhen('2026-12-12')?.date === '2026-12-12');
assert('space datetime gets a local offset',
    /^2026-12-12T09:30:00[+-]\d{2}:\d{2}$/.test(parseWhen('2026-12-12 09:30')?.dateTime || ''));
assert('garbage time throws', (() => { try { parseWhen('nope'); return false; } catch { return true; } })());
```

## File permissions

```js
const saved = saveToken({ access_token: 'fake', refresh_token: 'fake', expires_at: Date.now() + 3_600_000 });
assert('token file is 0600', (fs.statSync(saved).mode & 0o777) === 0o600);
```

This catches the umask bug — `writeFileSync(..., { mode: 0o600 })` alone does **not** guarantee `0600`.

## Runner

```sh
#!/bin/sh
set -eu
cd "$(dirname "$0")/.."

echo "== syntax =="
for file in scripts/*.mjs scripts/lib/*.mjs tests/*.mjs; do
    node --check "$file"
    echo "ok   $file"
done

echo
echo "== smoke (stdio handshake + error paths) =="
node tests/smoke.mjs

echo
echo "== plugin manifest =="
node -e '
const fs = require("fs");
const manifest = JSON.parse(fs.readFileSync("plugin.json", "utf8"));
if (!manifest.name) throw new Error("plugin.json: missing name");
if (!/^\d+\.\d+\.\d+$/.test(manifest.version || "")) throw new Error("plugin.json: bad version");
const server = manifest.mcpServers && manifest.mcpServers[manifest.name];
if (!server) throw new Error("plugin.json: missing mcpServers entry");
if (server.type !== "stdio") throw new Error("plugin.json: expected stdio server");
console.log("ok   " + manifest.name + "@" + manifest.version + " (" + server.type + ")");
'

echo
echo "all tests passed"
```

`node --check` is a real syntax gate — it catches the import typo and the unbalanced brace before the smoke suite produces a confusing timeout.

## Checklist

- [ ] No network calls anywhere in the suite
- [ ] No real credentials required
- [ ] Temp directory per run, cleaned up
- [ ] Credential env vars explicitly blanked
- [ ] Per-request timeout so a deadlock fails fast
- [ ] `initialize` / `tools/list` / `tools/call` / unknown-method / malformed-JSON all covered
- [ ] Missing-credential path asserts `isError: true`, not a throw
- [ ] Token file mode asserted as `0600`
- [ ] `sh tests/run-all.sh` exits 0

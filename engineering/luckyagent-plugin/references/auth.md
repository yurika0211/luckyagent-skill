# Credential handling reference

Two shapes. Pick by what the upstream API actually issues — do not invent an OAuth flow for a service that hands out static keys, and do not store a refresh token in plaintext because OAuth felt like overhead.

## API key

### Storage

```
~/.<name>-mcp/          0700
└── key.json            0600
```

```js
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

export function mcpHome() {
    return process.env.MYPLUGIN_HOME
        ? path.resolve(process.env.MYPLUGIN_HOME)
        : path.join(os.homedir(), '.myplugin-mcp');
}

export function keyPath() {
    return process.env.MYPLUGIN_KEY_PATH
        ? path.resolve(process.env.MYPLUGIN_KEY_PATH)
        : path.join(mcpHome(), 'key.json');
}

export function saveKey(record) {
    const dir = mcpHome();
    fs.mkdirSync(dir, { recursive: true, mode: 0o700 });
    const file = keyPath();
    fs.writeFileSync(file, JSON.stringify(record, null, 2) + '\n', { mode: 0o600 });
    fs.chmodSync(file, 0o600);      // explicit: mode is masked by umask on create
    return file;
}

export function loadKey() {
    // Env wins so CI and ephemeral sandboxes never need a file.
    const fromEnv = process.env.MYPLUGIN_KEY || process.env.MYPLUGIN_API_KEY;
    if (fromEnv && fromEnv.trim()) return { key: fromEnv.trim(), source: 'env' };

    try {
        const parsed = JSON.parse(fs.readFileSync(keyPath(), 'utf8'));
        if (parsed?.key) return { ...parsed, source: 'file' };
    } catch {
        /* fall through to the actionable error */
    }
    return null;
}
```

`fs.writeFileSync(..., { mode: 0o600 })` is **not** enough on its own — the mode is masked by the process umask at creation. Follow it with an explicit `chmodSync`.

### Actionable failure

```js
export function requireKey() {
    const found = loadKey();
    if (found) return found.key;
    throw new ConfigError('No API key configured.', [
        'Get a key at https://example.com/console (type: WebServiceAPI)',
        'Then run: node scripts/config.mjs set-key <KEY>',
        'Or export MYPLUGIN_KEY=<KEY>',
    ]);
}
```

The hint list is the whole point. A user who hits "no key" and gets a URL plus the exact command does not need to ask.

### CLI

```sh
node scripts/config.mjs set-key <KEY>
node scripts/config.mjs show          # masked
node scripts/config.mjs test          # one live call, proves the key works
```

`test` matters more than it looks: it is the only way to tell "wrong key" from "wrong endpoint" from "network blocked" without the user guessing.

### Never echo the key

```js
function mask(value) {
    if (!value) return '(未配置)';
    return value.length <= 8 ? '****' : `${value.slice(0, 4)}…${value.slice(-4)}`;
}
```

A status tool that prints the raw key puts it in the transcript, the log file, and the model context. Report presence and shape, never the value.

## OAuth 2.0 — loopback + PKCE

### Flow

1. Generate `state` (CSRF) and `code_verifier` → `code_challenge = base64url(sha256(verifier))`.
2. Bind an ephemeral port on `127.0.0.1`.
3. Build the authorize URL with `redirect_uri = http://127.0.0.1:<port>`.
4. Open the browser; wait for the redirect.
5. Verify `state`, take `code`, exchange it for tokens.
6. Persist `access_token`, `refresh_token`, `expires_at`.

```js
import crypto from 'node:crypto';
import http from 'node:http';

const state = crypto.randomBytes(16).toString('hex');
const codeVerifier = crypto.randomBytes(32).toString('base64url');
const codeChallenge = crypto.createHash('sha256').update(codeVerifier).digest('base64url');

const server = http.createServer();
await new Promise((resolve, reject) => {
    server.once('error', reject);
    server.listen(0, '127.0.0.1', resolve);       // 0 = let the OS pick
});
const { port } = server.address();
const redirectUri = `http://127.0.0.1:${port}`;

const url = new URL('https://accounts.example.com/o/oauth2/v2/auth');
url.searchParams.set('client_id', clientId);
url.searchParams.set('redirect_uri', redirectUri);
url.searchParams.set('response_type', 'code');
url.searchParams.set('scope', SCOPE);              // space-separated, narrowest that works
url.searchParams.set('access_type', 'offline');    // Google: required for refresh_token
url.searchParams.set('prompt', 'consent');         // Google: force refresh_token issuance
url.searchParams.set('state', state);
url.searchParams.set('code_challenge', codeChallenge);
url.searchParams.set('code_challenge_method', 'S256');
```

Bind to `127.0.0.1`, never `0.0.0.0` — an auth callback on a public interface is an open redirect into a token exchange.

### Always offer `--manual`

Headless servers, SSH sessions, and containers have no browser. Without a manual path the plugin is uninstallable for exactly the users most likely to want it.

```sh
node scripts/auth.mjs --manual
# prints the URL, then reads the redirect URL (or bare code) from stdin
```

### Refresh proactively

Store `expires_at` as an absolute epoch, and refresh **before** the call rather than after a 401:

```js
export async function getAccessToken({ force = false } = {}) {
    const token = loadToken();
    if (!token?.refresh_token) throw new ConfigError('Not authorized.', ['Run: node scripts/auth.mjs']);

    const stillValid = token.access_token && token.expires_at && token.expires_at - Date.now() > 60_000;
    if (stillValid && !force) return token.access_token;

    const response = await fetch(TOKEN_URL, {
        method: 'POST',
        headers: { 'content-type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({
            client_id: clientId,
            client_secret: clientSecret,
            refresh_token: token.refresh_token,
            grant_type: 'refresh_token',
        }),
    });
    const json = await response.json();
    if (!response.ok || json.error) {
        throw new ConfigError(`Token refresh failed: ${json.error_description || json.error}`, [
            'The refresh token was revoked or expired. Re-run: node scripts/auth.mjs',
        ]);
    }
    // Google does not resend refresh_token on refresh — keep the old one.
    saveToken({
        ...token,
        access_token: json.access_token,
        expires_at: Date.now() + (Number(json.expires_in) || 3600) * 1000,
        refresh_token: json.refresh_token || token.refresh_token,
    });
    return json.access_token;
}
```

Losing `refresh_token` on refresh is the classic bug: the next refresh fails and the user re-authorizes every hour.

### Retry once on 401

Even with proactive refresh, a cached token can go stale mid-session. Refresh once, then give up:

```js
if (response.status === 401 && retryOnAuth) {
    await getAccessToken({ force: true });
    return request(pathSuffix, { method, query, body, retryOnAuth: false });
}
```

The `retryOnAuth: false` guard is what prevents an infinite loop when the credential is genuinely dead.

## Scope discipline

Request the narrowest scope that satisfies the feature. Broad scopes are the top reason users decline to authorize a plugin.

| Instead of | Request |
|---|---|
| `calendar` | `calendar.events` + `calendar.readonly` |
| `mail.google.com` | `gmail.readonly` + `gmail.send` |
| `drive` | `drive.file` |
| `user` | `userinfo.email` |

Tell the user in the README exactly which scopes you request and why. "It asks for full account access" is a support ticket; "it asks for calendar events and read-only calendar access" is not.

## Client credentials

Accept all three sources, in priority order:

1. `MYPLUGIN_CLIENT_ID` / `MYPLUGIN_CLIENT_SECRET` env vars — CI, containers.
2. `~/.myplugin-mcp/oauth-keys.json` — the downloaded client JSON.
3. `~/.myplugin-mcp/client_id` + `client_secret` — two plain files.

Never commit any of them. `.gitignore` the whole config directory, not just the token file.

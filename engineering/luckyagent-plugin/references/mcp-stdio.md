# stdio MCP server reference

A LuckyAgent MCP server is a plain child process speaking JSON-RPC 2.0 over stdin/stdout. No SDK, no framework — the protocol surface is small enough to implement directly, and a zero-dependency server is one that still runs in two years.

## The two hard rules

1. **stdout is the protocol channel.** One JSON object per line, nothing else. A single `console.log` corrupts the stream, and the resulting parse error appears far from the line that caused it.
2. **Never throw out of a tool call.** Catch everything and return `isError: true` with a message the agent can act on. A crash produces a dead server; an error produces a retry.

## Framing

Newline-delimited JSON is what LuckyAgent sends. Some hosts still use LSP `Content-Length` headers, so accept both. The reader must handle partial chunks — `data` events split wherever the OS feels like it.

```js
class MessageReader {
    constructor(onMessage) {
        this.onMessage = onMessage;
        this.buffer = Buffer.alloc(0);
    }

    push(chunk) {
        this.buffer = Buffer.concat([this.buffer, chunk]);
        while (this.tryConsume()) { /* keep draining */ }
    }

    tryConsume() {
        if (!this.buffer.length) return false;

        const head = this.buffer.subarray(0, Math.min(this.buffer.length, 32)).toString('latin1');
        if (/^\s*Content-Length:/i.test(head)) {
            const headerEnd = this.buffer.indexOf('\r\n\r\n');
            if (headerEnd === -1) return false;               // headers still arriving
            const match = /content-length:\s*(\d+)/i.exec(
                this.buffer.subarray(0, headerEnd).toString('latin1'),
            );
            const start = headerEnd + 4;
            if (!match) {                                      // malformed header: drop it
                this.buffer = this.buffer.subarray(start);
                return this.buffer.length > 0;
            }
            const length = Number(match[1]);
            if (this.buffer.length < start + length) return false;  // body still arriving
            const payload = this.buffer.subarray(start, start + length).toString('utf8');
            this.buffer = this.buffer.subarray(start + length);
            this.dispatch(payload);
            return true;
        }

        const newline = this.buffer.indexOf('\n');
        if (newline === -1) return false;
        const line = this.buffer.subarray(0, newline).toString('utf8').trim();
        this.buffer = this.buffer.subarray(newline + 1);
        if (line) this.dispatch(line);
        return true;
    }

    dispatch(text) {
        let message;
        try {
            message = JSON.parse(text);
        } catch (err) {
            sendError(null, -32700, 'Parse error: ' + err.message);   // id is null: unparseable
            return;
        }
        this.onMessage(message);
    }
}
```

`tryConsume` returning `false` means "need more bytes", not "done" — the `while` loop in `push` is what drains a chunk containing several messages.

## Writing

```js
function writeMessage(payload) {
    process.stdout.write(JSON.stringify(payload) + '\n');
}

function sendResult(id, result) {
    if (id === undefined || id === null) return;   // notifications get no reply
    writeMessage({ jsonrpc: '2.0', id, result });
}

function sendError(id, code, message, data) {
    writeMessage({ jsonrpc: '2.0', id: id ?? null, error: { code, message, ...(data ? { data } : {}) } });
}
```

The `id === undefined` guard is what makes `notifications/initialized` work — replying to a notification violates JSON-RPC and some clients disconnect.

## Dispatch

```js
const SUPPORTED_PROTOCOLS = ['2025-06-18', '2025-03-26', '2024-11-05'];

async function handleMessage(message) {
    const { id, method, params } = message || {};
    if (!method) {
        if (id !== undefined) sendError(id, -32600, 'Invalid Request: missing method');
        return;
    }

    switch (method) {
        case 'initialize': {
            const requested = params?.protocolVersion;
            const protocolVersion = SUPPORTED_PROTOCOLS.includes(requested)
                ? requested
                : SUPPORTED_PROTOCOLS[0];
            sendResult(id, {
                protocolVersion,
                capabilities: { tools: { listChanged: false } },
                serverInfo: { name: SERVER_NAME, version: SERVER_VERSION },
                instructions: 'One paragraph telling the agent when to use these tools.',
            });
            return;
        }

        case 'notifications/initialized':
        case 'initialized':
            return;                       // notification: no reply

        case 'ping':
            sendResult(id, {});
            return;

        case 'tools/list':
            sendResult(id, { tools: TOOLS });
            return;

        case 'tools/call': {
            const name = params?.name;
            const args = params?.arguments || {};
            try {
                const { text, data } = await callTool(name, args);
                const content = [{ type: 'text', text }];
                if (data !== undefined) {
                    content.push({ type: 'text', text: '```json\n' + JSON.stringify(data, null, 2) + '\n```' });
                }
                sendResult(id, { content, isError: false });
            } catch (err) {
                sendResult(id, {
                    content: [{ type: 'text', text: toolErrorPayload(err).text }],
                    isError: true,
                });
            }
            return;
        }

        default:
            if (id !== undefined) sendError(id, -32601, `Method not found: ${method}`);
    }
}
```

Negotiate the protocol version by echoing the client's when supported, otherwise falling back to the newest you implement. Do not hardcode one version — a client that speaks a newer protocol will otherwise be told the wrong thing.

## Tool definitions

```js
const TOOLS = [
    {
        name: 'myapi_search',
        description:
            'One or two sentences on what this does and when to reach for it. ' +
            'Mention the sibling tool when the choice between them is not obvious.',
        inputSchema: {
            type: 'object',
            properties: {
                query: { type: 'string', description: 'Search terms.' },
                limit: { type: 'number', description: 'Max results, default 20.' },
            },
            required: ['query'],
            additionalProperties: false,
        },
    },
];
```

- **Prefix every tool name with the service** (`gcal_`, `tmap_`, `baidu_`). Tools from all plugins share one namespace; `search` collides, `tmap_search` does not.
- **`description` is the entire prompt.** Say what it does *and* when to use it. "Search the API" is useless; "Search POIs by keyword; use `tmap_suggest` first when you only have a partial name" is not.
- **`additionalProperties: false`** keeps the model from inventing parameters.
- **Document defaults in the description** — the model will not read your code.

## Error shape

```js
function toolErrorPayload(err) {
    const hints = err?.hints || [];
    const lines = [`Error: ${err.message}`];
    if (err.status !== undefined) lines.push(`  status: ${err.status}`);
    if (err.reason) lines.push(`  reason: ${err.reason}`);
    if (hints.length) {
        lines.push('', 'how to fix:');
        for (const hint of hints) lines.push('  - ' + hint);
    }
    return { text: lines.join('\n'), data: { error: err.message, status: err.status, reason: err.reason, hints } };
}
```

Carry a `hints` array on your error class and populate it at the throw site, where the cause is known:

```js
if (status === 401) {
    hints.push('Token expired or revoked. Run: node scripts/auth.mjs');
} else if (status === 404) {
    hints.push('Not found. Run myapi_list to see valid ids.');
}
```

This is the highest-leverage code in the plugin. An error the user can act on alone is the difference between a plugin that works and one that generates a support question every time.

## Entry point

```js
function main() {
    const reader = new MessageReader((message) => {
        handleMessage(message).catch((err) => {
            log('error', 'unhandled: ' + (err?.stack || err));
            sendError(message?.id, -32603, 'Internal error: ' + (err?.message || String(err)));
        });
    });

    process.stdin.on('data', (chunk) => reader.push(chunk));
    process.stdin.on('end', () => process.exit(0));
    process.stdin.on('error', (err) => {
        log('error', 'stdin: ' + err.message);
        process.exit(1);
    });

    log('info', `${SERVER_NAME} v${SERVER_VERSION} ready`);
}

main();
```

`process.stdin.on('end')` → exit 0 is what lets the host shut the plugin down cleanly. Without it the process lingers after the parent closes the pipe.

## Version from the manifest

Read `plugin.json` once at startup so the reported version cannot drift from the manifest:

```js
const SERVER_VERSION = (() => {
    try {
        const manifestPath = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'plugin.json');
        return String(JSON.parse(fs.readFileSync(manifestPath, 'utf8')).version || '0.0.0');
    } catch {
        return '0.0.0';
    }
})();
```

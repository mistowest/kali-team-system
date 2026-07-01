# Obfuscation, source exposure and operator source access

## Hard boundary

No browser application can make delivered HTML/JavaScript cryptographically invisible. If a browser renders or executes it, a determined attacker can inspect, dump or reconstruct it. This project therefore does not claim "unbreakable" client-side secrecy.

The production control objective is:

1. Clean source files are not copied to the Nginx image.
2. `web/dist` is the only frontend tree served by Nginx.
3. Comments, source maps and excess whitespace are removed from HTML/CSS/JS.
4. If `javascript-obfuscator` is available during build, all JavaScript in `web/dist/static/js` receives aggressive obfuscation.
5. Honeypot-specific guard logic is shipped pre-obfuscated and reports client tamper/inspection attempts.
6. Clean source access is disabled by default and requires a short-lived signed token when explicitly enabled.

## Build

```bash
python scripts/build_secure_frontend.py
```

Optional stronger JS obfuscation:

```bash
npm install -g javascript-obfuscator
FRONTEND_STRONG_OBFUSCATION=true python scripts/build_secure_frontend.py
```

The Nginx Dockerfile copies only:

```text
web/dist/
```

It does not copy `web/static` or `web/public` source directories directly. The root `.dockerignore` also excludes `web/static/` and `web/public/` from the API image so clean frontend source is not present in production containers.

## Secure clean source access

The audited source route is disabled by default:

```env
SOURCE_ACCESS_ENABLED=false
```

When temporarily enabled for operators in a controlled maintenance environment, generate an expiring token locally. In the default production image clean frontend source is not present; mount a read-only source directory only for a short maintenance window if this feature is needed:

```bash
SOURCE_ACCESS_TOKEN_SECRET_FILE=./secrets/source_access_token_secret.txt \
PUBLIC_BASE_URL=https://seu-site.com \
python scripts/generate_secure_source_url.py web/static/js/api/client.js --subject gabriel
```

Invalid/expired source tokens generate SIEM events and may trigger temporary IP blocking.

## Anti-inspection controls

The honeypot pages include best-effort controls for:

- context menu
- F12
- Ctrl+Shift+I/J/C
- Ctrl+U/Ctrl+S
- DevTools-size heuristics
- bait iframe tampering

These controls are telemetry and friction, not a browser security boundary. DevTools and tab muting cannot be reliably disabled by a website.

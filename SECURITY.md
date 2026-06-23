# Security model

iPhone Storage Inspector runs entirely on your Mac. There is **no backend, no
account, and no network egress** beyond talking to your iPhone over USB.

## Threat model & protections

- **Local-only server.** The dashboard binds to `127.0.0.1` only — it is never
  exposed to your LAN or the internet.
- **DNS-rebinding protection.** Every request's `Host` header is validated against
  loopback names; anything else is rejected with `403`. This stops a malicious
  site from resolving its domain to `127.0.0.1` and driving the API.
- **CSRF protection on destructive actions.** Uninstalling an app and clearing
  logs require a custom `X-ISI-Action` header that only the app's own page can
  set. A cross-site `<img>`, form, or cross-origin `fetch` cannot set it (the
  latter would trigger a CORS preflight that the server never grants), so a
  website you visit cannot trigger uninstalls or log deletion while the app runs.
- **No shell execution.** All device tooling is invoked via `subprocess` with
  argument lists (never `shell=True`), so query parameters cannot inject shell
  commands.
- **Static file sandboxing.** The web server only serves files inside its own
  packaged `web/` directory; path traversal is blocked.
- **Explicit confirmation.** Destructive actions also require `confirm=1` and a
  browser confirmation dialog.

## Data & privacy

- Nothing is uploaded anywhere. No analytics, no telemetry.
- Snapshots (for the before/after measurement) are saved locally to
  `~/.iphone-storage-inspector/snapshots/` as plain JSON. They include device
  identifiers (serial, IMEI, UDID) and storage figures. Delete that folder to
  remove them.
- The tool **reads** device data and can **uninstall apps** / **clear logs**
  (supported Apple operations over USB). It cannot read inside iOS's encrypted
  System-Data caches — no USB tool can, by Apple's design.

## Reporting

Found something? Open an issue (omit serial/IMEI/UDID from any logs you attach).

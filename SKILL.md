---
name: tg-cli
description: CLI skill for Telegram to sync chats, search messages, filter keywords, and monitor groups from the terminal
author: jackwener
version: "0.6.0"
tags:
  - telegram
  - tg
  - chat
  - monitor
  - cli
---

# tg-cli Skill

CLI tool for Telegram — sync chats, search messages, filter keywords, send messages, and monitor groups.

## Prerequisites

```bash
# Install from this fork (local editable or git)
uv tool install --editable .
# Or: uv tool install git+https://github.com/BoYanZh/tg-cli.git

# Upstream install
uv tool install kabi-tg-cli
```

## Authentication

Uses your Telegram account (MTProto). Built-in Telegram Desktop API credentials are used by default — no application needed.

```bash
tg chats              # First run: enter phone + verification code
tg whoami             # Check current user

# Optional: use your own app credentials
export TG_API_ID=123456
export TG_API_HASH=your_telegram_app_hash
```

## Chat Identifiers

`CHAT` accepts a numeric ID, `@username`, `username`, or display name (exact or partial).
In PowerShell, quote `@username` (e.g., `'@BGOT1110'`) so it is not parsed as splatting.

## Command Reference

### Telegram Operations

```bash
tg chats                          # List joined chats (includes @username and caches metadata)
tg chats --type group             # Filter by type
tg status                         # Check auth/session status
tg status --yaml                  # Structured auth status
tg whoami                         # Show current user info
tg whoami --yaml                  # Preferred structured output for agents
tg history CHAT -n 1000           # Fetch historical messages
tg sync CHAT                      # Incremental sync (resolves @username/ID/name)
tg sync-all --active-days 30     # Skip unchanged dialogs; optional activity cutoff
tg refresh --active-days 30      # Recommended daily refresh entrypoint (skips unchanged)
tg download CHAT MSG_ID -o out   # Download photo, sticker, voice, video, or file media
tg listen                         # Real-time listener
tg listen --persist               # Reconnect automatically for a near-live cache
tg info CHAT                      # Chat details
tg send CHAT "Hello!"             # Send a message
```

### Search & Query

```bash
tg search "Rust"                     # Search stored messages
tg search "Rust" -c "牛油果" --yaml  # Filter by chat + preferred YAML output
tg search "Rust|Golang" --regex      # Regex search
tg search "Rust" --live --yaml       # Sync from Telegram before querying (--sync-first alias)
tg recent -c @username -n 30 --live --yaml  # Read latest messages from one chat
tg recent --hours 24 -n 20 --yaml    # Browse latest stored messages
tg filter "Rust,Golang,Java"         # Multi-keyword filter (today)
tg filter "招聘,remote" --hours 48   # Filter last N hours
tg today --live                      # Sync before reading today's messages
tg stats --live                      # Sync before aggregate stats
tg top -c "牛油果" --hours 24 --live
tg timeline --by hour --live         # Activity bar chart
```

### Data Management

```bash
tg export @username -f json -o out.json  # Auto-resolves & incrementally syncs, then exports (expands raw_json)
tg export @username --hours 24           # Export last 24 hours (colorized on TTY, pipe-safe when redirected)
tg export @username -n 100 -f yaml       # Limit fetched/exported messages
tg export @username --offline -f json    # Read local cache only (--no-sync alias)
tg purge CHAT -y                         # Delete stored messages
```

Non-text messages are stored as concise placeholders (`[photo]`, `[sticker 👋]`, `[video]`, `[voice]`, `[audio]`, `[gif]`, `[file: ...]`) with structured media metadata in `raw_json` (including `sticker_format: static|animated|video` and `sticker_alt`). Replies record `reply_to_msg_id`.

## Structured Output

Major commands support `--json` and `--yaml` for machine-readable output.
AI agents should prefer `--yaml` unless a strict JSON parser is required:

```bash
tg search "Rust" --yaml
tg status --yaml
tg whoami --yaml
tg today --yaml
tg filter "招聘" --hours 48 --yaml
```

When stdout is not a TTY, `tg-cli` defaults to YAML automatically.
Use `OUTPUT=yaml|json|rich|auto` to override the default output mode.
All machine-readable output uses the envelope documented in [SCHEMA.md](./SCHEMA.md).

## Refresh Model

`tg-cli` keeps a local SQLite cache for fast cross-chat queries and exports:

- `tg export CHAT` resolves and incrementally syncs that single chat automatically (pass `--offline` / `--no-sync` to skip Telegram).
- Query commands read the local cache by default; add `--live` (alias for `--sync-first`) to sync before querying. Passing `-c CHAT` only syncs that chat.
- Use `tg refresh` for full multi-chat cache refresh, or `tg listen --persist` for a near-real-time cache.
- Keep `tg sync-all` for lower-level scripts or schedulers.

## Common Patterns for AI Agents

```bash
# Single chat: read latest messages or export directly (no prior sync needed)
tg recent -c @username --hours 24 -n 50 --live --yaml
tg export @username -f json -o chat.json

# Cross-chat daily workflow
tg today --live --yaml
tg filter "Rust,Golang" --hours 24 --live --yaml

# Search and export for analysis
tg search "招聘" -n 100 --yaml > jobs.yaml
tg filter "远程,remote,Web3" --hours 72 --yaml > filtered.yaml

# Send messages
tg send "GroupName" "Hello from CLI!"
```

## Debugging

```bash
tg -v sync-all       # Debug logging for troubleshooting
tg -v refresh        # See refresh behavior across dialogs
tg -v stats          # See SQL queries and timing
```

## Error Handling

- Commands exit with code 0 on success, non-zero on failure
- Error messages are prefixed with ✗ or shown in red
- Chat identifiers match numeric ID, `@username`/`username`, exact name, or partial name/username
- `tg export` falls back to local cache with a warning if syncing fails and the chat is already cached
- `refresh` and `sync-all` gracefully skip chats that can't be found

## Scheduling

Examples live in the repository:

- `examples/tg-refresh.cron`
- `examples/systemd/tg-refresh.service`
- `examples/systemd/tg-refresh.timer`

## Safety Notes

- Do not ask users to share phone numbers or verification codes in chat logs.
- Session data is stored locally and never uploaded.

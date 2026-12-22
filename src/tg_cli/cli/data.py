"""Data commands — export, purge."""

import asyncio

import click

from ..console import console
from ..db import MessageDB
from ._chat import resolve_chat_id_or_print
from ._output import default_structured_format, dump_structured, emit_error, error_payload
from ._sync import sync_chat_and_resolve


@click.group("data")
def data_group():
    """Data management commands (registered at top-level)."""


@data_group.command("export")
@click.argument("chat")
@click.option("-f", "--format", "fmt", type=click.Choice(["text", "json", "yaml"]), default="text")
@click.option("-o", "--output", "output_file", help="Output file path")
@click.option("--hours", type=int, help="Only export last N hours")
@click.option("-n", "--limit", type=int, default=None, help="Max messages to fetch/export")
@click.option(
    "--offline",
    "--no-sync",
    "offline",
    is_flag=True,
    help="Read local cache only without syncing from Telegram",
)
def export(
    chat: str,
    fmt: str,
    output_file: str | None,
    hours: int | None,
    limit: int | None,
    offline: bool,
):
    """Export messages from CHAT (ID, @username, username, or name).

    Automatically resolves and incrementally syncs from Telegram unless --offline is set.
    """
    with MessageDB() as db:
        matches = db.find_chats(chat)
        if len(matches) > 1:
            resolve_chat_id_or_print(db, chat)
            return
        local_chat_id = matches[0]["chat_id"] if matches else None

    chat_id = local_chat_id
    if not offline:
        fetch_limit = limit if limit is not None else 5000
        try:
            chat_id, _ = asyncio.run(sync_chat_and_resolve(chat, limit=fetch_limit))
        except Exception as exc:
            if local_chat_id is not None:
                console.print(
                    f"[yellow]⚠ Could not sync '{chat}' from Telegram ({exc}); "
                    "exporting local cache.[/yellow]"
                )
            else:
                if emit_error(
                    "chat_not_found",
                    f"Could not find or sync chat '{chat}': {exc}",
                    as_json=fmt == "json",
                    as_yaml=fmt == "yaml",
                ):
                    raise SystemExit(1) from None
                console.print(f"[red]Could not find or sync chat '{chat}': {exc}[/red]")
                return
    elif chat_id is None:
        with MessageDB() as db:
            chat_id = resolve_chat_id_or_print(db, chat)
            if chat_id is None:
                return

    export_limit = limit if limit is not None else 100000
    with MessageDB() as db:
        msgs = db.get_recent(chat_id=chat_id, hours=hours, limit=export_limit)

    if not msgs:
        structured_fmt = (
            fmt
            if fmt in {"json", "yaml"}
            else default_structured_format(as_json=False, as_yaml=False)
        )
        if structured_fmt in {"json", "yaml"} and output_file is None:
            payload = error_payload("no_messages", f"No messages found for '{chat}'.")
            click.echo(dump_structured(payload, fmt=structured_fmt))
            raise SystemExit(1) from None
        console.print(f"[yellow]No messages found for '{chat}'.[/yellow]")
        return

    if fmt in {"json", "yaml"}:
        content = dump_structured(msgs, fmt=fmt)
    else:
        lines = []
        for msg in msgs:
            ts = (msg.get("timestamp") or "")[:19]
            sender = msg.get("sender_name") or "Unknown"
            text = msg.get("content") or ""
            lines.append(f"[{ts}] {sender}: {text}")
        content = "\n".join(lines)

    if output_file:
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(content)
        console.print(f"[green]✓[/green] Exported {len(msgs)} messages to {output_file}")
    else:
        click.echo(content)


@data_group.command("purge")
@click.argument("chat")
@click.option("-y", "--yes", is_flag=True, help="Skip confirmation")
def purge(chat: str, yes: bool):
    """Delete all stored messages for CHAT."""
    with MessageDB() as db:
        chat_id = resolve_chat_id_or_print(db, chat)
        if chat_id is None:
            return

        if not yes:
            count = db.count(chat_id)
            if not click.confirm(f"Delete {count} messages from chat {chat_id}?"):
                return

        deleted = db.delete_chat(chat_id)
    console.print(f"[green]✓[/green] Deleted {deleted} messages")

"""Copy the runtime internal database URL to the Windows clipboard without printing it."""

from __future__ import annotations

import ctypes
import getpass
import json
from ctypes import wintypes
from urllib.parse import parse_qsl, unquote, urlsplit

import psycopg
from psycopg.conninfo import conninfo_to_dict
from sqlalchemy import URL

ADMIN_ROLE = "resolveops_admin"
RUNTIME_ROLE = "resolveops_mcp_runtime"
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 0x0002


class InternalUrlError(RuntimeError):
    pass


def build_runtime_internal_url(admin_internal_url: str, runtime_password: str) -> str:
    try:
        parsed = urlsplit(admin_internal_url)
        parameters = conninfo_to_dict(admin_internal_url)
    except (ValueError, psycopg.Error) as exc:
        raise InternalUrlError("invalid_administrator_internal_url") from exc
    parsed_user = unquote(parsed.username or "")
    query_keys = {key.lower() for key, _value in parse_qsl(parsed.query, keep_blank_values=True)}
    if (
        parsed.scheme not in {"postgres", "postgresql"}
        or parsed_user != ADMIN_ROLE
        or parameters.get("user") != ADMIN_ROLE
        or not parameters.get("host")
        or not parameters.get("dbname")
        or {"user", "role", "options", "service", "servicefile", "passfile"}.intersection(
            query_keys
        )
    ):
        raise InternalUrlError("invalid_administrator_internal_url")
    if len(runtime_password) < 32:
        raise InternalUrlError("invalid_runtime_password")
    return URL.create(
        "postgresql",
        username=RUNTIME_ROLE,
        password=runtime_password,
        host=str(parameters["host"]),
        port=int(parameters.get("port") or 5432),
        database=str(parameters["dbname"]),
        query={"sslmode": "require"},
    ).render_as_string(hide_password=False)


def set_windows_clipboard(value: str) -> None:
    user32 = ctypes.windll.user32
    kernel32 = ctypes.windll.kernel32
    kernel32.GlobalAlloc.argtypes = (wintypes.UINT, ctypes.c_size_t)
    kernel32.GlobalAlloc.restype = wintypes.HGLOBAL
    kernel32.GlobalLock.argtypes = (wintypes.HGLOBAL,)
    kernel32.GlobalLock.restype = wintypes.LPVOID
    kernel32.GlobalUnlock.argtypes = (wintypes.HGLOBAL,)
    user32.SetClipboardData.argtypes = (wintypes.UINT, wintypes.HANDLE)
    user32.SetClipboardData.restype = wintypes.HANDLE

    if not user32.OpenClipboard(None):
        raise InternalUrlError("clipboard_unavailable")
    memory = None
    try:
        user32.EmptyClipboard()
        buffer = ctypes.create_unicode_buffer(value)
        size = ctypes.sizeof(buffer)
        memory = kernel32.GlobalAlloc(GMEM_MOVEABLE, size)
        if not memory:
            raise InternalUrlError("clipboard_allocation_failed")
        pointer = kernel32.GlobalLock(memory)
        if not pointer:
            raise InternalUrlError("clipboard_lock_failed")
        try:
            ctypes.memmove(pointer, ctypes.addressof(buffer), size)
        finally:
            kernel32.GlobalUnlock(memory)
        if not user32.SetClipboardData(CF_UNICODETEXT, memory):
            raise InternalUrlError("clipboard_write_failed")
        memory = None  # Windows owns the allocation after SetClipboardData succeeds.
    finally:
        if memory:
            kernel32.GlobalFree(memory)
        user32.CloseClipboard()


def clear_windows_clipboard() -> None:
    user32 = ctypes.windll.user32
    if not user32.OpenClipboard(None):
        raise InternalUrlError("clipboard_unavailable")
    try:
        user32.EmptyClipboard()
    finally:
        user32.CloseClipboard()


def main() -> None:
    admin_url = getpass.getpass("Internal resolveops_admin database URL (hidden): ").strip()
    runtime_password = getpass.getpass("resolveops_mcp_runtime password (hidden): ")
    runtime_url = ""
    try:
        runtime_url = build_runtime_internal_url(admin_url, runtime_password)
        set_windows_clipboard(runtime_url)
        print(json.dumps({"status": "COPIED_TO_CLIPBOARD"}, sort_keys=True))
        input("Save in your password manager, then press Enter to clear clipboard: ")
        clear_windows_clipboard()
        print(json.dumps({"status": "CLIPBOARD_CLEARED"}, sort_keys=True))
    except InternalUrlError as exc:
        print(json.dumps({"status": "ERROR", "category": str(exc)}, sort_keys=True))
    finally:
        admin_url = ""
        runtime_password = ""
        runtime_url = ""


if __name__ == "__main__":
    main()

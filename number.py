#!/usr/bin/env python3
"""Label every Herdr workspace with its position in the sidebar.

The number is a display-only metadata token, so workspaces are never renamed.
"""
import fcntl
import hashlib
import json
import os
import socket
from pathlib import Path

PLUGIN_ID = "herdr-config.workspace-numbers"
TOKEN = "ws_number"
SOCKET = os.environ.get("HERDR_SOCKET_PATH") or os.path.expanduser("~/.config/herdr/herdr.sock")
STATE = Path(
    os.environ.get("HERDR_PLUGIN_STATE_DIR")
    or os.path.expanduser(f"~/.local/state/herdr/plugins/{PLUGIN_ID}")
)


def rpc(method, **params):
    with socket.socket(socket.AF_UNIX) as sock:
        sock.settimeout(20)
        sock.connect(SOCKET)
        sock.sendall((json.dumps({"id": "number", "method": method, "params": params}) + "\n").encode())
        with sock.makefile() as stream:
            reply = json.loads(stream.readline())
    if "error" in reply:
        raise RuntimeError(f"{method}: {reply['error']['message']}")
    return reply["result"]


def sidebar_order(workspaces):
    """Workspaces top to bottom as the sidebar shows them.

    A worktree group is drawn where its first member sits: parents, then children.
    """
    groups = {}
    for ws in workspaces:
        if ws.get("worktree"):
            groups.setdefault(ws["worktree"]["repo_key"], []).append(ws)
    ordered, drawn = [], set()
    for ws in workspaces:
        key = (ws.get("worktree") or {}).get("repo_key")
        members = groups.get(key, [])
        parents = [m for m in members if not m["worktree"]["is_linked_worktree"]]
        children = [m for m in members if m["worktree"]["is_linked_worktree"]]
        if not parents or not children:
            ordered.append(ws)
        elif key not in drawn:
            drawn.add(key)
            ordered += parents + children
    return ordered


def main():
    STATE.mkdir(parents=True, exist_ok=True)
    # Events can overlap. Reading inside the lock means the last run sees the final order.
    lock = STATE / (hashlib.sha256(SOCKET.encode()).hexdigest()[:12] + ".lock")
    with open(lock, "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        for number, ws in enumerate(sidebar_order(rpc("workspace.list")["workspaces"]), 1):
            if ws.get("tokens", {}).get(TOKEN) != str(number):
                try:
                    rpc("workspace.report_metadata", workspace_id=ws["workspace_id"],
                        source=PLUGIN_ID, tokens={TOKEN: str(number)})
                except RuntimeError:
                    pass  # closed meanwhile; its own event renumbers the rest


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Prefix every Herdr workspace name with its position in the sidebar.

Herdr stores one name per workspace, so this remembers the name without its
number. That is what keeps "1 api" from turning into "2 1 api" on a move.
"""
import fcntl
import hashlib
import json
import os
import re
import socket
import sys
from pathlib import Path

PLUGIN_ID = "herdr-config.workspace-numbers"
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


def base_name(label, known):
    """The name without our number. `known` is what we last stored, if anything."""
    match = re.fullmatch(r"(\d+) (.*)", label, re.S)
    if match and known:
        number, rest = match.groups()
        # Our number on the same name (even an outdated one), or the user edited
        # the name and left the number in place.
        if rest == known["name"] or number == str(known["number"]):
            return rest
    return label


def apply(state, numbered):
    """Rename whatever is out of date and return the new state."""
    result = {}
    for number, ws in enumerate(sidebar_order(rpc("workspace.list")["workspaces"]), 1):
        ws_id = ws["workspace_id"]
        name = base_name(ws["label"], state.get(ws_id))
        wanted = f"{number} {name}" if numbered else name
        if numbered:
            result[ws_id] = {"number": number, "name": name}
        if ws["label"] != wanted:
            try:
                rpc("workspace.rename", workspace_id=ws_id, label=wanted)
            except RuntimeError:
                pass  # closed meanwhile; its own event renumbers the rest
    return result


def main():
    clear = sys.argv[1:] == ["clear"]
    if clear:
        # Otherwise our own renames would trigger numbering again.
        rpc("plugin.disable", plugin_id=PLUGIN_ID)
    STATE.mkdir(parents=True, exist_ok=True)
    session = STATE / hashlib.sha256(SOCKET.encode()).hexdigest()[:12]
    # Events can overlap. Reading inside the lock means the last run sees the final order.
    with open(session.with_suffix(".lock"), "w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        path = session.with_suffix(".json")
        state = json.loads(path.read_text()) if path.exists() else {}
        new_state = apply(state, numbered=not clear)
        if new_state != state:
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(new_state))
            temporary.replace(path)


if __name__ == "__main__":
    main()

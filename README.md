# herdr-workspace-numbers

Puts each workspace's sidebar position in front of its name in Herdr.

```
 ● 1 api
   main
   ├─ ● 2 web
   └─ ● 3 notes
 ● 4 infra
```

Numbers update when a workspace is added, closed, moved, nested, or renamed.
They count rows from top to bottom, the same way Herdr's `switch_workspace`
keys do.

## Requirements

- Herdr 0.9.5 or newer
- Python 3.9 or newer as `python3` (standard library only)
- Linux or macOS. Only tested on Linux so far.

## Install

```bash
herdr plugin install herdr-config/herdr-workspace-numbers
herdr plugin action invoke herdr-config.workspace-numbers.refresh
```

The second command numbers the workspaces you already have open. No sidebar
configuration is needed. To jump by number, bind Herdr's own keys:

```toml
[keys]
switch_workspace = "prefix+1..9"
```

## Uninstall

Remove the numbers first. This also disables the plugin:

```bash
herdr plugin action invoke herdr-config.workspace-numbers.clear
herdr plugin uninstall herdr-config.workspace-numbers
```

## Limits

- Workspaces are really renamed, so Herdr stops updating their names
  automatically when you change folder. Herdr has no way to undo that for an
  open workspace, even after `clear`.
- Git worktrees show their folder name instead of their branch name.
- Collapsed groups still count their hidden children. `switch_workspace` skips
  them, so rows below a collapsed group are off until you expand it.
- With several machines connected, each one is numbered separately.

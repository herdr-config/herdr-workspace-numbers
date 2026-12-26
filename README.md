# herdr-workspace-numbers

Shows each workspace's position in front of its name in Herdr's sidebar.

```
 ● 1 · api
   main
   ├─ ● 2 · web
   └─ ● 3 · notes
 ● 4 · infra
```

Numbers update when a workspace is added, closed, moved, or nested. They count
rows from top to bottom, the same way Herdr's `switch_workspace` keys do.
Workspaces are not renamed: the number is a display-only label.

## Requirements

- Herdr 0.9.5 or newer
- Python 3.9 or newer as `python3` (standard library only)
- Linux or macOS. Only tested on Linux so far.

## Install

```bash
herdr plugin install herdr-config/herdr-workspace-numbers
```

Add `"$ws_number"` to your sidebar rows in `~/.config/herdr/config.toml`. With
Herdr's default layout that is:

```toml
[ui.sidebar.spaces]
rows = [["state_icon", "$ws_number", "workspace"], ["branch", "git_status"]]
```

Then apply it and number the workspaces you already have open:

```bash
herdr config check && herdr server reload-config
herdr plugin action invoke herdr-config.workspace-numbers.refresh
```

To jump by number, bind Herdr's own keys:

```toml
[keys]
switch_workspace = "prefix+1..9"
```

## Limits

- The ` · ` after the number is Herdr's separator and cannot be changed.
- Collapsed groups still count their hidden children. `switch_workspace` skips
  them, so rows below a collapsed group are off until you expand it.
- With several machines connected, each one is numbered separately.

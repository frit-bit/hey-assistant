# hey

tiny local desktop assistant. hit a shortcut, type what you want, and a small local LLM (runs on your own machine through Ollama, nothing leaves it) turns it into actions.

![quick-entry bar](docs/quick-bar.png)

**the design rule:** the model never runs anything. it only *picks* actions as JSON, constrained by a schema. the script validates each one against a fixed whitelist and runs it. there is no action that executes arbitrary shell, so a confused (or manipulated) model can't do anything outside that list.

```
hey open discord and open steam
hey set a timer for 5 minutes to stretch
hey close firefox
hey what's my ram usage
```

## how it works

- `hey`: the brain. sends your request to Ollama with a strict JSON schema, validates every action against a fixed whitelist, runs them.
- `hey-quick`: GTK3 frameless quick-entry bar (sparkle + text field). prints your input on Enter.
- `hey-popup`: glue for a global shortcut. bar → `hey` → notification (or a `yad` window for long answers).
- app launching: scans every `.desktop` file on the system (no root ones), fuzzy-matches names, so `hey open proton vpn` works even with typos.

## actions

| action | does |
|---|---|
| `open_app` / `close_app` | launch / close by name (close only matches your own processes, exact name, never `pkill -f`) |
| `open_url` / `web_search` | opens in default browser (search = DuckDuckGo) |
| `timer` | `systemd-run --user` + `notify-send`. duration parsed from your words, not the model's math |
| `volume` | `wpctl` 0-100 |
| `media` | `playerctl` play-pause / next / previous |
| `sysinfo` | disk, ram, gpu_temp, uptime |
| `chat` | just answers |

`hey --apps` lists everything it can launch. `hey --dry <request>` shows the parsed actions without running them.

## requirements

- Linux, Python 3.10+
- [Ollama](https://ollama.com) running locally with a tool-capable model (`ollama pull qwen2.5:3b`)
- `hey-quick`: PyGObject + GTK3 (`python-gobject` / `gtk3` on Arch)
- `hey-popup`: `libnotify`, `yad`
- optional: `playerctl`, PipeWire (`wpctl`)
- written for KDE/Arch (`konsole`, `dolphin` aliases): edit `ALIASES` in `hey` for your setup

## install

```
git clone <this repo> && cd hey-assistant
./install.sh
```

then bind `hey-popup` to a global shortcut (KDE: System Settings → Shortcuts).

## config

| env | default |
|---|---|
| `HEY_MODEL` | `qwen2.5:3b` |
| `HEY_OLLAMA` | `http://127.0.0.1:11434` |
| `HEY_PLACEHOLDER`, `HEY_WIDTH`, `HEY_TIMEOUT`, `HEY_TOP` | quick-bar look/behavior, see top of `hey-quick` |

## tests

```
python3 -m unittest discover -s tests -v
```

covers duration parsing, fuzzy app matching (typos, aliases, model junk), the close-app safety logic, input clamping, and a check that the whitelist, JSON schema and system prompt can't drift out of sync. no Ollama or desktop needed.

## todo

- try FunctionGemma as the router
- voice trigger

## license

[PolyForm Noncommercial 1.0.0](LICENSE). free for personal use, hobby projects, research, and other noncommercial stuff. selling it or using it in a paid product/service needs separate permission.

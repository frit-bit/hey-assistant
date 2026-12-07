# Hey

Hey is a lightweight, local desktop assistant for Linux. Press a shortcut, enter a request, and a local language model through Ollama converts it into a small set of supported desktop actions.

The project is intentionally designed as a safe action router. Requests are processed on the local machine, and the model is never given access to a shell or an arbitrary command runner.

> **Platform support:** Hey is designed and tested as a Linux desktop application. It will not work as-is on Windows or macOS. Some components and actions also depend on X11/XWayland, GTK 3, systemd, PipeWire, and Linux desktop utilities.

## Example requests

```text
hey open discord and open steam
hey set a timer for 5 minutes to stretch
hey close firefox
hey what's my RAM usage
hey search for the Arch Linux installation guide
hey set the volume to 40
hey play-pause
```

## How it works

Hey consists of three small components:

1. **`hey`** receives natural-language text and sends it to a local Ollama model.
2. The model returns a JSON list of predefined actions, constrained by a strict JSON schema.
3. `hey` validates and executes only the actions listed in its fixed allowlist.

The model does not generate or execute shell commands. Each action is implemented by Python or passed to a dedicated system utility, and all action names and arguments are validated locally before execution.

```text
User request
    |
    v
hey-quick or command line
    |
    v
Ollama (/api/chat)
    |
    v
Validated JSON action list
    |
    v
Allowlisted action handlers
```

The quick-entry interface captures text, forwards it to `hey`, and reports the result through a desktop notification or an expandable YAD window. Application launch and close operations are discovered from desktop launcher files rather than from a hardcoded application list.

## Components

| Component | Description |
|---|---|
| `hey` | Main command-line assistant. Routes requests to Ollama, validates model output, and executes supported actions. |
| `hey-quick` | GTK 3 quick-entry window. Displays a frameless, single-line input field and prints submitted text to standard output. |
| `hey-popup` | Global-shortcut integration script. Opens `hey-quick`, passes the request to `hey`, and displays the result. |
| `hey.desktop.in` | Application-launcher template used by `install.sh`. |
| `install.sh` | Creates the local command link and desktop entry. |

## Action reference

The model may select only the actions in the table below. The response schema limits a request to between one and five actions.

| Action | Arguments | Behavior |
|---|---|---|
| `open_app` | Application name | Finds an installed application by desktop-entry name or executable stem. Supports exact matches, prefix matches, substring matches, aliases, fuzzy matching, and extra surrounding words. Launches the application if its executable is available. |
| `close_app` | Application name | Finds the application and closes only a matching process owned by the current user. Flatpak applications are terminated with `flatpak kill`. |
| `open_url` | URL or domain | Opens an HTTP or HTTPS address in the default browser. A bare domain receives an `https://` prefix. If the model misclassifies an installed app name as a URL, Hey routes it through `open_app`. |
| `web_search` | Search query | Opens a DuckDuckGo search in the default browser. URL-encoding is applied to the query. |
| `timer` | `minutes`; optional reminder text | Starts a user-systemd timer that fires once. Displays a notification through `notify-send` when it expires. Durations are capped at 1,440 minutes. |
| `volume` | Volume percentage | Sets the default PipeWire audio sink to a value from 0 to 100 with `wpctl`. Non-numeric text defaults to zero. |
| `media` | `play-pause`, `next`, or `previous` | Controls media playback through `playerctl`. Unknown commands are rejected. |
| `sysinfo` | `disk`, `ram`, `gpu_temp`, or `uptime` | Reports free and total disk space for `/`, available and total system RAM, the first readable GPU temperature sensor, or human-readable uptime. |
| `chat` | Reply text | Returns a conversational answer produced by the model. If no reply field is supplied, the action returns the `arg` value. |

### App discovery

Hey scans the following desktop-entry directories:

- `~/.local/share/applications`
- `/usr/local/share/applications`
- `/usr/share/applications`
- `~/.local/share/flatpak/exports/share/applications`
- `/var/lib/flatpak/exports/share/applications`

Entries are ignored when they are hidden, are not applications, do not define an executable, or require elevated privileges. The built-in aliases include `browser`, `terminal`, `files`, `file manager`, `settings`, `vscode`, and `vs code`.

Aliases and application discovery can be customized by editing `ALIASES` and `APP_DIRS` in `hey`.

### Close-app safety

Closing applications uses a conservative process-resolution strategy:

- Flatpak applications are identified by application ID and terminated with `flatpak kill`.
- Native applications require an exact process-name match.
- Only processes owned by the current user are eligible.
- Shell-wrapper, terminal-wrapper, desktop-shell, system, and protected process names are excluded.
- Applications that cannot be resolved safely are not terminated.
- Command-line-wide matching such as `pkill -f` is never used.

These protections reduce the risk of stopping a desktop service or an unrelated process, but the app-resolution logic should still be treated as application-specific rather than a security boundary.

## Command-line interface

### Run a request

```bash
hey <request>
```

Example:

```bash
hey open firefox and set a timer for 10 minutes
```

### Preview actions

Use `--dry` to print the validated action objects without launching applications or changing system state:

```bash
hey --dry open firefox and set a timer for 5 minutes
```

Dry-run output uses the JSON-like action representation returned by the model after duration correction.

### List applications

```bash
hey --apps
```

This command prints the unique display names of applications currently discovered from desktop entries.

### Usage errors

Running `hey` without a request displays usage instructions. A request cannot reach Ollama if the local service is stopped or unavailable. Model failures are reported without running a partial action list.

## Quick-entry interface

The quick-entry window has the following behavior:

- Enter submits the request.
- Escape cancels the window.
- Clicking away cancels the window.
- The window closes automatically after the configured timeout.
- Empty or whitespace-only submissions cancel without invoking `hey`.
- Submitted text is printed to standard output for `hey-popup` to process.

`hey-popup` runs `hey-quick` with the X11 GDK backend for predictable top-center positioning. A short "thinking" notification is displayed while Ollama processes the request. Results shorter than 300 characters use a desktop notification; longer results open in a YAD text window.

## Requirements

Hey requires a Linux desktop environment and is not currently cross-platform.

### Required platform and software

- A Linux distribution with Python 3.10 or newer
- Ollama running locally
- A JSON-schema-capable Ollama model, such as `qwen2.5:3b`
- GTK 3 and PyGObject for the graphical quick-entry interface
- `libnotify` for `notify-send`
- YAD for results that exceed the notification size
- X11 or XWayland for window positioning

Hey uses Linux-specific desktop integration and system commands. The application launcher may not appear, the quick-entry window may not position correctly, or individual actions may be unavailable on distributions or desktops that do not provide the required services.

The project has been designed primarily for Linux environments that use the same desktop technologies as KDE Plasma. It is not supported on Windows or macOS.

### Desktop service requirements

The quick-entry interface and popup script require:

- GTK 3 with PyGObject
- X11 or XWayland
- a desktop notification service
- YAD for the expandable result window

Individual actions require the following Linux utilities or services:

| Feature | Required software or service |
|---|---|
| Timers | `systemd-run`, a running user systemd instance, and `notify-send` |
| Volume control | PipeWire and `wpctl` |
| Media control | `playerctl` |
| Quick-entry bar | GTK 3, PyGObject, and X11/XWayland |
| Desktop notifications | `notify-send` and `libnotify` |
| Long responses | YAD |
| Application discovery | Linux `.desktop` application launcher files |

Optional utilities:

- `playerctl` for media controls
- PipeWire and `wpctl` for volume controls
- `systemd-run` and a user systemd instance for timers

Recommended model:

```bash
ollama pull qwen2.5:3b
ollama serve
```

The model is configured independently of the desktop environment. Before installation, confirm that Ollama is reachable at `http://127.0.0.1:11434`.

## Installation

Clone the repository and run the installer:

```bash
git clone https://github.com/frit-bit/hey-assistant.git
cd hey-assistant
./install.sh
```

The installer:

- Creates `~/.local/bin` if necessary.
- Links `hey` into `~/.local/bin/hey`.
- Creates `~/.local/share/applications/Hey.desktop`.
- Uses absolute paths from the repository location.

Make sure `~/.local/bin` is included in your `PATH`. For example, add the following to `~/.bashrc` or `~/.zshrc` if it is not already present:

```bash
export PATH="$HOME/.local/bin:$PATH"
```

Then reload the shell or restart your desktop session.

### Bind a shortcut

Bind `hey-popup` to a keyboard shortcut in your desktop environment. For example, on KDE Plasma:

1. Open **System Settings**.
2. Navigate to **Shortcuts**.
3. Add a custom shortcut.
4. Set the command to the absolute path shown by `./install.sh`, such as `/path/to/hey-assistant/hey-popup`.

Alternatively, use the installed **Hey** application launcher.

## Configuration

### Environment variables

| Variable | Default | Description |
|---|---|---|
| `HEY_MODEL` | `qwen2.5:3b` | Ollama model used to route requests. |
| `HEY_OLLAMA` | `http://127.0.0.1:11434` | Ollama API base URL. |
| `HEY_PLACEHOLDER` | `What can I help you with today?` | Placeholder text in the quick-entry field. |
| `HEY_WIDTH` | `640` | Width, in pixels, of the quick-entry window. |
| `HEY_TIMEOUT` | `60` | Time, in seconds, before the quick-entry window cancels itself. |
| `HEY_TOP` | `0.18` | Vertical placement expressed as a fraction of the primary monitor height. |

Set variables before launching the command or desktop entry:

```bash
HEY_MODEL=qwen2.5:3b HEY_OLLAMA=http://127.0.0.1:11434 hey "what time is it"
```

For quick-entry customization:

```bash
HEY_PLACEHOLDER="How can I help?" HEY_WIDTH=720 HEY_TIMEOUT=90 HEY_TOP=0.12 hey-popup
```

Desktop shortcuts and application launchers may need an explicit environment assignment if they do not inherit variables from the user's shell.

### Duration parsing

Timer durations are parsed from the original request rather than trusted to the model's arithmetic. Supported inputs include:

- Minutes, hours, and seconds
- Short forms such as `10m`, `2h`, and `30s`
- Decimal values such as `1.5 hours`
- Combined values such as `1 hour 30 minutes`
- Natural values such as `an hour` and `half an hour`

Seconds are represented internally as fractions of a minute. The resulting timer minutes are clamped to the allowed range of 1 to 1,440.

## Local and privacy behavior

Hey sends request text and the routing prompt to the configured Ollama endpoint. No cloud API is required, and no shell command is derived from model output.

Desktop actions still interact with local services and utilities. For example:

- Opening a URL invokes the system browser.
- A timer creates a systemd unit.
- Volume and media controls call `wpctl` and `playerctl`.
- Application and process operations inspect local desktop and process data.

Review the allowed actions and process-closing protections before granting global-shortcut access or modifying the source.

## Testing

The test suite covers duration parsing, fuzzy application matching, aliases, model-junk cleanup, close-app safety, action argument clamping, and allowlist/schema/prompt synchronization.

Run all tests:

```bash
python3 -m unittest discover -s tests -v
```

The tests do not require Ollama or a graphical desktop session.

## Roadmap

- Evaluate FunctionGemma as the routing model.
- Add an optional voice trigger.

## License

Hey is licensed under the [PolyForm Noncommercial License 1.0.0](LICENSE), with additional terms for internal business use and commercial exploitation.

Organizations may use and modify Hey for their own internal operations, including installing it on employee devices, even when those operations are commercial. Without separate written permission, they may not otherwise monetize Hey, including by selling or licensing it, charging for access, providing paid hosted access, or bundling it into a paid product or service. The additional terms in the LICENSE file control if they conflict with the PolyForm terms.

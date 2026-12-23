---
name: deepseek-harness-sync
description: "Use when wiring Hermes config into DeepSeek Harness."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows]
metadata:
  hermes:
    tags: [deepseek-harness, dsh, mcp, skills, providers, desktop]
---

# DeepSeek Harness (DSH) ↔ Hermes sync

## When to Use

Use when the DeepSeek Harness desktop app must gain Hermes' providers, MCP servers or skills, or when its `cordis.patch.yml` needs editing, validating or debugging.

DSH is the official DeepSeek desktop agent app (`%LOCALAPPDATA%\Programs\DeepSeek Harness`, userData `%APPDATA%\@deepseek-ai\dsh-desktop`). Its agent home is `~/.dsh`; the Electron app always boots the reserved profile `~/.dsh/profiles/desktop`.

## Where configuration lives

| File | Role |
|---|---|
| `~/.dsh/profiles/desktop/cordis.patch.yml` | the profile's own patch layer — where the app's settings UI writes and where user entries belong |
| `~/.dsh/cordis.patch.yml` | home-level layer applied over EVERY profile (outranks the profile layer) |
| `~/.dsh/.credentials.yaml` | credential store (`refs:` name → secret); lookup order: store → launch env → project `.env` → `~/.dsh/.env` |
| `~/.dsh/skills` | user skill root (scanned by the `skill-filesystem` provider) |

Patch semantics: a row with an existing `id` **replaces that entry's whole config**; new plugins are added with `- insert:` rows whose item `name` is a package specifier. Profile and home patches are independent; a duplicate `serverName` makes the later MCP entry fail.

## Providers (llm-pi-ai)

```yaml
- id: llm-pi-ai
  config:
    providers:
      openrouter:            # catalog route: pi-ai ships endpoint+models
        apiKeyEnv: OPENROUTER_API_KEY
      my-gateway:            # hand-declared route needs api + baseURL + models
        displayName: My Gateway
        apiKeyEnv: MY_KEY
        api: openai-completions   # or anthropic-messages / openai-responses / google-generative-ai
        baseURL: https://gateway.example/v1
        models:
        - id: model-id
```

- Route names that pi-ai already catalogs (`openrouter`, `opencode`, `opencode-go`, `deepseek`, `openai`, …) need only `apiKeyEnv`; model ids, endpoints and protocols come from the catalog.
- An explicit `models:` list **replaces** the catalog; entries inherit metadata from the catalog for matching ids, the rest take `defaultContextWindow` / `defaultMaxTokens`.
- A missing credential fails only at request time with `MISSING_CREDENTIAL`; the route still lists its models.

## MCP servers

```yaml
- insert:
    - id: mcp-<name>
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: <name>        # [A-Za-z0-9_-]{1,32}, unique across home+profile layers
        transport: stdio          # or streamable-http + url/headers
        command: C:/path/server.exe
        args: []
        env: {}                   # secrets survive scrubbing only here or via ${credential:NAME}
        cwd: C:/path              # optional
        startupTimeoutMs: 120000  # raise for slow servers
```

Tool names reach the model as `mcp__<serverName>__<tool>`. DSH has no tool-slimmer: every MCP tool schema is in every request, so do **not** port 100+-tool servers (e.g. `rea-agents` exposes ~265) without need — they can consume most of the context window.

## Skills

DSH discovers `<root>/<name>/SKILL.md` and flat `<root>/<name>.md` at the TOP level of a root only — nested `**/SKILL.md` is deliberately ignored. Hermes skill trees are nested by category, so flatten them into `~/.dsh/skills` with directory junctions:

```python
subprocess.run(['powershell','-NoProfile','-Command',
  "New-Item -ItemType Junction -Path '<dst>' -Target '<src>' | Out-Null"])
```

(or one `.bat` of `mklink /J "<dst>" "<src>" >nul` lines — far faster for hundreds). Remove a junction with `ctypes.windll.kernel32.RemoveDirectoryW(path)`: `rmdir`, `Remove-Item` and `os.rmdir` either fail or leave it. Never `rm -r` a junction.

The catalog injects every skill's name + description into each session; `catalogDescriptionMaxLength` (tool-skill config, default 500) caps the cost. 700 skills ≈ 25k tokens at 240.

## Validate without launching the app

The `--dump-config` CLI refuses the reserved `desktop` profile, but the same patch composes against a CLI-managed profile:

```bash
node "$APPDATA/npm/node_modules/@deepseek-ai/dsh/lib/bin.js" --profile web \
  --patch "C:/path/to/new_patch.yml" --dump-config > dump.yml
```

Exit 0 + your rows in the dump proves YAML, schema and package resolution. `patch: entry "X" not found` warnings are harmless for rows that only exist in the other profile.

**Live proof**: with the app running, HMR watches `cordis.patch.yml`; a valid write applies immediately and the MCP servers' processes appear within seconds (`Get-Process`/`Get-CimInstance Win32_Process` start times). A rejected write leaves the old composition running — no spawns.

## Soul / persona (the Hermes `SOUL.md` equivalent)

DSH has three places for identity, and they are not interchangeable:

| Slot | Where | Scope |
|---|---|---|
| Deployment persona | a `system-prompt` row (`@deepseek-ai/dsh-system-prompt`) in `~/.dsh/cordis.patch.yml` | every profile and session |
| Per-agent persona | `@deepseek-ai/dsh-persona` row inside `~/.dsh/.agent-presets/<id>/agent.cordis.yml` | that preset's sessions only; shadows the deployment persona |
| Instruction files | `$DSH_HOME/AGENTS.md` (fixed name) + project `AGENTS.md`/`CLAUDE.md` chain | always prepended, user-role `<system-reminder>` |

Rules learned the hard way:
- **Read the installed `lib/types/index.d.ts` before writing a field.** The `0.2.x` line uses `personaPrefix` / `personaSuffix` and persona `prefix`; the newer repo docs say `persona` / `text`. A preset written from the newer docs (`text:`) is listed as broken by the installed roster.
- A patch row whose `id` already exists **replaces the whole config** — repeat `includeHarnessIdentity`, `includeRuntimeContext` and `personaSuffix: 'Your working directory is {{cwd}}.'` (the `dsh-web-app` bundle owns that default) or those lines disappear.
- Never mount `dsh-persona` in a profile/home patch: it needs an agent scope and collides with the registry's `deployment:persona-*` registration (fails loud).
- The home-level `$DSH_HOME/AGENTS.md` name is fixed; only project-level candidate names are configurable (`instructionFileCandidates`), and `@path` imports do not exist.
- Souls are prompt templates: `grep -c '{{' <soul>` must be 0 unless the references are registered (`model`, `cwd`), otherwise assembly throws.
- Presets are copy-only: copy a shipped/user preset directory, then edit it. Sessions can switch preset only before they produced anything, so role separation means one session per role.
- **The desktop app does not read `~/.dsh/.agent-presets` at all** (its own bundle text: "Nothing reads that directory any more"). App-version presets are **declarations**: rows `preset-<id>` of package `@deepseek-ai/dsh-agent-preset`, `config: {id, name, description, order, plugins: [<child plugin rows verbatim>]}` — add them with `- insert:` in `~/.dsh/cordis.patch.yml` (home layer reaches the desktop profile). Directory presets still work for the CLI line (`@deepseek-ai/dsh-agent-presets`, `roots`, `includeUserRoot`).
- **Base a hand-made preset on the app's own shipped composition, never on a copy made for another DSH version.** The build ships `dsh/node_modules/@deepseek-ai/dsh-web-app/presets/{standard,cordis,minimal,ptc}.patch.yml` inside `app.asar` — extract `standard.patch.yml` and change only the `persona` row. A copied foreign composition carries rows the build cannot satisfy (`tool-ralph` waits forever for `workflowEngine`, which only `dsh-workflow-ptc`/`dsh-tool-workflow` provide) and the roster then shows the whole preset as `Failed to load` with a per-row diagnostic.
- A `skills:` `customSkillDirs` entry built with `!!js … createRequire(baseUrl).resolve('@deepseek-ai/dsh-agent-preset/package.json')` works only inside the web-app package; in a home-patch declaration `baseUrl` differs, so drop that config and let `skill-filesystem` use its default `~/.dsh/skills`.

Prove the patch without touching the live config:

```bash
node "$APPDATA/npm/node_modules/@deepseek-ai/dsh/lib/bin.js" --profile web \
  --patch C:/path/probe.yml --dump-config > dump.yml 2>err.txt; echo rc=$?
```

`rc=0` plus your marker in `dump.yml` proves YAML, field names and row replacement; the home layer is dumped last, so it outranks the profile layer. `patch: entry "X" not found` on stderr is harmless for rows that live only in the desktop profile. There is no CLI validator for a preset (`--patch <preset file>` only produces those warnings) — confirm it in the app's Settings → Agent Presets list, which names a broken preset's reason.
- The rewritten workflow lives in DSH itself at `~/.dsh/skills/editing-cordis-compositions/SKILL.md` (top-level dir = scanned; 72 lines): plane table, patch dialect, declaration format, package-inventory rule, persona fields + strict template vars, `customSkillDirs` trap, verification route. Point a preset persona at it instead of restating the mechanism.

## Pitfalls

- `dsh` CLI and the desktop app bundle different plugin versions; the app resolves bundled `@deepseek-ai/*` itself, but stale packages under `~/.dsh/profiles/node_modules` (from an old CLI install) can shadow non-bundled plugins.
- Always back up `cordis.patch.yml` before writing (`cordis.patch.yml.bak-<ts>`); the app rewrites this file from its settings UI.
- Never copy API-key values between apps: reference credential names and let the user paste them in DSH Settings → Models.

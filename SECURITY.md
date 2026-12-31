# Security

Read this before the first start.

- **The sandbox is off.** `START_CONDUCTOR_DSH.cmd` starts DSH with `DSH_PERMISSION_MODE=danger-full-access`, because Git Bash cannot run under the default Windows sandbox (`couldn't create signal pipe, Win32 error 5`). The models can then read, change and delete any file your Windows user can. Use it only on projects with a backup or a pushed git history.
- **Rules in role texts are instructions, not locks.** "Never push", "ask before delete" and "confidential text stays with Claude" are followed by the models; nothing enforces them.
- **Your text goes to the model providers.** Worker and helpers send project text to the DeepSeek route you choose. Confidential text needs cards marked `Executor: CLAUDE`, and even then it goes to Anthropic.
- **What the generator changes:** one marked block in `~/.dsh/cordis.patch.yml`, a `<route>-kit` copy of your worker route and the default preset in the DSH desktop profile, the Oh My Claude settings, and two patches in `dsh-oh-my-claude` (`cli.js`, for prompts too long for a Windows command line; `mcp.js`, so that `wait_agent` runs alone). It keeps backups of the files it edits, except the small Oh My Claude state files.
- **The launcher stops** leftover billion-context proxy processes and clears `ANTHROPIC_*` variables for that DSH start only.
- **No keys here.** DSH and Claude Code keep their own logins; `podium.env` must never hold a secret.

Found a problem? Open a private security advisory on GitHub.

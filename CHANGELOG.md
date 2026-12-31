# Changelog

## 0.2.0 - 2026-12-31
- Fixed: presets did not build on DeepSeek Harness 0.4.0-rc.1 (no delegation group any more).
- Four guards: empty waits, strategist web requests, heavy commands of the card engineer, new steps in a full session.
- `wait_agent` no longer runs beside the start of the child (`mcp.js` patch).
- A new plan step gets a new card engineer, at most 2 cards; a wait is at most 15 minutes.
- Helper joins short commands; the worker takes the light preset.
- `stuck.py`; `measure_day.py` also takes "YYYY-MM-DD HH:MM" and reports the guard counts; helper limit is now 5 commands per message.
- The strategist no longer opens source files itself; the helper finds, the card engineer reads.

## 0.1.0 - 2026-12-23
First version: roles, preset generator, installer, launcher, reports, 7 skills, tests.

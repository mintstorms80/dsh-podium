// Mounted only in the aw-card-engineer preset: full suites / dry-runs / lint go to `helper`, not to the architect's own pwsh.
// The same rule as prose was ignored: helper called 3 times in 29 card sessions (measured 2026-12-25).
export const name = 'aw-card-guard';
export const inject = ['tools'];

export const HEAVY = /aw\.py['"]?\s+(dry-run|card-lint|queue-check)\b|\bbash\s+tools\/gate\.sh\b|\b(pnpm|npm|yarn)\s+(run\s+)?gate\b/;
// escape for what the helper may not see (Executor: CLAUDE rows) or cannot do; measure_day.py counts the uses
export const OWN = /#[ \t]*aw-own:[ \t]*\S/;

export const blocked = (tool, command) => tool === 'pwsh' && HEAVY.test(command || '') && !OWN.test(command);

export const REASON = 'aw-card-guard: dry-run, card-lint, queue-check and the full gate are `helper` work, not yours. '
  + 'Call the `helper` tool now with these exact commands (absolute scratch path, a timeout per command), then `wait_agent` '
  + 'alone in your next message. Only if the helper may not see the output (Executor: CLAUDE) or already failed on this row: '
  + 'repeat the command with a last line `# aw-own: <reason>`.';

export function apply(ctx) {
  ctx.on('tools/pre-execute', (exec, next) => blocked(exec.name, exec.arguments?.command)
    ? { kind: 'deny', reason: REASON, info: { name: 'AwCardGuard', code: 'AW_CARD_GUARD' } }
    : next());
}

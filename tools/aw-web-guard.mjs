// Mounted only in aw-conductor: web requests from its own pwsh are `helper` work
// (measured 2026-12-29: 57 of 81 strategist commands in awkit-reddit were web requests).
export const name = 'aw-web-guard';
export const inject = ['tools'];

// shortcut: matches a client in command position, not every way to reach the net (gh, a script file)
export const NET = /(^|[;|&({=\n]|\$\()[ \t]*(Invoke-WebRequest|Invoke-RestMethod|iwr|irm|curl(\.exe)?|wget)(?=\s)|urllib\.request\.urlopen|\brequests\.(get|post)\(/i;
const LOCAL = /https?:\/\/(localhost|127\.0\.0\.1)/i;
export const OWN = /#[ \t]*aw-own:[ \t]*\S/;

export const blocked = (tool, command = '') => tool === 'pwsh' && NET.test(command) && !LOCAL.test(command) && !OWN.test(command);

export const REASON = 'aw-web-guard: web requests are `helper` work, not yours. Give the `helper` tool the URLs or queries '
  + 'and what to bring back (short lines with the source), then `wait_agent` in your next message. Only if the helper '
  + 'cannot do it or already failed: repeat the command with a last line `# aw-own: <reason>`.';

export function apply(ctx) {
  ctx.on('tools/pre-execute', (exec, next) => blocked(exec.name, exec.arguments?.command)
    ? { kind: 'deny', reason: REASON, info: { name: 'AwWebGuard', code: 'AW_WEB_GUARD' } }
    : next());
}

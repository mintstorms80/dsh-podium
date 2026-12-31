// Mounted only in aw-conductor: a full session starts no new PLAN step (card_engineer). The same rule as prose
// ("tell the Author when you wait for him anyway") never fired: an autonomous chain does not wait (measured
// 2026-12-30: 4 `SESSION NEW` verdicts in one session, no hand-off, 8 cache rewrites). session_check.py judges.
import { execFile } from 'node:child_process';
import { existsSync, readdirSync } from 'node:fs';
import { homedir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

export const name = 'aw-session-guard';
export const inject = ['tools'];

const CHECK = fileURLToPath(new URL('./session_check.py', import.meta.url));
const LOCAL_PY = join(process.env.LOCALAPPDATA || '', 'Python', 'pythoncore-3.14-64', 'python.exe');
const PY = existsSync(LOCAL_PY) ? LOCAL_PY : 'python';

export function logFile(sessionId, root = join(homedir(), '.dsh', 'sessions')) {
  return readdirSync(root).map(d => join(root, d, sessionId, 'session.v4.jsonl.zstd')).find(f => existsSync(f));
}

export function verdict(file) {
  return new Promise(done => execFile(PY, ['-I', '-B', CHECK, file], { timeout: 30000 },
    (err, out) => done(String(out).match(/^SESSION NEW .*$/m)?.[0].trim() ?? null)));
}

export const reason = full => `aw-session-guard: ${full}. Start no new PLAN step in this session. Wait for the children `
  + 'already running and accept their step, write `.hermes/plans/HANDOFF_<date>_<step>.md`, then END your turn with '
  + 'the two "session is full" lines (open a new session, type go). Only if the Author, after reading those lines, told '
  + 'you to go on here: repeat the call with a last line `aw-own: Author said continue`.';

// self-check on a real session: node aw-session-guard.mjs session-<uuid>
if (process.argv[1] === fileURLToPath(import.meta.url)) console.log(await verdict(logFile(process.argv[2])) ?? 'KEEP');

export function apply(ctx) {
  ctx.on('tools/pre-execute', async (exec, next) => {
    if (exec.name !== 'card_engineer' || !exec.agent || /aw-own:[ \t]*\S/.test(JSON.stringify(exec.arguments ?? ''))) return next();
    let full = null;
    try {
      const file = logFile(exec.agent.id);
      if (file) full = await verdict(file);
    } catch { /* fail open: never block on a guard error */ }
    return full ? { kind: 'deny', reason: reason(full), info: { name: 'AwSessionGuard', code: 'AW_SESSION_GUARD' } } : next();
  });
}

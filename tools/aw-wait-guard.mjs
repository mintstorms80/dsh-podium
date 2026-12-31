// Mounted in aw-conductor and aw-card-engineer: wait_agent with nothing running below the caller only sleeps
// (measured on one project: 20 such waits, 509 minutes). Prose did not stop it, so the call itself is refused.
export const name = 'aw-wait-guard';
export const inject = ['tools', 'subagents', 'agents'];

export const REASON = 'aw-wait-guard: nothing to wait for - no subagent below you is running. If you meant to start one, '
  + 'start it now and call `wait_agent` after it says "started". Finished reports are already in your messages or files. '
  + 'For a background job use `job_output`; if you wait for an answer from the lead or the Author, end your turn.';

export async function idle(ctx, agent, signal) {
  if (agent.inbox?.nextStep?.length) return false; // a report is already pending: the wait returns at once
  const all = await ctx.subagents.listDescendants(ctx.subagents.rootOf(agent).id, signal);
  const below = new Set([agent.id]);
  for (const e of all) if (below.has(e.parentId)) below.add(e.id); // listed parent-first
  below.delete(agent.id);
  return ![...below].some(id => ctx.agents.get(id)?.status === 'running');
}

export function apply(ctx) {
  ctx.on('tools/pre-execute', async (exec, next) => {
    if (exec.name !== 'wait_agent' || !exec.agent) return next();
    let empty = false;
    try { empty = await idle(ctx, exec.agent, exec.signal); } catch { /* fail open: never block on a guard error */ }
    return empty ? { kind: 'deny', reason: REASON, info: { name: 'AwWaitGuard', code: 'AW_WAIT_GUARD' } } : next();
  });
}

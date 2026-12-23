---
name: session-handoff
description: Write a handoff doc when work moves to another session.
version: 1.0.0
author: hermes-architect-v1-aw-kit
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [handoff, documentation, session-management]
    related_skills: [be-ambitious]
---

# Session handoff

A handoff is ONE file that the next session can act on with no access to this transcript. The trigger is the owner asking for "everything I need to continue in another session", usually because he changes profile, project or machine, or because an idea has to survive into a project that does not exist yet.

## When to use

- The owner asks for the full context to continue elsewhere.
- A long build ends mid-way and the state lives only in this context.
- An idea, a decision or an open question must reach a different project or profile.

Not for: a status report inside the same session (answer in chat), or a durable procedure (that belongs in a skill, and the handoff points at it).

## Rules (every handoff)

1. **One doc plus one paste block.** The chat carries the block, the file card and the numbered steps; it does not repeat the doc.
2. **Nothing from memory alone.** Every number in the doc (version, size, hash, count) is generated from the files in the same turn. What you only remember is labelled "recalled, not re-measured"; what was not run is `UNMEASURED`.
3. **Two columns of truth:** a table of what was measured (method + result) and what was not (UNMEASURED + why). No "should work".
4. **Verification next to the state:** the exact commands whose last lines prove it, with the expected last lines. The next session re-proves everything in one paste.
5. **Absolute paths, profile name, model name.** The next session starts in a different working directory and does not inherit your assumptions.
6. **The paste block is complete as-is:** path to the doc, the project's normal start, the standing rules, and what NOT to do (no commit, no delete, do not edit the owner's files). He pastes it; he does not edit it.
7. **Deliver files, not prose.** A `MEDIA:` card for the doc, a dated zip bundle beside it, numbered "what I do" steps. A Temp folder is prunable, so say "save the bundle somewhere permanent".
8. **Register it where recall reaches it.** A shared memory/fabric entry (summary + full path + the open question) - a docs folder alone is invisible to the next session.
9. **Reply in Bulgarian**, code and paths in Latin, and end with ONE question - the decision the next session needs first.

## Procedure

1. Fix the destination: which project, which profile, which model starts the next session, what the first task will be. If unknown, write for the default launcher and say so.
2. Regenerate the inventory from disk: one loop that prints name, version (frontmatter), size, sha256 prefix and path for each artefact. Keep the runner in the doc so the next session can re-run it.
3. Collect the prohibitions: what only the Author may do, which files must not be touched, which generated files must not be hand-edited.
4. Split measured / unmeasured, and copy the real last lines of the runs that proved things - never an invented number.
5. Write the doc in the skeleton below, then read it as a stranger: does every path exist, does every number have a method, is the open question the first thing visible?
6. Zip the doc with its companions, compare the zip's bytes with the sources and report the CRC result.
7. Deliver: block first, cards second, `Wrote:` list, then the question.
8. Write the recall entry (fabric / memory bank) pointing at the absolute path.

## Doc skeleton

Use these sections in this order; drop one only if it is genuinely empty.

```
0  How to use this file      - three lines: start this way, paste that, done
1  In short                 - 5 bullets: what exists, what links to what, what is measured
2  Inventory                - GENERATED table: version, size, sha256, path
3  What is what             - decision table: this artefact / role / not for
4  How it works             - the flow as a short code fence, then the field list
5  How it links to X        - the host system, project or kit, with file:line evidence
6  Measured vs unmeasured   - the two columns, plus the known judge defects
7  The open idea/decision   - options, cost each, recommendation, the question for the owner
8  Open threads             - numbered, each with who owns it and the default
9  First message           - ONE fenced block, self-contained
10 Rules and traps         - the user's standing rules + measured pitfalls
11 Where everything is     - paths, backups/rollback zips, verification commands + expected last lines
   Glossary                - only the terms a newcomer needs
```

## Pitfalls

- **Numbers copied from an earlier session's notes look measured and are not.** Label them as recalled or delete them; a stranger cannot tell the difference and will trust them.
- **A paste block without the doc's absolute path is useless.** The next session has no transcript: it sees only what the block says.
- **The paste block must name the prohibitions.** "Continue the work" without "do not commit, do not edit my file, ask in one questionnaire" gets a helpful agent doing exactly the wrong thing.
- **Never paste the doc body into chat.** The owner scrolls, and the copy he takes is truncated. Card the file and keep the chat to the block.
- **Do not restate a skill's rules in the handoff.** Cite skill name, version and path; a second copy forks the source and drifts.
- **Do not fix the state you are documenting.** The doc says what exists; repairs get their own change, run and evidence.
- **An untested path stays UNMEASURED.** Never write "recommended approach" over something you did not run.
- **A handoff with no single open question** lets the next session start from the middle of the story. Lead with the one decision.
- **The docs folder may be prunable (Temp).** Zip it and say where to keep it, or it is gone in a day.

## Verification (of the handoff itself)

- Every path in the doc exists (check them in the same turn).
- Every number has a method beside it or the word UNMEASURED.
- The zip is CRC-clean and byte-identical to its sources.
- The paste block alone would let a zero-context session start correctly.
- Exactly one question is left open, and it is the one that changes the next move.

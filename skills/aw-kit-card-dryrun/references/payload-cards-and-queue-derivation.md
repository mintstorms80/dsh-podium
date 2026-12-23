# Payload cards and derived queues

Use when a ROTE card's STEPS are a `cp` of a prebuilt file instead of a heredoc, and when a new one-card batch is derived from a proven sibling queue.

## Build the payload from committed bytes

1. Read each source with `git show HEAD:<path>` (bytes), never the working tree - a dirty neighbour must not leak into a payload.
2. Apply every edit as an exact replacement guarded by `assert text.count(old) == 1`; assert the result holds no `\r` bytes.
3. Write the payloads to a path the card names as READ-ONLY but never edits. Print `len` and a `sha256` prefix for BOTH the pre-state and the post-state of each file; those pins become the card's PRE-FLIGHT and STEPS Expected cells. Put the builder itself in the evidence folder, not in the worker's OWNS.
4. Prove the payloads before writing the card, by default in a scratch copy of the project; use the live tree only when `git status --short` is empty for those paths and no worker is running. Copy them into place, run the project's own verifier, its contract check, `gate.sh` and integrity, and record the exact expected lines (a verifier's `held/failed/skipped` total is the RED/GREEN proof - keep that total in INVARIANTS so a drifted payload cannot pass by relaxing an assertion).
5. After a live-tree proof put the files back with `git checkout -- <paths>` and re-measure the pre-state lengths and hashes. This is a restore ONLY when `git status --short <dir>` was empty BEFORE the apply; if the file was already dirty, back up its bytes and copy them back by hand - checkout would destroy someone else's accepted work.
6. Add a PRE-FLIGHT step that hashes the payload itself before the `cp`: a stale or hand-edited payload then stops the worker instead of silently producing a wrong file. Report the measured diff stat in the card or label it UNMEASURED; never print a plausible insertion/deletion count you did not run.

## Derive a one-card queue from a sibling

- Copy the most recent proven queue file and replace only the title, the `Chain:` line, the table rows and the START BLOCK's card range with exact string substitutions. The stop list, WORKLOG format, do-not-touch rules and `QUEUE DONE` contract stay byte-identical - a hand-typed queue silently drops a clause the worker depends on.
- Grep the derived file for the old card ids, old title and old chain, then run `aw.py queue-check <queue>`; a stale id in the START BLOCK sends the worker to the wrong card.
- Update the chain arithmetic with the new card's measured delta; a payload card that adds no the kit project test uses `+0` and leaves the ratchet floor unchanged.

`Plan refs:` must list every line the plan check expects: see `docs/CARD_LINT_RULES.md` of AWKIT.

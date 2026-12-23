# Rehearsing a kit release / rollout card

For a card whose STEPS commit a kit, bump a version, or copy kit files into sibling projects. Its own bytes touch live trees, so rehearse in a scratch tree of copies with the real root string substituted in every command before running it; the per-command transcript (command, rc, elapsed time, output) is the DRY-RUN PROOF.

## Scratch shape
- Copy the kit repo, the architect repo and every target project to scratch; substitute the real root in every command. Run each re-run in a FRESH scratch dir: a copied `.git` has read-only objects and `shutil.rmtree` on it dies with WinError 5.
- Projects too large to copy get a stub that prints `SKIP no gate.sh` (or their real pre-flight line). Tag their live rollout UNMEASURED in the proof and the reply: a stub does not prove the copy.
- Keep the full transcript; trim output only where every token the Expected cells name survives.

## Acceptance is the GATE, not project integrity
- A project can already print `INTEGRITY FAIL` before the upgrade (frozen files from its own history). Never make integrity OK a rollout criterion - a correct upgrade then looks broken. Compare the GATE before and after; accept `same_gate=0` only when the two lines are IDENTICAL, including a failing count, and name the pre-existing failure in the proof.
- After `--apply` on the architect's own tree, core files whose baseline sha was not carried (`BASELINE-CARRY ... skipped=`; kits before 2.9.11 carry none) are `FROZEN-CHANGED` until `integrity --write-baseline --i-am-architect`. That is an AFTER step for the architect, not a worker row: a ROTE or CENSUS card with that flag in a command fails card-lint L26.
- Read the upgrade verdict with `grep '^KIT-UPGRADE'`, not `tail -1`: the script prints `NEXT:` and `LEDGER:` after it.
- A version census is evidence: count the installed `KIT_VERSION` files after the sweep and paste the distribution rather than claiming all projects were upgraded.

## Doc-rot and budgets on the first pass
- Run the kit's doc-rot guard on the FIRST scratch rehearsal, not at the end. It fails on a command/path/placeholder/budget/marker in kit text that is not real: a DRY-RUN DUTY line naming a check file absent from `payload/`, and a prompt grown past its char cap, both fail the kit selftest after the release script copies them. Fix the source text and add an explicit budget assert to the release script so the next draft cannot reintroduce it.
- An edit to a frozen engine file is visible as `FROZEN-CHANGED` in integrity until the architect re-baselines; that is expected sequencing, not a defect to fix inside the card.

## Refusal mutants (negative controls)
- A mutant must carry every input file the script opens and change exactly ONE input. A scratch dir missing a required prompt dies with `FileNotFoundError` before the refusal branch; a mutant that changes both the CHANGELOG and a notes length cannot tell you which guard fired. Read the `open()` calls first, copy those inputs into the mutant dir, then assert the intended `... REFUSED` token.
- An exception traceback is an invalid RED, not a kill: verify the mutant fails for the intended reason before calling the guard proven.

## Proof hash
- When the card pins a hash of its own command rows (`ROWS sha=<hex>`), compute it from the GENERATED card with the project's parser (`cardlint.dry_sha(cardlint.parse_card(text))`, `text` being the card's content), write it into the proof, regenerate once more and assert the hash did not move. A hash taken from a draft before the final generator edit is stale, and card-lint L61 refuses it on a READY or RUNNING card.

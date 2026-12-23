---
name: be-ambitious
description: "v2 - Aim a task higher, deeper, wider; rewrite or do it."
version: 2.2.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [prompting, planning, quality]
    related_skills: [plan-ambitious, plan-project, plan-synth]
---

# Be ambitious (v2.2.0)

Raise the standard of a task, not its size. The method is Felix Rieseberg's ("How to be more ambitious: a tutorial for humans with models", 13 Oct 2026): three kinds of ambition, **Altitude** (aim at the outcome), **Depth** (work the way the field's best do) and **Range** (borrow other fields). His fourth kind, Speed, is how most people already use AI, so it is skipped.

## When to Use

- `/be-ambitious <task>`, or: "be ambitious", "aim higher", "go deeper", "what would an expert do here", "raise the bar", "rewrite my prompt like a pro would".
- Don't use for: adding features or scope, polishing a prompt's tone or length, trivial one-step questions.

## Rules

1. **Better, not bigger.** Same goal, higher standard. No extra deliverables (files, reports, features, side quests) and no behaviour changes nobody asked for: if you spot something else worth changing, report it, don't do it. A suggestion that makes the job larger without making it better is dropped.
2. **Do what experts do, not how they talk.** Use a field's methods and instruments. "Write like a short seller" is role play; "do what a short seller does to research their position" is Range.
3. **An outside judge decides.** Never grade your own work. Name something other than you or the user that shows the result is right (tests, benchmark, reproduction, held-out data, measurement, a domain reviewer, real user behaviour) and say what counts as a pass and as a fail. A tool you can run beats a reviewer.
4. **Hard target, honest report.** A specific hard goal beats "do your best" (Locke and Latham, cited by Felix). Report against the judge in real numbers: a hard target missed and measured is a good result, a faked one is not.
5. **Never invent.** If you cannot name a source, tool, number or result with confidence, say so, or check it with `web_search` / `web_extract`. All of this needs a computer, the real data and the right connectors: if one is missing, name exactly what is missing and what it would unlock.
6. **Ambition raises the standard, not the permissions.** Never delete, empty or overwrite data, spend money, or send or publish anything without an explicit go-ahead for that exact action. A task that seems to call for it, or a target that looks like junk (`.tmp`, cache, "old"), is not a go-ahead: list exactly what would be touched, ask in one line, and stop. Editing the files the task is about is fine. Also ask before replacing what the user asked for instead of raising it.
7. **Stay inside what the task points at.** Read only what the task names and what those files directly depend on. Do not browse parent or sibling folders, other projects or the whole disk; if you need more data, say what and where, and ask. Keep scratch scripts in the system temp folder, not beside the user's files.

## Procedure

1. **Read the input.** The task is whatever follows `/be-ambitious`, else the user's latest request; if neither exists, ask for it in one line and stop. Classify it:
   - *Task to do*: an instruction to you, and you have the means to act on it (files, tools, access). Plan it at the ambitious level, then do it.
   - *Prompt to improve*: the user asks for a rewrite, or the text is a task for another agent or tool, or you lack the means to act. Stop after the rewritten prompt.
   - Cannot tell: treat it as a prompt to improve.
   - Whichever it is, Rules 6 and 7 apply before any action: stay inside what the task names, do the read-only and reversible parts, then ask before the rest.
2. **Name the field** (e.g. "SRE incident response", "supply-chain planning") and the **goal beyond the goal**, one line each.
3. **Pick the types.** Most tasks need one or two. Say which you skipped and why.

   | Type | Fits when | Skip when |
   |---|---|---|
   | Altitude | the task serves an outcome (a tell: people would hold a meeting about it) | creative work with no outcome beyond itself |
   | Depth | the task should be done really well | throwaway work |
   | Range | the result has to land with people, or the obvious field is out of ideas | a narrow fix with one right answer |

4. **Run each picked type** (sections below). Name real things, not categories.
5. **List what it needs**: data, tools, access, each marked *have* or *missing*.
6. **Write the output** (Output section), then **Next**.

### Altitude: aim at the outcome

Ask what should happen next: the goal beyond the goal. Felix went from asking Claude to fix single crashes to asking it to keep his apps crash-free. Build a ladder of three rungs, each more ambitious than the last:

1. *Understand, don't fill in.* Take in all the data you can reach; work out what changed, why, and what to do about it.
2. *Get to the decisions.* Pick the few most urgent decisions and draft the options with arguments for and against.
3. *Replace the ritual.* Redesign how the outcome is reached so the task is no longer needed; show from the user's own history that it would have worked, and run it beside the old way.

Rung 3 is where durable workflows live, and it needs setup first: to keep apps crash-free, Felix's Claude needed crash reports, a map from app version to git commit, and Windows, macOS and Linux machines to reproduce and verify fixes. Put that setup in the plan. A rung with no outside judge is too high, so step down one rung ("go make money" is still too high for most).

### Depth: work like the field's best

Go one level below the task, to the underlying data, tools and problems. Answer for the field:

1. What would a top professional do here that the user is not asking for?
2. What is the rawest material they would start from, instead of what has been digested for the user (the dataset, not the chart; the filing, not the article; logs and code, not the bug report; the methods section, not the abstract), and where does it live?
3. Which specific methods, tools or commands, and why does each fit?
4. What, other than you or the user, shows the result is right (rule 3)?

Then push. Set a goal that looks unreasonable and treat it as reasonable (asked for 5 s instead of 10 s? aim for 200 ms). Challenge what everyone believes: try to reproduce it from the raw data. Once deep in the data, look for a blind spot nobody has named and check that it predicts on data it has not seen.

### Range: bring in other fields

1. **Replace the nouns with verbs.** A quarterly review is not "a deck", it is "getting busy people to believe a story about cause and effect, and to decide under uncertainty, in 30 minutes". The verbs show which fields can help.
2. **Assemble the crew.** For each field give the job they would really do and their method or tool. (For a deck: analyst, journalist, editor; if it is presented, a motion and audio designer; as a red team, a short seller and a forensic accountant.) A field brings its software, not only its ideas: Felix's colleague renders interior designs in Blender.
3. With `delegate_task`, give each field its own subagent with that field's method and tools.

## Output

Size it to the task: a one-line task gets a few lines of plan, and a task to do gets about ten. Write in the user's language; keep code, commands, ids and the type names (Altitude, Depth, Range) in Latin. In this order:

1. Field, goal beyond the goal, and whether this is a task to do or a prompt to improve.
2. Types picked and skipped, one line each.
3. The plan per picked type: Altitude = the ladder; Depth = the four answers and the hard target; Range = the verbs, then the crew.
4. Needs, marked have / missing.
5. **Prompt to improve:** the rewritten prompt in ONE fenced block, in the user's voice, starting from the raw material, naming the methods, ending with the outside judge and its pass criterion. Write nothing to disk, and fix mistakes inside the block, not in a note after it. **Task to do:** no rewritten prompt; the work is the product.
6. **Next.** Prompt to improve: offer to run it now, in one line, and stop. Task to do: take the highest rung you can finish and check with the access you have now, say which in one line, and do it (within Rule 6). If rung 1 turns out to need access you lack, name it and stop. Close with the judge's raw result, or `UNMEASURED` if it was not run.

## Example

Shape only, do not reuse its content. `/be-ambitious Find out why our checkout page got slower last week.` (no data attached, so: prompt to improve)

- Field: web performance engineering. Goal beyond the goal: checkout stays fast and a slowdown is caught the day it ships.
- Types: Altitude and Depth. Range skipped: one measurable cause.
- Altitude: (1) find last week's cause; (2) rank every deploy and dependency change of that week by measured impact; (3) add a performance budget to CI and show from last week's history that it would have failed the guilty build.
- Depth: a pro bisects releases against real-user timings instead of guessing. Raw material: real-user monitoring data, server traces, the deploy log and git history, not the dashboard screenshot. Methods: p75 by release, a before/after waterfall, `git bisect` plus Lighthouse CI or WebPageTest on both builds. Judge: old and new build measured 20+ times each; pass = reverting the suspect on a copy brings p75 back inside baseline noise, fail = it does not.
- Needs: real-user data (missing), deploy log (missing), both builds (missing).
- Then the rewritten prompt in one fenced block, and the one-line offer to run it.

## Pitfalls

- Role play instead of method: the vocabulary changes, the result does not.
- Bigger instead of deeper: new files, features or side quests nobody asked for.
- Grading yourself ("it looks right"). The judge must be something you can run, or someone else.
- Pretending a tool ran or a source was opened. Quote the raw output or write `UNMEASURED`.
- Altitude on creative work, or a top rung with no judge.
- Roaming beyond the folder or files the task names, or leaving scratch scripts beside the user's files.
- Doing the work when you were handed a prompt to improve, or only rewriting when you were handed a task to do.
- Writing a gate line as `PASS=<value>`: text directly after an equals sign is redacted on the way to the reader, so a correct result arrives as `***` and a judge that screens for `***` fails good work. Write `PASS if ...` / `FAIL if ...`, and keep numbers with the criterion instead of behind an equals sign.

## Verification

- The output names the raw material, at least one concrete method or tool per picked type, and ends with an outside judge and a pass/fail criterion.
- Every named source or tool is real, or marked unverified.
- A task to do ends with the judge's raw output, or `UNMEASURED`.

## Sources

Felix Rieseberg, [How to be more ambitious: a tutorial for humans with models](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/), 13 Oct 2026: the method, and the four-question Depth prompt. The Altitude and Range passes and the task-or-prompt split follow [robonuggets/be-ambitious](https://github.com/robonuggets/be-ambitious) (MIT), reworded. The earlier version of this skill was the four-question variant from Attention Heads.

Version history: 2.2.0 (2026-11-12) kit 2.8.4 alignment (`CARD_PATTERNS.md` Depth lines, `related_skills` linked to `plan-ambitious`, `plan-project`, `plan-synth`). 2.1.0 (2026-11-07) stays inside the folder the task names (Rule 7). 2.0.1 (2026-11-07) shows the version in the skills list and in the title. 2.0.0 (2026-11-07) added Altitude and Range, acts on concrete tasks, and never deletes or overwrites without a go-ahead (Rule 6). 1.x was Depth only and always stopped after the rewritten prompt.

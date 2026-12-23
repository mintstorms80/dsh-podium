# Be ambitious (v2.1.0)

Give it a task and it raises the standard, not the size: aim higher (the goal beyond the goal), go deeper (work like the field's best, from the raw material, checked by an outside judge), reach wider (do what other fields' experts actually do).

Method: Felix Rieseberg, [How to be more ambitious: a tutorial for humans with models](https://felixrieseberg.com/how-to-be-more-ambitious-a-tutorial-for-humans-with-models/) (13 Oct 2026).

## What it does

1. Decides whether you handed it a task to do or a prompt to improve.
2. Names the field and the goal beyond the goal, and picks the types that fit: Altitude, Depth, Range.
3. Plans each one and lists the data, tools and access it needs (have / missing).
4. Prompt to improve: gives one rewritten prompt, then stops so you can review it. Task to do: does the work and ends with the outside judge's raw result.
5. Never deletes, overwrites, spends or sends anything without your explicit go-ahead for that exact action.
6. Reads only what the task names; does not roam through other folders or the disk.

## Examples

```text
/be-ambitious Find out why our checkout page got slower last week.
/be-ambitious Fix the failing test in this folder.
/be-ambitious Виж expenses.csv в тази папка: къде губим пари и какво да направим?
```

## Version history

- 2.1.0 (2026-11-07): stays inside the folder the task names, scratch files go to the temp folder.
- 2.0.1 (2026-11-07): the version is now visible in the skills list and in the title.
- 2.0.0 (2026-11-07): adds Altitude and Range, acts on concrete tasks, asks before anything irreversible, lists what it needs.
- 1.x: Depth only (four questions); always stopped after the rewritten prompt.

## Credits

The method and the four-question Depth prompt are Felix Rieseberg's. The Altitude and Range passes and the task-or-prompt split follow [robonuggets/be-ambitious](https://github.com/robonuggets/be-ambitious) (MIT), reworded. The first version of this skill was the small four-question variant from Attention Heads.

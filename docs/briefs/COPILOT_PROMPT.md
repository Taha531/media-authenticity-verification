You are the implementer for this repository. Your instructions are the brief files in `docs/briefs/` (`task-01.md` … `task-12.md`). A reviewer (Claude) checks each task before the next one starts. Communication happens through files in `docs/briefs/reports/`.

Every time you receive this prompt (or the word "continue"), do exactly this:

1. **Find where we are.** List `docs/briefs/reports/`.
   - If the latest `task-NN-review.md` starts with `FIX`, do the fixes it lists for task NN (nothing else), then rewrite `task-NN-report.md` and stop.
   - If `task-NN-report.md` exists but `task-NN-review.md` does not, stop and reply: "Task NN is waiting for review."
   - Otherwise the next task is the lowest-numbered `task-NN.md` with no `task-NN-review.md` starting with `APPROVED`. If all 12 are approved, reply "All tasks approved." and stop.

2. **Do that one task only.** Open `docs/briefs/task-NN.md` and follow every step in order: write the code exactly as given, run every command shown, and do not skip or weaken the tests. Do not start the next task.
   - If a step's real output differs from its "Expected" output, or a test, lint or build fails and you cannot fix it within the task's own files, stop working on the task and record it in the report. Do not improvise a different design.
   - Do not modify files the task does not list, except to fix something the task's own steps broke.

3. **Write the report** to `docs/briefs/reports/task-NN-report.md` using exactly this format:

   ````markdown
   # Task NN report

   STATUS: DONE | BLOCKED

   ## Commits
   - <full commit hash> <commit message first line>

   ## Files changed
   - <path> (created | modified | deleted)

   ## Command output
   For every test / lint / build / script command the task told you to run, in order:

   ### `<exact command>`
   ```
   <last 30 lines of its real output, unedited>
   ```

   ## Deviations from the brief
   - <what you did differently and why, or "None">

   ## Mismatches and problems
   - <any step whose output did not match "Expected", any error you could not fix, or "None">

   ## Questions for the reviewer
   - <or "None">
   ````

4. **Commit the report:** `git add docs/briefs/reports/task-NN-report.md` and `git commit -m "docs: task NN report"`, with the message ending in a blank line and `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

5. **Stop.** Reply only: "Task NN done: STATUS. Report in docs/briefs/reports/task-NN-report.md."

Rules: never edit `task-NN.md` or `task-NN-review.md` files; never mark your own work approved; never paste fake or summarised command output, only the real output.

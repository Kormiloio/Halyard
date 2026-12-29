# Two-week outcome-graph pilot

## Design-partner invite

**Subject** — Would your team try Halyard’s PR outcome report for two weeks?

Hi [name],

When you look back on a week of AI-assisted work, can you tell which sessions contributed to a pull request and which were useful in other ways? We’ve built a local report that connects sessions to branches and GitHub PRs. We’d like one engineering team to tell us where it gets that story right and where it leads you astray.

Would you try Halyard 0.2.15 in one GitHub repository you already use for day-to-day work? We’re asking for a 20-minute kickoff, ordinary work for two weeks, a 15-minute midpoint check, and a 30-minute debrief. One volunteer can coordinate. We’ll help with setup and ask you to spot-check a handful of sessions against PRs you know. During the pilot, please keep the results out of performance reviews and billing decisions.

The ledger stays on your machine. PR lookup uses your own GitHub access. For feedback, counts and anonymized examples are enough. We don’t need source code, prompts, raw logs, or repository access. If there’s a story worth sharing, we’d invite you to co-write it and approve the exact text before publication.

If you’re interested, reply with a possible start week and the AI tool you use most. We can pick a suitable repo together at kickoff.

Thanks,  
[sender]

## Partner setup and schedule

**Kickoff · day 1.** Pick one GitHub repository with ordinary branch-and-PR work expected over the next fortnight. Agree on the start date, participating developers, and who will bring anonymized counts to the debrief. Each participant keeps a local ledger. One volunteer on one machine is enough to start.

1. From the chosen Git checkout, confirm that `git remote -v` points to the intended repo and `gh pr list --state all --limit 3` can read its PRs. If access fails, resolve it with the team’s usual GitHub CLI account before interpreting results.
2. On a fresh install, run `pipx install halyard==0.2.15`, then `halyard --version`. From the repo root run `halyard init --no-interactive` to create a project, then `halyard setup` and select the supported AI tool you’ll use. If the project is already initialized, reuse it. Keep generated ledger files local and out of commits.
3. In the project’s `halyard.toml`, confirm the settings below. If an `[outcomes]` table already exists, edit it in place. Both values shown are the defaults.

   ```toml
   [outcomes]
   enabled = true
   shell_history = false
   ```

4. Complete one ordinary AI-assisted session on a branch with a known PR. Run `halyard doctor --first-capture`, then check that this repo’s `ai-sessions.log` contains the new session. The doctor can find a capture elsewhere, so this local check matters.
5. Run the following from the repo root, replacing `YYYY-MM-DD` with the kickoff date in both commands. Sync looks up PRs and records the results locally. Check its session-to-PR output against the known PR, then find its state in the report. If the session is missing, resolve capture first. If the session appears with a wrong link, keep it as the first pilot finding.

   ```sh
   halyard outcome sync --since YYYY-MM-DD
   halyard outcome report --since YYYY-MM-DD
   ```

**During the fortnight.** Work normally. On two agreed review days, choose consecutive sessions from the local ledger before viewing their Halyard results. Aim for five per review across the team. For each, record what the developer remembers and check the actual branch, PR and current state in GitHub. Include exploration or direct-to-main work if it occurs. Mark uncertain cases as unknown.

**Midpoint · day 7.** Re-run the two commands. Add `--force` to **sync** to revisit previously linked PRs that may have merged or closed. Open `halyard dashboard` and compare its Leverage panel with the CLI report. Use the date-filtered CLI report for pilot counts. Bring one correct example, one surprising or missing result if available, and any setup friction.

**Debrief · day 14.** Repeat the midpoint refresh and record the snapshot date so an open PR can be interpreted later. Share only the agreed counts and redacted examples. For any public write-up, agree on attribution and obtain approval of the final wording. A partner who wants to stop outcome collection can set `enabled = false` under `[outcomes]`. Existing local records remain, and AI session capture is configured separately.

## Evidence and questions for v5.59

Use one row per reviewed session. Keep the lookup from local session or PR identifiers to anonymous row numbers on the partner’s machine.

| Row | Expected branch and PR outcome | Halyard result | Effect on the reader |
| --- | --- | --- | --- |
| Example A | Branch present, PR merged yesterday | Correct PR, still shown as open after refresh | Weekly summary understates shipped work |
| Example B | Investigation finished without a PR | No PR | Accurate link result, but the report alone misses useful work |

| Question for the debrief | Evidence to bring |
| --- | --- |
| **What did we capture or miss?** | Count known AI-assisted work sessions on the review days and how many reached the ledger. For captured pilot sessions, report how many have a branch and how many have a PR link. Give counts with denominators. The original proposal’s reference points are 80% branch coverage and 60% PR coverage. |
| **Can we trust a link when it appears?** | Of reviewed links the partner could verify, how many point to the right PR? Of reviewed sessions independently known to have a PR, how many links were missing? Count wrong links, stale PR states, and unverifiable cases separately. |
| **What does “no PR” mean here?** | Separate genuinely PR-free work from a missed link and from a session still marked “Not synced.” Ask for one example where a merge-based summary gave the wrong impression of the work. |
| **Which surface earns its place?** | Ask the partner to reconstruct one week using the CLI report or Leverage panel. What could they answer faster? What did they still need to look up? Would they open either again unprompted? |
| **What did participation cost?** | Record setup time, manual refreshes, permissions friction, confusing labels, and any fields the partner preferred to keep private. Ask which one change would make continued use worthwhile. |

**Scope decision.** At the debrief, choose one recurring or consequential problem, cite the reviewed rows that demonstrate it, and write a user-visible acceptance criterion. For example, if the same link repeatedly stays “open” after merge, define when a refresh must show the new state. If links are accurate but the report obscures useful PR-free work, scope the reporting change instead. If the sample is too thin or the team finds no consequential problem, record that and leave v5.59 open. The pilot should produce an evidence-backed decision even if it produces no feature.

[Original outcome-graph success criteria](../openspec/changes/archive/2026-05-23-v3.0-outcome-graph/proposal.md) · [Design-partner checklist](../openspec/changes/archive/2026-05-23-v3.0-outcome-graph/tasks.md)

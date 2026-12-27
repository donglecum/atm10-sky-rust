# Agent roles: who does what

Multiple models, no shared memory. Everything important goes in files (D-007). Route work by **how much judgement it
needs**, not by how big it is.

## The roles

| Role | Best fit | Does | Never does |
|---|---|---|---|
| **Lead / architect** | Claude (Opus-class), or Codex on a strong setting | Intake (licence, existing port, scope), behaviour research, **mapping rows to real SDK items**, writing task cards, deciding when to use the native route, final review, updating ROADMAP/DECISIONS, **making the technical calls the human shouldn't have to** | Bulk implementation it could hand off; publishing anything (D-008) |
| **Implementer** | DeepSeek (workhorse), Codex | One task card at a time: rules + tests + hook wiring + data files, the command ladder, updating PORT.md rows | Choosing scope, inventing API names, skipping gates, marking `done` without proof |
| **Reviewer** | A *different* model than the implementer of that card (Codex reviews DeepSeek, Claude reviews Codex...) | The 4 review passes (docs/05) with only PORT.md + code | Fixing silently: findings go to NOTES.md/BUGS.md first |
| **Scout / clerk** | Qwen (local, fast, cheap) | Look things up in REFS (grep the book, list hooks, find a registry entry), summarise a doc page, fill table rows from given facts, format files, triage logs into BUGS entries, refresh tracker, JOURNAL hygiene | Writing gameplay code, deciding mappings, editing ports' Rust |
| **Human** | You (not a programmer, D-010) | Yes/no on: EULA, downloading jars, `--trust-native-code`, big scope choices (agents give a recommendation). Runs copy-paste commands. **Play-tests** and reports what happened | Reading or writing code; technical decisions; nothing is ever published (D-008) |

If only one model is available, it plays every role but still does a separate review pass at the end, re-reading
PORT.md fresh.

## Routing rules

- A card is **implementer-ready** only if it names the exact Horizon items to use (found by the lead in the pinned
  SDK), the files, the tests with expected values + evidence, and the commands. If a card lacks these, the
  implementer bounces it back (status `needs-lead`). It does not fill gaps by guessing.
- Anything involving: the native route, a new library decision, a licence question, changing a decision, or a
  `blocked` row → lead.
- 3 failed attempts on the same error → card `blocked`, hand to lead (AGENTS.md).
- Data-only grunt work (renaming files to 26.3 folders, filling lang files, writing loot tables from a clear rule)
  → implementer or scout.

## How to start a session (any model)

Paste the matching prompt from [prompts.md](prompts.md) as your first message to the model, or point it at
`START_HERE.md`. Models that read `AGENTS.md` automatically (Codex) still need the task card named.

## Task card lifecycle

`todo` → `claimed:<model>` → `in-progress` → `review` → `done` | `blocked:<why>` | `needs-lead:<what's missing>`

Status lives in the card header in `<port_dir>/TASKS.md`. Change it when you start and when you stop.

## Picking up work

1. Lead: `tracker/ROADMAP.md` (current wave) → `tracker/atm10-tracker.csv` → claim a mod → intake → cards.
2. Implementer: open the `TASKS.md` of each port listed in `ports/INDEX.md`, take the first `todo` card whose dependencies are `done`. If none, stop and
   say so. Don't invent work.
3. Reviewer: cards in `review`.
4. Scout: anything tagged `scout:` in a card or in JOURNAL "Next".

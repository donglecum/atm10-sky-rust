# Port: <mod name>

- Original: <name, version, loader, Minecraft version, link>
- Licence: <code licence> / <asset licence> -> <publishable | private only | permission needed>
- Horizon pin: <40-character commit>
- Shape: <content | wasm | native | native route>
- Scope of this version: <one sentence>

<!-- Everything above the "## Behaviour" heading and the table columns follow Horizon's official template
     (REFS/horizon/.claude/skills/port-mod-to-horizon/assets/PORT.md) so check_port.py can read this file.
     Keep the six Behaviour columns exactly as they are. -->

## Workflow checklist

```
- [ ] 1 Intake      licence allows it, nobody ported it already
- [ ] 2 Behaviour   PORT.md lists every behaviour with its evidence
- [ ] 3 Map         each behaviour has a Horizon home; libraries resolved
- [ ] 4 Build       one slice at a time, rules tested without the game
- [ ] 5 Verify      SDK checks pass, independent review done
- [ ] 6 Deliver     differences, credits and compatibility written down
```

## Intake

- ATM10 version: <from tracker atm10_version>; tracker tier/class: <tier>/<class>
- Existing Horizon port: <none | registry id, version, date, source repo, what it covers> → decision: <use as is | extend locally | depend on it | own port, because ...>
- Licence evidence: <jar neoforge.mods.toml says ...; repo tag LICENSE says ...; Modrinth says ...>
- Dependencies (from jar metadata): <libraries and how each is handled; see Libraries table>
- Size: <content | few rules | machines & menus | deep>. First useful version: <...>
- Human sign-off needed? <no | yes: question> → answer: <...> (date)

## Behaviour

Evidence: `observed:` `data:` `docs:` `author:` `vanilla:` `assumed:`.
Status: `todo`, `coded` (written, nothing shows the game calls it), `done` (a test fires its hook, or it was played),
`adapted` (differs from the original, or may), `blocked` (Horizon lacks something), `dropped` (left out on purpose).
Proof: `rule:test_name`, `host:test_name`, `played:BUILD what was seen`. `done` needs `host:` or `played:`;
rows without `played:` are delivered as never seen in the game.

| ID | Behaviour | Evidence | Horizon home | Proof | Status |
|---|---|---|---|---|---|
| B1 | | | | | todo |

## Questions for the human (assumed rows to check in Java)

| Row | Question | How to check (exact steps) | Answer |
|---|---|---|---|

## Libraries

| Library | What this mod uses from it | Decision and reason |
|---|---|---|

## API gaps

| Rows | What is missing | Counterpart in NeoForge or Fabric | Request |
|---|---|---|---|

## Compatibility

Only builds that were checked.

| Build | `check` and `fits` | Tests | Played |
|---|---|---|---|

## Debt

| What | What goes wrong if nobody returns to it |
|---|---|

## Close-out (fill at delivery)

- Seen working in game: ...
- Done by test, never played: ...
- Only coded: ...
- Differs from original: ...
- Built for Horizon: ...
- API gaps worth reporting: ...

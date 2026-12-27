# Task: make an installed mod cheap per tick, without changing what it does

Read `agents/briefs/common.md` first. You get one or more mod ids. Source: `$HOME/hzn/_upstream/<ID>` (or `$HOME/hzn/<ID>` for our own ports), own git repository, original committed. Pin and tool as in common.md.

Why: goal is 500+ FPS and a tick far below 50 ms in a base with thousands of machines. A profile of our test factory (ms per tick, per mod, with the calls that cost most) is in `tracker/perf/`. Raw stacks: `$HOME/horizon/perf-first-floor.folded` (`grep '<crate>::' file | sort -t' ' -k... ` to see your mod's call paths; the last number is samples, 47 samples = 1 ms per tick).

Rules of thumb, most valuable first:
1. Idle costs nothing: a machine without work, a cable without flow, an empty tank returns after one or two comparisons on data it already holds. No host call, no NBT read, no allocation.
2. Never read a recipe table, a registry, a tag or the whole block entity NBT per tick. Build an index once per reload (keyed by input item), keep parsed state in the Part's own cache, invalidate on `tags_updated`/recipe reload (do the rebuild lazily, not inside the hook) and on neighbour or data change.
3. Cache neighbours and capabilities per face; refresh on `neighbor_changed` and at most every 20-40 ticks spread by position as a safety net.
4. Networks (cables, pipes): one graph shared by its members, rebuilt only on change, moved once per tick per network, not once per cable.
5. Entity scans: only when there is something to do; spread over ticks by position; smallest box; prefer entity-kind filters the API offers.
6. Work in the level tick instead of per block when many blocks share it. No locks held across host calls.

Behaviour, numbers, saved data and visible timing stay the same (a machine still takes the same ticks). Where a delay of up to a second becomes possible (noticing a new neighbour without an event), say so. Existing tests keep passing; add tests for the caches' invalidation. Version gets `+hzport<n>` (next free number), changes listed in `HZPORT.md`.

Build with the mod tool (`HZPORT_ALLOW_BROKEN_REFS=1` is allowed for these community packages). Do not install. Final reply as in common.md, plus per mod: what cost time, what you changed, the expected cost now for an idle and for a busy block, and what the lead should check in game.

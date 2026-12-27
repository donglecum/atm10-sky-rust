//! Container item-list sizing that survives save and reload (project BUG-0007 workaround).
//!
//! The engine hands `block_entity_tick` a copy of a container block entity's item list
//! padded to the declared slot count, but writes it back only when the part answers
//! `Changed`. An empty container saves no `Items`, so after every load its real list is
//! empty again and its menu opens over 0 slots (the player's inventory rows shift: the
//! hotbar shows twice). A marker that only says "sized once" is saved too, so it must name
//! the load it was written in: the game time at the first sizing check after the server
//! started. Copy this file into a port as `src/sizing.rs`, call `sizing::new_session()`
//! from `Hooks::server_about_to_start`, and in the container's `block_entity_tick` leave
//! the reply `Changed` when `sizing::needs_write_back(..)` is true.

use mod_api::*;
use std::sync::atomic::{AtomicI64, Ordering};

const UNSET: i64 = i64::MIN;
static SESSION: AtomicI64 = AtomicI64::new(UNSET);

/// Starts a new load: every container is sized again on its next tick.
pub fn new_session() {
    SESSION.store(UNSET, Ordering::Relaxed);
}

fn session(host: &dyn ServerHost) -> i64 {
    let current = SESSION.load(Ordering::Relaxed);
    if current != UNSET {
        return current;
    }
    let time = host
        .level(host.dimension())
        .and_then(|level| level.game_time(host))
        .unwrap_or(0);
    SESSION.store(time, Ordering::Relaxed);
    time
}

/// Whether this tick must write the padded item list back (answer `Changed`). Marks the
/// entity's NBT under `key` for this load.
pub fn needs_write_back(host: &dyn ServerHost, nbt: &mut Compound, key: &str) -> bool {
    let session = session(host);
    if matches!(nbt.get(&key.into()), Some(Tag::Long(value)) if *value == session) {
        return false;
    }
    nbt.insert(key.into(), Tag::Long(session));
    true
}

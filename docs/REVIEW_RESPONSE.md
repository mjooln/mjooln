# Response to REVEIW.md

## New functionality — AtomFolder name independent of folder name

Agree, and it's a smaller change than it looks: `AtomFolder` already separates
identity (`atom.way`) from location (the folder's path) — that's the whole
point of the central registry. Today the way is just forced to equal
`folder.name` (`self._get_atom()` does `Atom(self.name)`, and
`AtomFolder.make()` validates `Atom.is_way(folder.name)`). Decoupling the two
means:

- `AtomFolder.make(folder, name=None)` — `name` defaults to `folder.name`,
  validated with `Atom.is_way(name)` instead of `folder.name` (so hidden
  folders like `.my_data`, or any folder name that isn't itself a valid way,
  become usable — which is exactly the "tagging hidden folders" use case
  called out in the review).
- `_get_atom()` currently treats a mismatch between `atom.way` and
  `self.name` as a stale/corrupt registry entry (`_read_local_atom` warns
  and discards it). That check needs to go once way and folder name are
  allowed to diverge on purpose — the local registry file itself becomes
  the source of truth for the name, not `self.name`.
- The central registry is keyed on the same name (`_central_registry(name)`,
  called with `self.name` throughout `_get_atom`/`unmake`/`empty`). Once the
  name is independent, every one of those call sites needs to use the
  *resolved* name (from the local registry / the atom's `way`) rather than
  recomputing it from the path. `AtomFolder.get(name)` and `.search()` need
  no changes — they already resolve by arbitrary name via the registry.
- Add an `atom_folder.name` (or reuse `atom.way`) as the public accessor,
  distinct from the inherited `Folder.name` (path basename), so callers can
  tell the two apart.

No objection to deferring the stricter naming rule to a future `AtomStore`
policy layer — `AtomFolder` staying permissive (any folder, any name) matches
principle #7/#8 (atom *files* have a grammar; atom *folders* are closer to
"any folder with an identity").

## For discussion — Atom keyword arguments

The type/regex-dispatch constructor (`Atom("sensor", "AB12")`, order-
independent) and keyword arguments aren't mutually exclusive — kwargs
(`Atom(way=..., space=...)`) could be layered on top: pre-fill `way`/`time`/
`space` from kwargs before the positional loop, and let the existing
`_assign()` duplicate check catch a positional arg colliding with a keyword
one. That's additive and wouldn't touch the documented "order doesn't matter"
positional behavior, so it's not the risk the review implies — it can be
added later, on demand, without a redesign.

The more interesting point is the second half of the discussion: if `time`
grows specialized behavior later, it likely lives on a subclass, same as any
other specialization here. Worth noting `_coerce_way`/`_coerce_space` already
exist as override hooks for exactly this (wrap in a richer type, add
validation), but there's no equivalent `_coerce_time` — parsing is spread
across `_time_from_str`/`_time_from_datetime`/`_time_from_epoch`. Adding a
`_coerce_time` hook (called after any of the three, mirroring the other two)
would give a consistent extension point for a future subclass without
requiring three method overrides in lockstep. Low cost, no rush — only worth
doing when an actual specialized-time subclass shows up, per the review's own
conclusion.

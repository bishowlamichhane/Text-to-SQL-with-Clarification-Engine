# 0006. A small model plays the user, a rule checks it (D6)

- **Status:** Accepted, pending Bishow's confirmation in his own words
- **Date:** 2026-12-22
- **Decided by:** the project session (delegated, see 0005)

## Context

To score the engine, someone has to answer its questions, the same way every time.

## Options considered

1. **Rule:** pick the option whose result equals gold. Free and exact, but it never misreads a confusing label, so it
   flatters the engine.
2. **Model:** a small model knows what the user meant in words and sees only the option labels. Closer to a person,
   but it makes mistakes of its own.

## Decision

Both. Claude Haiku 5.5 picks (it never sees SQL or results), and the rule measures how often it is right. If it picks
"none of these", it types what it meant, which costs the engine another model call and is counted in its cost.

Each ambiguous question is scored once **for every reading**, not only for one "intended" reading, and we report both
views.

## Trade-offs accepted

A simulated user is more patient and more literal than a real one. On dev it agreed with the rule in 45 of 48 cases;
in the other 3 it rejected a correct option and typed instead.

## We'll know this was wrong if…

Agreement with the rule falls below 90%, or real users pick differently from it.

# 0008. Showcase: a public replay page plus a local live command (D8)

- **Status:** Accepted, pending Bishow's confirmation in his own words
- **Date:** 2026-12-22
- **Decided by:** the project session (delegated, see 0005)

## Options considered

1. **Hosted live app:** the most impressive, but it needs a hosted Postgres, a key on a server, a spend cap and rate
   limits before it is safe to post publicly.
2. **Replay page:** a static page that plays back real eval runs, with a with/without switch. Free, nothing to abuse,
   always up. Visitors can't type their own question.
3. **An .exe:** ruled out by the mentor (unknown executables, SmartScreen).

## Decision

Option 2 on GitHub Pages, labelled as a replay, plus `python -m t2s.ask` for live questions on your own machine. A
hosted live app can come after the post.

## Trade-offs accepted

A visitor can't test their own question without cloning the repo.

## We'll know this was wrong if…

People ask for a live version more than anything else.

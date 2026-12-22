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

**Redesign, same day.** Bishow asked for a light page that tells the story in one scroll, that a shop owner understands,
with the SQL visible. So the list of questions with a switch became five steps: one question with two right answers, both
versions of the engine on it, when it asks, the test, what it costs and misses.

The first try opened with the revenue question, a slogan and a receipt. Bishow turned it down: "freight" is a trade word,
the layout looked generated, and the difference between the versions wasn't clear. The second try opened with the average
delivery time, 12.56 or 9.33 days. Bishow turned that down too: a visitor sees a slow shop before they see two answers.

The page now opens with "How many products did we sell in 2017?": 50,864 items, or 17,273 different products. It is drawn as
nine things sold and three products, because each product sold about three times. The two versions are stacked, each with
its result and a verdict: what you meant, or not and by how much. A colour always stands for one answer: in the drawing, the
button, the number and the part of the SQL that differs. Green and coral only ever mean "what you meant" and "not what you
meant". Bishow also asked for no dollar amounts, so the page and README give the running cost as a ratio (1.7 times). The
amounts stay in `SHOWCASE.md` and the result files.

## Trade-offs accepted

A visitor can't test their own question without cloning the repo.

## We'll know this was wrong if…

People ask for a live version more than anything else.

"""Lay out a recorded query for reading: line breaks, light keyword colour, and a mark on the part that differs.

Only whitespace changes. The words of the query stay exactly as the model wrote them.
"""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

from sqlglot.dialects.postgres import Postgres
from sqlglot.tokens import Token

NEW_LINE = {"FROM", "WHERE", "GROUP BY", "ORDER BY", "HAVING", "LIMIT", "UNION", "UNION ALL", "SELECT", "JOIN", "AND"}
JOIN_WORDS = {"LEFT", "RIGHT", "FULL", "INNER", "CROSS", "OUTER"}
KEYWORDS = (
    NEW_LINE
    | JOIN_WORDS
    | {"AS", "ON", "OR", "NOT", "IN", "IS", "NULL", "BETWEEN", "DISTINCT", "WITH", "USING", "EXISTS"}
    | {"CASE", "WHEN", "THEN", "ELSE", "END", "LIKE", "ILIKE", "FILTER", "WITHIN GROUP"}
    | {"DESC", "ASC", "INTERVAL", "TIMESTAMP", "DATE"}
)

Segment = tuple[str, str]  # text, and its classes: "k" keyword, "s" string, "m" the part that differs


@dataclass(frozen=True)
class Word:
    before: str  # whitespace in front of it, as displayed
    text: str
    kind: str


def _source(sql: str, token: Token) -> str:
    return sql[token.start : token.end + 1]


def words(sql: str) -> list[Word]:
    """Split a query into words, with a line break before each clause. `o.order_id` is one word."""
    tokens = Postgres().tokenize(sql)
    names = [re.sub(r"\s+", " ", _source(sql, t)).upper() for t in tokens]
    out: list[Word] = []
    scopes: list[str] = []  # what each open bracket is: a subquery, or anything else (stays on one line)
    after_between = False
    end = 0
    for i, token in enumerate(tokens):
        gap, name = sql[end : token.start], names[i]
        text = _source(sql, token)
        end = token.end + 1
        if name == ")" or (name == "END" and scopes):
            scopes.pop()
        clause = name in NEW_LINE or (name in JOIN_WORDS and names[i - 1] not in JOIN_WORDS)
        joined_already = name == "JOIN" and names[i - 1] in JOIN_WORDS
        range_end = name == "AND" and after_between
        if name in {"BETWEEN", "AND"}:
            after_between = name == "BETWEEN"
        in_query = all(s == "query" for s in scopes)
        if i and clause and in_query and not joined_already and not range_end:
            deeper = name in {"AND", "JOIN"} | JOIN_WORDS
            gap = "\n" + "  " * (len(scopes) + deeper)
        elif gap:
            gap = " "
        if name == "(":
            scopes.append("query" if i + 1 < len(tokens) and names[i + 1] in {"SELECT", "WITH"} else "other")
        elif name == "CASE":
            scopes.append("other")
        kind = "k" if name in KEYWORDS else "s" if text.startswith("'") else ""
        if not gap and out and (text == "." or out[-1].text.endswith(".")):
            out[-1] = Word(out[-1].before, out[-1].text + text, "")
        else:
            out.append(Word(gap, text, kind))
    return out


def _compared(query: list[Word]) -> list[str]:
    """What counts as a difference. The name given to a result column (`AS revenue`) doesn't."""
    texts = [w.text.lower() for w in query]
    return ["name" if i and texts[i - 1] == "as" else text for i, text in enumerate(texts)]


def _differs(mine: list[Word], other: list[Word]) -> set[int]:
    match = SequenceMatcher(None, _compared(mine), _compared(other), autojunk=False)
    same = {i for block in match.get_matching_blocks() for i in range(block.a, block.a + block.size)}
    return set(range(len(mine))) - same


def segments(sql: str | None, others: list[str]) -> list[Segment] | None:
    """The query as (text, classes) pairs. Words that some other query doesn't share are marked "m"."""
    if sql is None:
        return None
    mine = words(sql)
    marked = set().union(*(_differs(mine, words(o)) for o in others)) if others else set()
    out: list[Segment] = []
    for i, word in enumerate(mine):
        mark = "m" if i in marked else ""
        # A gap between two marked words on one line is marked too, so the highlight has no holes.
        gap_class = "m" if mark and i - 1 in marked and "\n" not in word.before else ""
        for text, classes in ((word.before, gap_class), (word.text, word.kind + mark)):
            if text and out and out[-1][1] == classes:
                out[-1] = (out[-1][0] + text, classes)
            elif text:
                out.append((text, classes))
    return out

"""Print what the project has spent on the API so far:  uv run python -m t2s.spend"""

from collections import defaultdict

from t2s.config import Settings
from t2s.llm import read_ledger


def main() -> None:
    settings = Settings()  # type: ignore[call-arg]
    rows = read_ledger(settings.cache_dir / "ledger.jsonl")
    groups: dict[tuple[str, str], list[float]] = defaultdict(list)
    for row in rows:
        groups[(row["purpose"], row["model"])].append(row["cost_usd"])
    for (purpose, model), costs in sorted(groups.items()):
        print(f"{purpose:<16} {model:<20} {len(costs):>5} calls  ${sum(costs):.4f}")
    total = sum(row["cost_usd"] for row in rows)
    print(f"Total ${total:.4f} of the ${settings.t2s_budget_usd:.2f} cap (T2S_BUDGET_USD in .env)")


if __name__ == "__main__":
    main()

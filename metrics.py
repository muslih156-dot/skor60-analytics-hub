from typing import Any, Dict, List


def compute_break_even_wr(odds: float) -> float:
    if not odds or odds <= 1.0:
        return 0.0
    return (1.0 / float(odds)) * 100.0


def compute_max_drawdown(pnls: List[int]) -> int:
    running = 0
    peak = 0
    max_dd = 0
    for val in pnls:
        running += int(val)
        if running > peak:
            peak = running
        dd = peak - running
        if dd > max_dd:
            max_dd = dd
    return max_dd


def summarize_segment(records: List[Dict[str, Any]], default_stake: int = 50000, min_sample: int = 30) -> Dict[str, Any]:
    total = len(records)
    wins = sum(1 for r in records if str(r.get("result", "")).upper() == "WIN")
    losses = sum(1 for r in records if str(r.get("result", "")).upper() == "LOSE")
    pending = sum(1 for r in records if str(r.get("result", "")).upper() == "PENDING")
    voids = sum(1 for r in records if str(r.get("result", "")).upper() == "VOID")

    settled_records = [r for r in records if str(r.get("result", "")).upper() in ("WIN", "LOSE")]
    settled_count = len(settled_records)
    win_rate = (wins / settled_count * 100.0) if settled_count > 0 else 0.0

    pnls = [int(r.get("profit_idr") or 0) for r in settled_records]
    net_profit = sum(pnls)
    total_stake = settled_count * int(default_stake)
    roi = (net_profit / total_stake * 100.0) if total_stake > 0 else 0.0
    max_dd = compute_max_drawdown(pnls)

    avg_odds = (
        sum(float(r.get("odds") or 1.80) for r in settled_records) / settled_count
        if settled_count > 0
        else 1.80
    )
    break_even_wr = compute_break_even_wr(avg_odds)

    return {
        "total": total,
        "settled": settled_count,
        "wins": wins,
        "losses": losses,
        "pending": pending,
        "voids": voids,
        "win_rate": win_rate,
        "break_even_wr": break_even_wr,
        "net_profit": net_profit,
        "total_stake": total_stake,
        "roi": roi,
        "max_drawdown": max_dd,
        "sample_reliable": settled_count >= int(min_sample),
    }

from __future__ import annotations

import marimo

__generated_with = "0.19.5"
app = marimo.App(width="medium")


@app.cell
def _():
    import math

    import marimo as mo
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt

    from utils.plotting import fig_to_image, setup_matplotlib

    setup_matplotlib(__file__)
    return fig_to_image, math, mo, mpatches, plt


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    # Tournament Bracket Analysis

    Mapping out **single-elimination with consolation bracket** for `n` players, matching
    `EliminationTournament` and `bracketTree.ts`.

    **Glossary:**
    - **WB** = Winner Bracket (the main single-elimination bracket)
    - **CB** = Consolation Bracket (second-chance bracket starting with WB round-1 losers)
    - **Semi-final** = the round just before the WB final (`R_{k-1}`)
    - **Bye** = automatic advance when a slot has no opponent

    **Model & Assumptions:**
    - **WB size**: `B = next_power_of_2(n)` with `k = log2(B)` rounds (`R1..Rk`).
    - **Standard seeding** (`seedOrder` in `bracketTree.ts`): top seeds receive first-round byes so stronger seeds meet later in the bracket.
    - **Deterministic tracing**: the lower seed number (`S1 < S2`, i.e. stronger seed) always wins.
    - **CB timing**: CB needs WB R1 losers, so CB starts at **R2**. When `n >= 10` (`B >= 16`) leaves `< 2` CB advancers before the semi-finals, `EliminationTournament` also feeds deeper non-SF WB losers into CB.
    """)
    return


@app.cell
def _(math):
    def next_power_of_2(n: int) -> int:
        p = 1
        while p < n:
            p *= 2
        return p

    def seed_order(size: int) -> list[int]:
        """Standard single-elimination 0-based seed order matching bracketTree.ts."""
        slots = [0]
        while len(slots) < size:
            mirror = len(slots) * 2 - 1
            slots = [x for s in slots for x in (s, mirror - s)]
        return slots

    def simulate_tournament(n: int) -> dict:
        """Simulate a tournament with n players using standard seeding (stronger seed wins)."""
        bracket_size = next_power_of_2(n)
        total_rounds = int(math.log2(bracket_size))
        r1_slots = [s + 1 if s < n else None for s in seed_order(bracket_size)]

        wb_matches: list[tuple[int, int, int]] = []
        wb_losers_by_round: dict[int, list[int]] = {1: []}
        positions: dict[int, list[int | None]] = {1: [None] * (bracket_size // 2)}
        r1_byes = 0

        for pos in range(bracket_size // 2):
            s1, s2 = r1_slots[2 * pos], r1_slots[2 * pos + 1]
            if s1 is not None and s2 is not None:
                winner, loser = min(s1, s2), max(s1, s2)
                wb_matches.append((1, winner, loser))
                wb_losers_by_round[1].append(loser)
                positions[1][pos] = winner
            elif s1 is not None or s2 is not None:
                r1_byes += 1
                positions[1][pos] = s1 if s1 is not None else s2

        for r in range(2, total_rounds + 1):
            n_pos = bracket_size // (2 ** r)
            positions[r] = [None] * n_pos
            wb_losers_by_round[r] = []
            for pos in range(n_pos):
                a, b = positions[r - 1][2 * pos], positions[r - 1][2 * pos + 1]
                if a is not None and b is not None:
                    winner, loser = min(a, b), max(a, b)
                    wb_matches.append((r, winner, loser))
                    wb_losers_by_round[r].append(loser)
                    positions[r][pos] = winner
                elif a is not None or b is not None:
                    positions[r][pos] = a if a is not None else b

        wb_final_winner = positions[total_rounds][0]
        wb_final_loser = wb_losers_by_round[total_rounds][0] if total_rounds >= 1 and wb_losers_by_round[total_rounds] else None
        wb_sf_losers = wb_losers_by_round[total_rounds - 1] if total_rounds >= 2 else []

        # Consolation Bracket: starts from WB R1 losers, carries odd advancers via bye each round
        r1_losers = wb_losers_by_round[1]
        cb_matches: list[tuple[int, int, int]] = []
        cb_byes_by_round: dict[int, list[int]] = {}
        advancers = r1_losers[:]
        cb_round = 1
        while len(advancers) >= 2:
            round_winners: list[int] = []
            for i in range(len(advancers) // 2):
                a, b = advancers[2 * i], advancers[2 * i + 1]
                winner = min(a, b)
                cb_matches.append((cb_round, winner, max(a, b)))
                round_winners.append(winner)
            unpaired = [advancers[-1]] if len(advancers) % 2 == 1 else []
            if unpaired:
                cb_byes_by_round[cb_round] = unpaired
            advancers = round_winners + unpaired
            cb_round += 1

        cb_final_winner = advancers[0] if len(r1_losers) >= 2 and advancers else None

        return {
            "n": n,
            "bracket_size": bracket_size,
            "wb_rounds": total_rounds,
            "r1_slots": r1_slots,
            "r1_matches_count": len(r1_losers),
            "r1_byes_count": r1_byes,
            "wb_matches": wb_matches,
            "cb_matches": cb_matches,
            "cb_byes_by_round": cb_byes_by_round,
            "wb_final_winner": wb_final_winner,
            "wb_final_loser": wb_final_loser,
            "cb_final_winner": cb_final_winner,
            "wb_sf_losers": wb_sf_losers,
            "r1_losers": r1_losers,
            "positions": positions,
        }

    def classify_case(sim: dict) -> tuple[str, str]:
        """Classify the 3rd-place / CB structure for a simulated tournament."""
        n = sim["n"]
        bs = sim["bracket_size"]
        if n <= 2:
            return "TRIVIAL", f"n={n}, no 3rd-place match"
        if n == 3:
            return "A", "Round 1 = semi-final, 1 R1 loser (no CB match; R1 loser = 3rd)"
        if bs == 4:
            return "B", "Round 1 = semi-final, 2 R1 losers play CB (CB winner = 3rd)"
        if len(sim["r1_losers"]) < 2:
            return "C", "2 WB semi-final losers play 3rd-place match; < 2 R1 losers (no CB)"
        return "D", "2 WB semi-final losers play 3rd-place match; CB winner = 5th"

    return classify_case, next_power_of_2, seed_order, simulate_tournament


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Tournament Configurations (`n = 3..8`)

    Each diagram shows the **Winner Bracket (WB)** on the left and **Consolation Bracket (CB)** on the right.
    Byes are given to top seeds (`S1`, `S2`, ...) in round 1.
    """)
    return


@app.cell
def _(classify_case, fig_to_image, mpatches, next_power_of_2, plt, simulate_tournament):
    def _draw_match_box(ax, x, y, s1, s2, box_w=0.7, box_h=0.35, is_bye=False):
        color = "#e8f5e9" if not is_bye else "#fff3e0"
        box = mpatches.FancyBboxPatch(
            (x - box_w / 2, y - box_h),
            box_w,
            box_h * 2,
            boxstyle="round,pad=0.05",
            facecolor=color,
            edgecolor="#333",
        )
        ax.add_patch(box)
        if is_bye:
            ax.text(x, y, f"S{s1} bye", ha="center", va="center", fontsize=9, style="italic")
        else:
            ax.text(x, y - box_h / 2, f"S{s1} W", ha="center", va="center", fontsize=9, fontweight="bold", color="#2e7d32")
            ax.text(x, y + box_h / 2, f"S{s2} L", ha="center", va="center", fontsize=9, color="#c62828")

    def _draw_wb(ax, sim, box_w=0.7):
        bs = sim["bracket_size"]
        total_rounds = sim["wb_rounds"]
        positions = sim["positions"]
        r1_slots = sim["r1_slots"]

        ax.set_title("Winner Bracket (WB)", fontsize=12)
        ax.set_xlim(-0.5, total_rounds + 0.5)
        ax.set_ylim(-0.5, bs // 2 + 0.5)
        ax.set_xticks(range(1, total_rounds + 1))
        ax.set_xticklabels([f"R{rr}" for rr in range(1, total_rounds + 1)])
        ax.set_yticks([])
        ax.invert_yaxis()

        wb_pos = {}
        for rr in range(1, total_rounds + 1):
            n_slots = bs // (2 ** rr)
            spacing = (bs // 2) / n_slots
            for pos in range(n_slots):
                y = spacing * (pos + 0.5)
                if rr == 1:
                    a, b = r1_slots[2 * pos], r1_slots[2 * pos + 1]
                else:
                    a = positions[rr - 1][2 * pos]
                    b = positions[rr - 1][2 * pos + 1]
                if a is not None and b is not None:
                    _draw_match_box(ax, rr, y, min(a, b), max(a, b), box_w=box_w)
                    wb_pos[(rr, pos)] = (rr, y)
                elif a is not None or b is not None:
                    _draw_match_box(ax, rr, y, a if a is not None else b, None, box_w=box_w, is_bye=True)
                    wb_pos[(rr, pos)] = (rr, y)

        for rr in range(2, total_rounds + 1):
            for pos in range(bs // (2 ** rr)):
                target = wb_pos.get((rr, pos))
                for sk in [(rr - 1, 2 * pos), (rr - 1, 2 * pos + 1)]:
                    src = wb_pos.get(sk)
                    if target and src:
                        ax.plot([src[0] + box_w / 2, target[0] - box_w / 2], [src[1], target[1]], color="#666", linewidth=1, zorder=0)
        ax.set_aspect("auto")

    def _draw_cb(ax, sim, box_w=0.7):
        cb_matches = sim["cb_matches"]
        cb_byes_by_round = sim["cb_byes_by_round"]
        r1_losers = sim["r1_losers"]

        ax.set_title("Consolation Bracket (CB)", fontsize=12)
        if not cb_matches:
            ax.text(0.5, 0.5, "No consolation\n(< 2 first-round losers)", ha="center", va="center", transform=ax.transAxes, fontsize=11, color="#999")
            ax.set_xticks([])
            ax.set_yticks([])
            return

        max_cb_round = max(m[0] for m in cb_matches)
        cb_bs = next_power_of_2(len(r1_losers))
        ax.set_xlim(0.5, max_cb_round + 1.5)
        ax.set_ylim(-0.5, max(cb_bs // 2, 1) + 0.5)
        ax.set_xticks(range(2, max_cb_round + 2))
        ax.set_xticklabels([f"R{rr}" for rr in range(2, max_cb_round + 2)])
        ax.set_yticks([])
        ax.invert_yaxis()

        cb_pos = {}
        slots_per_round: dict[int, int] = {}
        for rr in range(1, max_cb_round + 1):
            rm = [m for m in cb_matches if m[0] == rr]
            byes = cb_byes_by_round.get(rr, [])
            total_slots = len(rm) + len(byes)
            slots_per_round[rr] = total_slots
            x = rr + 1
            sp = max(cb_bs // 2, 1) / max(total_slots, 1)
            slot = 0
            for _, t1, t2 in rm:
                y = sp * (slot + 0.5)
                _draw_match_box(ax, x, y, t1, t2, box_w=box_w)
                cb_pos[(rr, slot)] = (x, y)
                slot += 1
            for bye_s in byes:
                y = sp * (slot + 0.5)
                _draw_match_box(ax, x, y, bye_s, None, box_w=box_w, is_bye=True)
                cb_pos[(rr, slot)] = (x, y)
                slot += 1

        for rr in range(2, max_cb_round + 1):
            for idx in range(slots_per_round[rr]):
                target = cb_pos.get((rr, idx))
                for sk in [(rr - 1, 2 * idx), (rr - 1, 2 * idx + 1)]:
                    if sk[1] < slots_per_round[rr - 1]:
                        src = cb_pos.get(sk)
                        if target and src:
                            ax.plot([src[0] + box_w / 2, target[0] - box_w / 2], [src[1], target[1]], color="#666", linewidth=1, zorder=0)
        ax.set_aspect("auto")

    def draw_bracket(n: int):
        """Draw winner + consolation bracket for n players, return PNG bytes."""
        sim = simulate_tournament(n)
        _, case_desc = classify_case(sim)
        bs = sim["bracket_size"]

        fig, axes = plt.subplots(
            1,
            2,
            figsize=(14, max(3, bs * 0.6)),
            gridspec_kw={"width_ratios": [3, 2]},
        )
        fig.suptitle(f"n = {n} (bracket = {bs}) — {case_desc}", fontsize=13, fontstyle="italic")
        _draw_wb(axes[0], sim)
        _draw_cb(axes[1], sim)
        plt.tight_layout()
        plt.subplots_adjust(bottom=0.08)
        return fig_to_image(fig)

    return (draw_bracket,)


@app.cell
def _(draw_bracket, mo):
    _descriptions = {
        3: "**n=3 (Case A):** Bracket = 4. `S1` gets a bye to the final; `S2` vs `S3` in R1. Only 1 R1 loser (`S3`), so no CB match is played and `S3` is 3rd.",
        4: "**n=4 (Case B):** Bracket = 4. Round 1 *is* the semi-final (2 matches). The 2 R1 losers play the CB match in R2 for 3rd place.",
        5: "**n=5 (Case C):** Bracket = 8. Top 3 seeds (`S1..S3`) get byes; only 1 R1 match (`S4` vs `S5`). Both SF slots have real matches (2 SF losers play for 3rd in R3). Only 1 R1 loser, so no CB match.",
        6: "**n=6 (Case D):** Bracket = 8. Top 2 seeds (`S1, S2`) get byes; 2 R1 matches feed 2 players into CB. Both SF slots have real matches (2 SF losers play for 3rd in R3).",
        7: "**n=7 (Case D):** Bracket = 8. `S1` gets a bye; 3 R1 matches produce 3 CB entrants (1 CB R1 match + 1 CB R1 bye). Both SF slots have real matches (2 SF losers play for 3rd in R3).",
        8: "**n=8 (Case D):** Full bracket of 8. 4 R1 matches feed 4 players into CB (2 CB rounds). 2 SF losers play for 3rd in R3; CB winner is 5th.",
    }
    mo.vstack([
        item
        for n, desc in _descriptions.items()
        for item in (mo.image(draw_bracket(n)), mo.md(desc))
    ])
    return


@app.cell(hide_code=True)
def _(mo):
    mo.md(r"""
    ## Extending to `n = 3..32`

    Let's check round counts, R1 losers, CB structure, and 3rd-place rules across `n = 3..32`.
    """)
    return


@app.cell
def _(classify_case, mo, simulate_tournament):
    _rows = [
        "| n | BS | WB rounds | R1 M | R1 Byes | R1 Losers | CB rounds | CB plays in | Fits before Final? | Semi-final losers | Case | 3rd-place match |",
        "|---|----|-----------|------|---------|-----------|-----------|-------------|--------------------|-------------------|------|-----------------|",
    ]
    for _n in range(3, 33):
        _s = simulate_tournament(_n)
        _bs = _s["bracket_size"]
        _k = _s["wb_rounds"]
        _cb_rounds = max((m[0] for m in _s["cb_matches"]), default=0)
        _cb_range = f"R2..R{_cb_rounds + 1}" if _cb_rounds > 0 else "N/A"
        _fits = "yes" if _cb_rounds <= _k - 1 else "NO"
        _sf = len(_s["wb_sf_losers"])
        _case, _ = classify_case(_s)
        if _n == 3:
            _third = "R1 loser (no match)"
        elif _bs == 4:
            _third = "CB winner (R2)"
        else:
            _third = f"2 SF losers in R{_k}"
        _rows.append(
            f"| {_n} | {_bs} | {_k} | {_s['r1_matches_count']} | {_s['r1_byes_count']} | "
            f"{len(_s['r1_losers'])} | {_cb_rounds} | {_cb_range} | {_fits} | {_sf} | **{_case}** | {_third} |"
        )
    mo.md("\n".join(_rows))
    return


@app.cell
def _(fig_to_image, mpatches, plt, simulate_tournament):
    def draw_case_diagram(n: int):
        """Draw the 3rd-place / podium flow for n >= 5 (2 WB semi-final losers)."""
        sim = simulate_tournament(n)
        sf = sim["wb_sf_losers"]
        cb = sim["cb_final_winner"]

        fig, ax = plt.subplots(figsize=(7.5, 2.8))
        box_blue = dict(boxstyle="round,pad=0.2", facecolor="#e3f2fd", edgecolor="#1565c0")
        box_gold = dict(boxstyle="round,pad=0.2", facecolor="#fff8e1", edgecolor="#f57f17")
        box_gray = dict(boxstyle="round,pad=0.2", facecolor="#f5f5f5", edgecolor="#666")

        ax.set_xlim(0, 10)
        ax.set_ylim(0.3, 4.2)
        ax.set_xticks([])
        ax.set_yticks([])

        ax.text(1.5, 3.4, "WB Final", fontsize=8, ha="center", color="#666")
        ax.text(1.5, 3.0, f"S{sim['wb_final_winner']} (1st)", fontsize=10, ha="center", fontweight="bold", bbox=dict(boxstyle="round,pad=0.2", facecolor="#c8e6c9", edgecolor="#2e7d32"))
        ax.text(1.5, 2.3, f"S{sim['wb_final_loser']} (2nd)", fontsize=10, ha="center", bbox=dict(boxstyle="round,pad=0.2", facecolor="#ffcdd2", edgecolor="#c62828"))

        if len(sf) == 2:
            ax.text(3.4, 3.4, "WB Semi-final Losers", fontsize=8, ha="center", color="#666")
            ax.text(3.4, 3.0, f"S{sf[0]}", fontsize=10, ha="center", bbox=box_blue)
            ax.text(3.4, 2.3, f"S{sf[1]}", fontsize=10, ha="center", bbox=box_blue)
            ax.annotate("", xy=(5.5, 2.65), xytext=(4.1, 3.0), arrowprops=dict(arrowstyle="->", color="#666", lw=1))
            ax.annotate("", xy=(5.5, 2.65), xytext=(4.1, 2.3), arrowprops=dict(arrowstyle="->", color="#666", lw=1))
            ax.text(6.1, 2.65, "3rd place\nmatch", fontsize=8, ha="center", bbox=box_gold)
            ax.annotate("", xy=(8, 3.0), xytext=(6.9, 2.8), arrowprops=dict(arrowstyle="->", color="#2e7d32", lw=1.5))
            ax.annotate("", xy=(8, 2.1), xytext=(6.9, 2.5), arrowprops=dict(arrowstyle="->", color="#c62828", lw=1.5))
            ax.text(8.8, 3.0, "= 3rd", fontsize=9, ha="center", color="#2e7d32", fontweight="bold")
            ax.text(8.8, 2.1, "= 4th", fontsize=9, ha="center", color="#c62828")
            if cb is not None:
                ax.text(6.1, 1.1, "CB Winner", fontsize=8, ha="center", color="#666")
                ax.text(6.1, 0.7, f"S{cb}", fontsize=10, ha="center", bbox=box_gray)
                ax.text(8.8, 0.7, "= 5th", fontsize=9, ha="center", color="#999")

        for spine in ax.spines.values():
            spine.set_visible(False)
        plt.tight_layout()
        return fig_to_image(fig)

    return (draw_case_diagram,)


@app.cell
def _(draw_case_diagram, mo):
    mo.vstack([
        mo.md(r"""
        ### Standings & 3rd-Place Pattern

        With standard `seedOrder` seeding:
        - **Round-1 losers** = `n - B/2` (for `n >= 2`). Byes always go to the top seeds `S1..(B - n)`.
        - **For `n = 3` (`B = 4`)**: only 1 R1 match is played, so there is 1 R1 loser and no CB match; that loser is 3rd.
        - **For `n = 4` (`B = 4`)**: R1 *is* the semi-final (2 matches). The 2 R1 losers play the CB final in R2 for 3rd place.
        - **For all `n >= 5` (`B >= 8`)**: every semi-final slot in `R_{k-1}` has a real match, so there are **always 2 WB semi-final losers**.
          They play a dedicated **3rd-place match** in `R_k` alongside the WB final (winner = 3rd, loser = 4th), while the CB winner finishes 5th (when `r1_losers >= 2`).
          No extra round beyond `R_k` is ever required, and `CB` always finishes by `R_k` (`cb_rounds <= k - 1`).
        """),
        mo.image(draw_case_diagram(8)),
    ])
    return


if __name__ == "__main__":
    app.run()

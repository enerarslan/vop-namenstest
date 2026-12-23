"""Print the complete audit table and draw the primary comparison."""

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from rules import CLOSE, MATCH, NO, distance
from study import GROUPS, N, SCENARIOS, errors, interval, load_names, neighbours, new_collisions, simulate

INK, MUTED, GRID = "#142f42", "#4b6471", "#dce4e6"
RULES = [("Examples", "Nur die Beispiele", MUTED), ("EPC", "EPC v1.0", "#006e64"),
         ("+ue", "+ ue", "#a44821")]


def plot(counts):
    fig = plt.figure(figsize=(11.4, 6.35), dpi=160, facecolor="#fcfcfa")
    fig.text(.035, .92, "„ue“ hilft bei Müller und verwechselt Bauer mit Baur", fontsize=21,
             weight="bold", color=INK)
    fig.text(.035, .86, "Links nur umgeschriebene Namen (ä → ae, ö → oe, ü → ue)   ·   Rechts ähnliche Namen",
             fontsize=13, color=MUTED)

    for x, width, scenario, title, caption, ticks in [
        (.268, .278, "expanded", "Fehlalarm", "Gleiche Person, andere Schreibweise", [0, 25, 50, 75, 100]),
        (.655, .243, "neighbour", "Falsche Annahme", "Andere Person, ein Zeichen Abstand", [0, 1, 2, 3, 4, 5, 6]),
    ]:
        fig.text(x, .765, f"{title}  ·  0–{ticks[-1]} %", color=INK, fontsize=15, weight="bold")
        fig.text(x, .716, caption, color=MUTED, fontsize=10.6)
        ax = fig.add_axes([x, .16, width, .50], facecolor="none")
        ax.set(xlim=(0, ticks[-1]), ylim=(9.95, -.65), xticks=ticks, yticks=[])
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, labelsize=10, colors=MUTED, pad=5)
        ax.grid(axis="x", color=GRID, lw=.9)
        for i, group in enumerate(GROUPS):
            for j, (rule, label, color) in enumerate(RULES):
                row = 3.65 * i + j
                k = errors(scenario, counts[group, scenario, rule])
                pct = 100 * k / N
                low, high = interval(k)
                ax.plot([0, pct], [row, row], color=color, alpha=.25, lw=5, solid_capstyle="butt")
                ax.plot([100*low, 100*high], [row, row], color=color, lw=1.6, marker="|",
                        markersize=10, clip_on=False)
                ax.plot(pct, row, "o", ms=4.5, color=color, clip_on=False)
                _, y = (ax.transData - fig.transFigure).transform((0, row))
                fig.text(x + width + .078, y, f"{pct:.1f}".replace(".", ","), ha="right",
                         va="center", fontsize=11.5, color=color, weight="bold")
                if scenario == "expanded":
                    if j == 0:
                        fig.text(.035, y, group.upper(), va="center", color=INK,
                                 fontsize=13, weight="bold")
                    fig.text(.09, y, label, va="center", color=color, fontsize=11.5)
            if scenario == "expanded" and i < len(GROUPS) - 1:
                fig.add_artist(plt.Line2D([.035, .978], [y-.038]*2, color=GRID))
    n = f"{N:,}".replace(",", ".")
    fig.text(.035, .044, f"Wikidata  ·  {n} simulierte Paare je Liste und Test  ·  Fehlerbalken zeigen 95-%-Wilson-Intervalle.",
             fontsize=10.5, color=MUTED)
    fig.savefig("vergleich.png")
    plt.close(fig)


if __name__ == "__main__":
    counts, promoted, draws, accepted = simulate()
    print("group draws_before_filter non_ascii pct with_ü pct")
    for group, sample in draws.items():
        total = sample["all"]
        print(group, total, sample["special"], f"{100*sample['special']/total:.3f}",
              sample["ü"], f"{100*sample['ü']/total:.3f}")

    print("group scenario rule match close no errors low_pct high_pct")
    for (group, scenario, rule), tally in counts.items():
        k = errors(scenario, tally)
        lo, hi = interval(k)
        print(group, scenario, rule, tally[MATCH], tally[CLOSE], tally[NO],
              k, f"{100*lo:.3f}", f"{100*hi:.3f}")
    print("Accepted neighbours by first equality step")
    print("group rule base_letters listed_digraphs other total")
    for group, scenario, rule in counts:
        if scenario == "neighbour":
            split = accepted[group, rule]
            print(group, rule, split["base"], split["listed"], split["other"], split.total())

    print("New +ue matches by previous outcome and paired 95% interval (% of draws)")
    for group in GROUPS:
        for scenario in SCENARIOS:
            changed = promoted[group, scenario]
            lo, hi = interval(changed.total())
            print(group, scenario, dict(changed), changed.total(), f"{100*lo:.3f}", f"{100*hi:.3f}")
    for key, names in load_names().items():
        edge_count = sum(1 for _ in neighbours(names))
        merged = list(new_collisions(names))
        print(*key, len(names), "names,", edge_count, "neighbour pairs,",
              "new +ue collisions:", merged, "of which one edit:",
              [pair for pair in merged if distance(*pair) == 1])
    plot(counts)

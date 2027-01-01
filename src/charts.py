"""The charts in figures/. One function per chart, same look."""
from pathlib import Path

import matplotlib.pyplot as plt

FIGURES = Path(__file__).resolve().parents[1] / "figures"
INK, GREY, LINE = "#0F1D1F", "#54635F", "#DAE3E0"
MAIN, OTHER, WASTED = "#008647", "#A9B5B1", "#0D2125"
DATA_SOURCE = "simulated Starbucks Rewards data (Udacity)"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "Liberation Sans", "DejaVu Sans"],
    "font.size": 12,
    "text.color": INK,
    "text.parse_math": False,  # a dollar sign is just a dollar sign
    "axes.edgecolor": LINE,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.bottom": False,
    "xtick.color": GREY,
    "ytick.color": INK,
    "xtick.major.size": 0,
    "ytick.major.size": 0,
})


def finish(fig, title, subtitle, source, name):
    """Add the title, subtitle and source, and save the chart."""
    height = fig.get_figheight()
    fig.text(0.02, 1 - 0.15 / height, title, size=18, weight="bold", va="top")
    fig.text(0.02, 1 - 0.55 / height, subtitle, size=12, color=GREY, va="top")
    fig.text(0.02, 0.12 / height, f"Source: {source}", size=9, color=GREY)
    fig.savefig(FIGURES / f"{name}.png", dpi=200, facecolor="white")


def bars(ax, names, values, colors, labels, room=1.15):
    """Horizontal bars from the top down, with the value at the end."""
    ax.barh(range(len(values)), values, height=0.6, color=colors)
    for row, (value, label) in enumerate(zip(values, labels)):
        ax.text(value + max(values) * 0.012, row, label, va="center", weight="bold")
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    ax.set_xlim(0, max(values) * room)
    ax.set_xticks([])


def ten_offers(extra, offers, customers):
    """Extra purchases with each offer. The ones on social media are green."""
    table = extra.join(offers).sort_values("extra", ascending=False)
    fig, ax = plt.subplots(figsize=(11, 5.4))
    fig.subplots_adjust(left=0.30, right=0.97, top=0.82, bottom=0.08)
    bars(ax, table.index, table["extra"], [MAIN if social else OTHER for social in table["social"]],
         [f"+{value:.2f}" for value in table["extra"]], room=1.40)
    edge, split = table["extra"].max() * 1.15, table["social"].sum() - 0.5
    for top, bottom, color, text_color, label in [
        (-0.3, split - 0.2, MAIN, MAIN, "also sent on\nsocial media"),
        (split + 0.2, len(table) - 0.7, OTHER, GREY, "not sent on\nsocial media"),
    ]:
        ax.plot([edge, edge], [top, bottom], color=color, lw=3)
        ax.text(edge * 1.03, (top + bottom) / 2, label, color=text_color, size=13, weight="bold", va="center")
    finish(fig, "The offers that were also on social media bring customers back",
           "Extra purchases per customer in the three days after an offer, compared with customers who got none",
           f"{DATA_SOURCE}, {customers:,} customers, six rounds of offers", "1_ten_offers")


def same_deal(twins):
    """The three deals that were sent in two versions, with and without social media."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    fig.subplots_adjust(left=0.20, right=0.97, top=0.73, bottom=0.09, wspace=0.06)
    panels = [("extra", "Extra purchases per customer", "+{:.2f}"), ("seen", "Customers who saw the offer", "{:.0f}%")]
    deals = twins.index.unique("deal")
    for ax, (column, title, form) in zip(axes, panels):
        longest = twins[column].max()
        for row, deal in enumerate(deals):
            for social, shift in [(True, -0.19), (False, 0.19)]:
                value = twins.loc[(deal, social), column]
                ax.barh(row + shift, value, height=0.34, color=MAIN if social else OTHER)
                ax.text(value + longest * 0.015, row + shift, form.format(value), va="center", weight="bold")
                if row == 0:
                    ax.text(longest * 0.02, shift, "with social media" if social else "without", va="center",
                            color="white" if social else INK)
        ax.set_xlim(0, longest * 1.18)
        ax.set_xticks([])
        ax.text(0, 1.04, title, transform=ax.transAxes, size=13, weight="bold")
    axes[0].set_yticks(range(len(deals)), deals)
    axes[0].invert_yaxis()
    finish(fig, "The same deal does better where more people see it",
           "Three deals were sent in two versions. How many days they were open is a little different too",
           DATA_SOURCE, "2_same_deal")


def model_looks_at(looks):
    """What the best model looks at. What Starbucks can decide is on the left, and the customer is on the right."""
    words = {"social": "On social media or not", "reward": "The reward", "difficulty": "How much to spend",
             "duration": "Days to use it", "offer_type": "Type of offer", "spent_before": "Spent before",
             "days_as_member": "Days as a member", "purchases_before": "Purchases before", "income": "Income",
             "age": "Age", "gender": "Gender"}
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    fig.subplots_adjust(left=0.20, right=0.97, top=0.72, bottom=0.10, wspace=0.50)
    for ax, about in zip(axes, ["The offer", "The customer"]):
        table = looks[looks["about"] == about]
        bars(ax, table.index.map(words), table["worse"], [MAIN if what == "social" else OTHER for what in table.index],
             [f"{value:.1f}" for value in table["worse"]])
        ax.set_xlim(0, looks["worse"].max() * 1.15)
        ax.text(0, 1.04, about, transform=ax.transAxes, size=13, weight="bold")
    finish(fig, "Of everything in an offer, the model looks the most at social media",
           "How much worse the model gets, in percentage points, when one thing at a time is mixed up at random",
           f"{DATA_SOURCE}, tested on customers the model had never seen", "3_model_looks_at")


def unseen_offers(rewards):
    """Where the reward money went. Green is for customers who had seen the offer when they earned the reward."""
    worth = rewards["worth"].unstack()
    worth.loc["All rewards"] = worth.sum()
    had_seen, all_of_it = worth["Saw it first"], worth.sum(axis=1)
    names = ["All rewards", "On social media", "Not on social media"]
    fig, ax = plt.subplots(figsize=(11, 3.6))
    fig.subplots_adjust(left=0.19, right=0.97, top=0.75, bottom=0.10)
    for row, name in enumerate(names):
        seen, total = had_seen[name], all_of_it[name]
        ax.barh(row, seen, height=0.6, color=MAIN)
        ax.barh(row, total - seen, left=seen, height=0.6, color=WASTED)
        for value, left, words in [(seen, 0, " had seen the offer"), (total - seen, seen, " had not")]:
            ax.text(left + all_of_it.max() * 0.01, row, f"${value:,.0f}" + (words if row == 0 else ""),
                    va="center", weight="bold", color="white")
        ax.text(total + all_of_it.max() * 0.012, row, f"{100 * (1 - seen / total):.0f}% wasted", va="center", weight="bold")
    ax.set_yticks(range(len(names)), names)
    ax.invert_yaxis()
    ax.set_xlim(0, all_of_it.max() * 1.15)
    ax.set_xticks([])
    finish(fig, "Three in ten reward dollars went to customers who hadn't seen the offer",
           "The value of all rewards in 30 days, split by whether the customer had seen the offer when they earned it",
           DATA_SOURCE, "4_unseen_offers")


def one_for_everyone(plans, customers):
    """Three ways to choose an offer. The thin lines are 95% intervals."""
    table = plans.drop("Difference").loc[["One offer for everyone", "One offer for each type", "A random offer"]]
    fig, ax = plt.subplots(figsize=(11, 3.6))
    fig.subplots_adjust(left=0.235, right=0.97, top=0.75, bottom=0.10)
    names = ["One offer for everyone", "One for each type\nof customer", "A random offer"]
    bars(ax, names, table["extra"], [MAIN, OTHER, OTHER], [""] * 3, room=1.3)
    for row, (_, plan) in enumerate(table.iterrows()):
        ax.plot([plan["low"], plan["high"]], [row, row], color=INK, lw=2)
        ax.text(plan["high"] + 0.008, row, f"+{plan['extra']:.2f}", va="center", weight="bold")
    finish(fig, "One good offer for everyone is enough",
           "Extra purchases per customer in the last three rounds, for three ways to choose an offer. The lines are 95% intervals",
           f"{DATA_SOURCE}, {customers:,} customers with a profile", "5_one_for_everyone")

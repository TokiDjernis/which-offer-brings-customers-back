"""The experiment: how much more do customers buy when they get an offer?

    python src/offer_effect.py
"""
import numpy as np
import pandas as pd

from clean_data import DATA, load

THREE_DAYS = 72  # in hours. This is the shortest time between two rounds
NO_OFFER = "No offer"
SOCIAL, OTHER = "On social media", "Not on social media"


def bought(purchases, start, hours):
    """How many times each customer bought something in the hours after start, and for how many dollars."""
    window = purchases[purchases["time"].between(start, start + hours, inclusive="left")]
    return window.groupby("customer")["amount"].agg(times="size", dollars="sum")


def make_rounds(customers, purchases, sent, hours=THREE_DAYS):
    """One row per customer and round: the offer they got, and how much they bought before and after."""
    rounds = []
    for number, start in enumerate(sorted(sent["time"].unique()), start=1):
        this_round = sent[sent["time"] == start].set_index("customer")
        customer = customers["customer"]
        before, after = bought(purchases, start - hours, hours), bought(purchases, start, hours)
        rounds.append(pd.DataFrame({
            "round": number,
            "customer": customer,
            "offer": customer.map(this_round["offer"]).fillna(NO_OFFER),
            "channel": customer.map(this_round["social"].map({True: SOCIAL, False: OTHER})).fillna(NO_OFFER),
            "before": customer.map(before["times"]).fillna(0),
            "after": customer.map(after["times"]).fillna(0),
            "dollars": customer.map(after["dollars"]).fillna(0),
        }))
    return pd.concat(rounds, ignore_index=True)


def summarise(rounds, by="offer", count="after"):
    """Customers, average purchases and spread for every group in every round."""
    table = rounds.groupby(["round", by])[count].agg(customers="size", average="mean", spread="std")
    return table.reset_index()


def extra_purchases(summary):
    """How many more purchases a customer makes with an offer than without one.

    Each round is compared on its own, because customers buy more at some times than at
    others. Then the rounds are averaged. `low` and `high` are the 95% interval.
    """
    by = summary.columns[1]
    without = summary[summary[by] == NO_OFFER].set_index("round")
    rows = {}
    for group, table in summary[summary[by] != NO_OFFER].groupby(by):
        table = table.set_index("round")
        difference = table["average"] - without["average"]
        variance = table["spread"] ** 2 / table["customers"] + without["spread"] ** 2 / without["customers"]
        weight = table["customers"] / table["customers"].sum()
        extra, error = (weight * difference).sum(), np.sqrt((weight ** 2 * variance).sum())
        rows[group] = {"extra": extra, "low": extra - 1.96 * error, "high": extra + 1.96 * error}
    return pd.DataFrame(rows).T.rename_axis(by)


def describe_offers(offers, sent):
    """How many customers got each offer, and how many percent of them saw it in time."""
    sent = sent.assign(seen=100 * sent["seen"].notna())
    table = sent.groupby("offer").agg(sent=("seen", "size"), seen=("seen", "mean"))
    return offers.set_index("offer")[["social"]].join(table)


def twins(offers):
    """The three deals that were sent in two versions: one with social media, and one without."""
    parts = offers.index.to_series().str.extract(r"(?P<deal>.*) \((?P<days>\d+) days\)")
    table = offers.join(parts)
    two_versions = table.groupby("deal")["social"].transform("nunique") == 2
    return table[two_versions].sort_values("extra", ascending=False).set_index(["deal", "social"])


def rewards(sent, purchases):
    """Every reward, and when the customer saw the offer. An ad has no reward.

    `worth` is the value of the rewards in dollars. `saved` is the part of it that would not be
    paid if an offer only counted from the moment the customer opens it. A customer who opens
    it too late can still earn the reward, by buying enough before the offer closes.
    """
    earned = sent[sent["completed"].notna()].rename_axis("row").reset_index()
    later = earned.merge(purchases, on="customer", suffixes=("", "_bought"))
    later = later[later["time_bought"].between(later["seen"], later["closes"])]
    spent = earned["row"].map(later.groupby("row")["amount"].sum()).fillna(0)
    table = earned.assign(
        channel=earned["social"].map({True: SOCIAL, False: OTHER}),
        when=np.select([earned["seen"] <= earned["completed"], earned["seen"].notna()],
                       ["Saw it first", "Saw it too late"], "Never saw it"),
        saved=earned["reward"].where(spent < earned["difficulty"], 0))
    return table.groupby(["channel", "when"]).agg(
        rewards=("reward", "size"), worth=("reward", "sum"), saved=("saved", "sum"))


def alike(customers, rounds):
    """Are the groups alike before the offers arrive? Round 1 has nothing before it, so it is left out."""
    people = rounds[rounds["round"] > 1].merge(customers, on="customer")
    people["women"] = 100 * (people["gender"] == "F").where(people["gender"].notna())
    return people.groupby("channel")[["age", "income", "women", "before"]].mean()


def checks(customers, purchases, sent, rounds):
    """The same comparison, done in other reasonable ways."""
    with_profile = customers.loc[customers["age"].notna(), "customer"]
    starts = dict(enumerate(sorted(sent["time"].unique()), start=1))
    still_open = pd.concat(
        sent[(sent["time"] < start) & (sent["closes"] >= start)][["customer"]].assign(round=number)
        for number, start in starts.items()).drop_duplicates()
    no_open = rounds.merge(still_open, on=["customer", "round"], how="left", indicator=True)
    week = make_rounds(customers, purchases, sent, hours=7 * 24)
    ways = {
        "As measured": summarise(rounds, "channel"),
        "Only customers with a profile": summarise(rounds[rounds["customer"].isin(with_profile)], "channel"),
        "Only customers with no other open offer": summarise(no_open[no_open["_merge"] == "left_only"], "channel"),
        "Only the first round": summarise(rounds[rounds["round"] == 1], "channel"),
        "Seven days instead of three": summarise(week[week["round"] <= 2], "channel"),
        "The three days before the offer": summarise(rounds[rounds["round"] > 1], "channel", "before"),
    }
    return pd.concat({way: extra_purchases(summary) for way, summary in ways.items()}, names=["check"])


if __name__ == "__main__":
    offers, customers, purchases, sent = load()
    rounds = make_rounds(customers, purchases, sent)
    results = {
        "rounds": summarise(rounds).set_index(["round", "offer"]),
        "offers": describe_offers(offers, sent),
        "rewards": rewards(sent, purchases),
        "alike": alike(customers, rounds),
        "checks": checks(customers, purchases, sent, rounds),
    }
    for name, table in results.items():
        table.to_csv(DATA / "results" / f"{name}.csv")
    print(extra_purchases(summarise(rounds)).join(results["offers"]).sort_values("extra", ascending=False).round(2))
    print(results["checks"].round(2), results["rewards"], results["alike"].round(2), sep="\n\n")

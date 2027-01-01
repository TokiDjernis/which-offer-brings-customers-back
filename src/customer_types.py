"""Do different customers need different offers? Three plans, tested on four types of customers.

    python src/customer_types.py
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from clean_data import DATA, load
from offer_effect import extra_purchases, make_rounds, summarise

LEARN, TEST = [1, 2, 3], [4, 5, 6]  # choose the offers on the first rounds, and test them on the last


def describe(customers, purchases, before):
    """What was known about every customer with a profile at a point in time."""
    earlier = purchases[purchases["time"] < before].groupby("customer")["amount"]
    known = customers.dropna(subset=["age"]).set_index("customer")[["age", "income", "days_as_member"]]
    return known.assign(purchases=earlier.size(), spent=earlier.sum(), per_purchase=earlier.mean()).fillna(0)


def find_types(known, number=4):
    """Put customers who look alike together with K-Means. Type 1 buys the least, and the last one the most.

    A few customers spend far more than the rest, so money goes in as a logarithm. Then every
    column is put on the same scale, so that none of them counts more than the others.
    """
    columns = known.assign(spent=np.log1p(known["spent"]), per_purchase=np.log1p(known["per_purchase"]))
    found = KMeans(number, n_init=10, random_state=42).fit_predict(StandardScaler().fit_transform(columns))
    order = known.groupby(found)["purchases"].mean().rank().astype(int)
    return pd.Series(found, known.index, name="type").map(order)


def in_two(rounds):
    """The rounds to choose the offers on, and the rounds to test them on."""
    return rounds[rounds["round"].isin(LEARN)], rounds[rounds["round"].isin(TEST)]


def extra_by_type(rounds):
    """Extra purchases for every offer (columns) and every type of customer (rows)."""
    return pd.DataFrame({kind: extra_purchases(summarise(people))["extra"]
                         for kind, people in rounds.groupby("type")}).T.rename_axis("type")


def choose(rounds):
    """The best single offer for everyone, and the best offer for each type of customer."""
    best = extra_purchases(summarise(rounds))["extra"].idxmax()
    return best, extra_by_type(rounds).idxmax(axis=1)


def try_plans(rounds, best, best_per_type):
    """Extra purchases per customer if everybody gets an offer, chosen in three different ways."""
    extra = extra_by_type(rounds)
    share = rounds.groupby("type")["customer"].nunique() / rounds["customer"].nunique()
    return pd.Series({
        "A random offer": (share * extra.mean(axis=1)).sum(),
        "One offer for everyone": (share * extra[best]).sum(),
        "One offer for each type": sum(share[kind] * extra.loc[kind, offer] for kind, offer in best_per_type.items()),
    })


def draw_again(rounds, chance):
    """As many customers as before, drawn at random. Some come up twice and some not at all."""
    rows = rounds.set_index("customer")
    drawn = chance.choice(rows.index.unique(), rows.index.nunique())
    again = rows.loc[drawn].reset_index()
    return again.assign(customer=np.repeat(np.arange(len(drawn)), len(again) // len(drawn)))


def with_uncertainty(rounds, best, best_per_type, times=500):
    """Try the plans again on 500 random draws of the customers, to see how much the result can move."""
    chance = np.random.default_rng(42)
    draws = pd.DataFrame([try_plans(draw_again(rounds, chance), best, best_per_type) for _ in range(times)])
    draws["Difference"] = draws["One offer for each type"] - draws["One offer for everyone"]
    result = try_plans(rounds, best, best_per_type)
    result["Difference"] = result["One offer for each type"] - result["One offer for everyone"]
    return pd.DataFrame({"extra": result, "low": draws.quantile(0.025), "high": draws.quantile(0.975)}).rename_axis("plan")


if __name__ == "__main__":
    offers, customers, purchases, sent = load()
    start_of_test = sorted(sent["time"].unique())[TEST[0] - 1]
    known = describe(customers, purchases, before=start_of_test)
    rounds = make_rounds(customers, purchases, sent)

    numbers = {}
    for number in [3, 4, 5, 6]:
        types = find_types(known, number)
        people = rounds.merge(types, left_on="customer", right_index=True)
        learn, test = in_two(people)
        best, best_per_type = choose(learn)
        numbers[number] = try_plans(test, best, best_per_type)
        if number == 4:
            plans = with_uncertainty(test, best, best_per_type)
            by_type = extra_by_type(test)
            about = known.groupby(types).mean().assign(customers=types.value_counts(), best_offer=best_per_type)
            four_types = people

    # The same test in dollars. A few purchases are very large, so they are also counted as $100 at most
    dollars = {}
    for count, limit in {"All dollars": None, "At most $100 per customer and round": 100}.items():
        learn, test = in_two(four_types.assign(after=four_types["dollars"].clip(upper=limit)))
        dollars[count] = with_uncertainty(test, *choose(learn))

    about.to_csv(DATA / "results" / "types.csv")
    by_type.to_csv(DATA / "results" / "extra_by_type.csv")
    plans.to_csv(DATA / "results" / "plans.csv")
    pd.DataFrame(numbers).T.rename_axis("number_of_types").to_csv(DATA / "results" / "plans_by_number.csv")
    pd.concat(dollars, names=["count"]).to_csv(DATA / "results" / "plans_in_dollars.csv")
    print(about.round(1).to_string(), by_type.T.round(2), plans.round(3), pd.DataFrame(numbers).T.round(3),
          pd.concat(dollars).round(2), sep="\n\n")
    print(f"\nOne offer for everyone: {best}")

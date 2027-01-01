"""Small checks that the analysis does what the README says."""
import numpy as np
import pandas as pd
import pytest

from clean_data import DATA, first_open, name
from customer_types import choose, describe, find_types
from offer_effect import NO_OFFER, OTHER, SOCIAL, extra_purchases, make_rounds, rewards, summarise, twins


def read(file, **options):
    return pd.read_csv(DATA / "results" / f"{file}.csv", **options)


def test_offers_get_names_people_can_read():
    discount = {"offer_type": "discount", "difficulty": 10, "reward": 2, "duration": 7}
    assert name(discount) == "Spend $10, get $2 off (7 days)"


def test_an_event_goes_to_the_earliest_open_offer():
    sent = pd.DataFrame({"customer": "Ann", "offer": "A", "time": [0, 100, 300], "closes": [120, 220, 420]})
    events = pd.DataFrame({"customer": "Ann", "offer": "A", "time": [110, 115, 250]})
    found = first_open(sent, events)
    assert found.tolist()[:2] == [110, 115]  # both offers are open, and each gets one event
    assert np.isnan(found[2])  # 250 is between two offers, so it doesn't count


def test_a_reward_is_only_saved_when_the_customer_would_not_earn_it_after_opening_the_offer():
    """Everybody spends $10 at 20 and gets a $5 reward. Ann saw the offer first, Bo and Cy too late, and Di never did."""
    sent = pd.DataFrame({"customer": ["Ann", "Bo", "Cy", "Di"], "time": 0, "social": True, "difficulty": 10, "reward": 5,
                         "seen": [5, 50, 50, None], "completed": 20, "closes": 100})
    purchases = pd.DataFrame({"customer": ["Ann", "Bo", "Cy", "Di", "Bo", "Cy", "Cy"],
                              "time": [20, 20, 20, 20, 60, 60, 101], "amount": [10, 10, 10, 10, 10, 4, 10]})
    found = rewards(sent, purchases).loc[SOCIAL]
    assert found["rewards"].to_dict() == {"Saw it first": 1, "Saw it too late": 2, "Never saw it": 1}
    assert found["worth"].to_dict() == {"Saw it first": 5, "Saw it too late": 10, "Never saw it": 5}
    assert found["saved"].to_dict() == {"Saw it first": 0, "Saw it too late": 5, "Never saw it": 5}  # Bo buys enough later


def test_purchases_are_counted_in_the_three_days_after_the_offer():
    customers = pd.DataFrame({"customer": ["Ann", "Bo"]})
    sent = pd.DataFrame({"customer": ["Ann"], "time": [100], "offer": ["A"], "social": [False]})
    purchases = pd.DataFrame({"customer": ["Ann"] * 4, "time": [99, 100, 171, 172], "amount": 3})
    ann, bo = make_rounds(customers, purchases, sent).to_dict("records")
    assert (ann["offer"], ann["channel"], ann["before"], ann["after"], ann["dollars"]) == ("A", OTHER, 1, 2, 6)
    assert (bo["offer"], bo["after"]) == (NO_OFFER, 0)


def test_extra_purchases_finds_an_effect_that_a_simple_average_gets_wrong():
    """Made-up customers: the offer adds 0.5, but it is mostly sent in the round where people buy the least."""
    chance = np.random.default_rng(1)
    rounds = pd.DataFrame({"round": np.repeat([1, 2], 20_000)})
    gets_offer = chance.random(40_000) < np.where(rounds["round"] == 1, 0.8, 0.2)
    rounds["offer"] = np.where(gets_offer, "A", NO_OFFER)
    rounds["after"] = chance.poisson(np.where(rounds["round"] == 1, 0.5, 2.0) + 0.5 * gets_offer)
    averages = rounds.groupby("offer")["after"].mean()
    result = extra_purchases(summarise(rounds)).loc["A"]
    assert averages["A"] < averages[NO_OFFER]
    assert result["extra"] == pytest.approx(0.5, abs=0.04)
    assert result["low"] < 0.5 < result["high"]


def test_customer_types_only_know_what_happened_before():
    customers = pd.DataFrame({"customer": ["Ann", "Bo"], "age": [30, None], "income": [50_000, None], "days_as_member": [10, 20]})
    purchases = pd.DataFrame({"customer": ["Ann", "Ann"], "time": [10, 500], "amount": [4.0, 900.0]})
    known = describe(customers, purchases, before=408)
    assert known.index.tolist() == ["Ann"]  # Bo has no profile
    assert known.loc["Ann", ["purchases", "spent"]].tolist() == [1, 4]


def test_types_are_numbered_from_the_fewest_purchases_to_the_most():
    chance = np.random.default_rng(1)
    often = np.repeat([1, 20], 50)
    known = pd.DataFrame({"purchases": often, "spent": often * 5.0, "per_purchase": 5 + chance.random(100)})
    types = find_types(known, number=2)
    assert types[:50].unique().tolist() == [1]
    assert types[50:].unique().tolist() == [2]


def test_each_type_gets_the_offer_that_works_best_for_it():
    rows = [(1, kind, offer, bought + change)
            for kind, offer, bought in [(1, NO_OFFER, 1), (1, "A", 3), (1, "B", 2), (2, NO_OFFER, 1), (2, "A", 1), (2, "B", 2)]
            for change in [-0.5, 0.5]]
    best, per_type = choose(pd.DataFrame(rows, columns=["round", "type", "offer", "after"]))
    assert best == "A"
    assert per_type.to_dict() == {1: "A", 2: "B"}


def test_the_six_best_offers_are_the_ones_on_social_media():
    extra = extra_purchases(read("rounds"))
    offers = read("offers", index_col="offer")
    assert offers["social"].sum() == 6
    assert offers.loc[extra["extra"].nlargest(6).index, "social"].all()
    assert len(twins(offers.join(extra))) == 6


def test_saved_results_agree_with_each_other():
    rounds, offers = read("rounds"), read("offers", index_col="offer")
    checks = read("checks", index_col=["check", "channel"])["extra"]["As measured"]
    extra = extra_purchases(rounds)["extra"]
    assert rounds.groupby("round")["customers"].sum().unique().tolist() == [17_000]
    assert extra[offers["social"]].mean() == pytest.approx(checks[SOCIAL], abs=0.01)
    assert extra[~offers["social"]].mean() == pytest.approx(checks[OTHER], abs=0.01)

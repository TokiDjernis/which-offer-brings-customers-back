"""Turn the three raw files into tables that are easy to work with.

Save the files in data/raw/ first (see data/README.md).
"""
from collections import defaultdict
from pathlib import Path

import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data"
RAW = DATA / "raw"
NO_AGE = 118  # the code for a missing age. These customers have no gender or income either


def name(offer):
    """A name people can read, like 'Spend $10, get $2 off (10 days)'."""
    days = f"({offer['duration']} days)"
    if offer["offer_type"] == "discount":
        return f"Spend ${offer['difficulty']}, get ${offer['reward']} off {days}"
    if offer["offer_type"] == "bogo":
        return f"Buy one, get one, ${offer['difficulty']} {days}"
    return f"Just an ad {days}"


def load_offers():
    """The ten offers, and whether each one was also sent on social media."""
    offers = pd.read_json(RAW / "portfolio.json", lines=True)
    offers["offer"] = offers.apply(name, axis=1)
    offers["social"] = offers["channels"].apply(lambda channels: "social" in channels)
    return offers


def load_customers():
    """Age, gender, income and days as a member. Empty for customers without a profile."""
    customers = pd.read_json(RAW / "profile.json", lines=True).rename(columns={"id": "customer"})
    joined = pd.to_datetime(customers["became_member_on"].astype(str))
    customers["days_as_member"] = (joined.max() - joined).dt.days
    customers["age"] = customers["age"].where(customers["age"] != NO_AGE)
    return customers[["customer", "age", "gender", "income", "days_as_member"]]


def load_events(offers):
    """Everything that happened in the app. The offer id is spelled in two ways in the raw file."""
    events = pd.read_json(RAW / "transcript.json", lines=True).rename(columns={"person": "customer"})
    ids = events["value"].apply(lambda value: value.get("offer id", value.get("offer_id")))
    events["offer"] = ids.map(offers.set_index("id")["offer"])
    events["amount"] = events["value"].apply(lambda value: value.get("amount"))
    return events.drop(columns="value")


def first_open(sent, events):
    """The time of the first event for every offer that was sent.

    A customer can get the same offer twice. Each event goes to the earliest one that
    is still open, and each offer gets at most one event.
    """
    waiting = defaultdict(list)
    for offer in sent.sort_values("time").itertuples():
        waiting[offer.customer, offer.offer].append(offer)
    found = {}
    for event in events.sort_values("time").itertuples():
        offers = waiting[event.customer, event.offer]
        for offer in offers:
            if offer.time <= event.time <= offer.closes:
                found[offer.Index] = event.time
                offers.remove(offer)
                break
    return pd.Series(found, dtype=float).reindex(sent.index)


def load():
    """Four tables: the offers, the customers, the purchases, and every offer that was sent."""
    offers, customers = load_offers(), load_customers()
    events = load_events(offers)
    purchases = events.loc[events["event"] == "transaction", ["customer", "time", "amount"]]

    sent = events.loc[events["event"] == "offer received", ["customer", "time", "offer"]]
    sent = sent.merge(offers[["offer", "offer_type", "difficulty", "reward", "duration", "social"]], on="offer")
    sent["closes"] = sent["time"] + 24 * sent["duration"]
    sent["seen"] = first_open(sent, events[events["event"] == "offer viewed"])
    sent["completed"] = first_open(sent, events[events["event"] == "offer completed"])
    return offers, customers, purchases, sent

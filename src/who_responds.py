"""Can a model tell who will respond, and what does it look at? Tested on customers it has never seen.

This takes a few minutes:

    python src/who_responds.py
"""
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

from clean_data import DATA, load

OFFER = ["offer_type", "difficulty", "reward", "duration", "social"]
CUSTOMER = ["gender", "age", "income", "days_as_member", "purchases_before", "spent_before"]
CATEGORIES = ["offer_type", "gender"]

# The settings each model can choose between. The choice is made on the training data only
SETTINGS = {
    "Logistic regression": (LogisticRegression(max_iter=1000), {"C": [0.1, 1, 10]}),
    "Decision tree": (DecisionTreeClassifier(random_state=42), {"max_depth": [6, 8, 10, 12], "min_samples_leaf": [50, 100]}),
    "Random forest": (RandomForestClassifier(200, random_state=42), {"min_samples_leaf": [5, 10, 20], "max_features": [0.3, 0.5]}),
    "Gradient boosting": (HistGradientBoostingClassifier(random_state=42), {"learning_rate": [0.03, 0.1], "max_leaf_nodes": [15, 31, 63]}),
}


def prepare(customers, purchases, sent):
    """Every deal sent to a customer with a profile, and what was known at that moment.

    A customer responds when they see the deal and then complete it in time. Ads are left
    out, because there is nothing to complete.
    """
    deals = sent[sent["offer_type"] != "informational"].merge(customers.dropna(subset=["age"]), on="customer")
    parts = []
    for time, now in deals.groupby("time"):
        earlier = purchases[purchases["time"] < time].groupby("customer")["amount"]
        parts.append(now.assign(purchases_before=now["customer"].map(earlier.size()).fillna(0),
                                spent_before=now["customer"].map(earlier.sum()).fillna(0)))
    deals = pd.concat(parts, ignore_index=True)
    return deals.assign(responded=(deals["seen"] <= deals["completed"]).astype(int))


def train(name, deals):
    """Pick the best settings with five-fold cross-validation, where a customer is only ever in one fold."""
    model, settings = SETTINGS[name]
    numbers = [column for column in OFFER + CUSTOMER if column not in CATEGORIES]
    encode = make_column_transformer((OneHotEncoder(sparse_output=False), CATEGORIES), (StandardScaler(), numbers))
    settings = {f"{type(model).__name__.lower()}__{key}": values for key, values in settings.items()}
    search = GridSearchCV(make_pipeline(encode, model), settings, scoring="roc_auc", cv=GroupKFold(5), n_jobs=-1)
    return search.fit(deals[OFFER + CUSTOMER], deals["responded"], groups=deals["customer"])


def score(model, deals):
    """How often the model is right about who responds, out of one who did and one who didn't (AUC)."""
    return 100 * roc_auc_score(deals["responded"], model.predict_proba(deals[OFFER + CUSTOMER])[:, 1])


def looks_at(model, deals):
    """What the model looks at: how much worse it gets when one thing at a time is mixed up at random."""
    mixed = permutation_importance(model, deals[OFFER + CUSTOMER], deals["responded"], scoring="roc_auc",
                                   n_repeats=10, random_state=42)
    about = ["The offer"] * len(OFFER) + ["The customer"] * len(CUSTOMER)
    table = pd.DataFrame({"about": about, "worse": 100 * mixed.importances_mean}, index=OFFER + CUSTOMER)
    return table.rename_axis("what").sort_values("worse", ascending=False)


if __name__ == "__main__":
    offers, customers, purchases, sent = load()
    deals = prepare(customers, purchases, sent)
    split = GroupShuffleSplit(1, test_size=0.2, random_state=42).split(deals, groups=deals["customer"])
    known, unseen = (deals.iloc[rows] for rows in next(split))

    models = {name: train(name, known) for name in SETTINGS}
    scores = pd.Series({name: score(model, unseen) for name, model in models.items()}, name="right")
    scores = scores.rename_axis("model").sort_values()
    looks = looks_at(models[scores.idxmax()], unseen)

    scores.to_csv(DATA / "results" / "models.csv")
    looks.to_csv(DATA / "results" / "model_looks_at.csv")
    size = pd.DataFrame({"deals": [len(known), len(unseen)], "customers": [known["customer"].nunique(), unseen["customer"].nunique()],
                         "responded": [100 * known["responded"].mean(), 100 * unseen["responded"].mean()]},
                        index=pd.Index(["train", "test"], name="part"))
    size.to_csv(DATA / "results" / "model_data.csv")
    print(size.round(1), scores.round(1), looks.round(1), sep="\n\n")

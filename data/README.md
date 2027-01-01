# Data

The data comes from the Starbucks Capstone Challenge, a project in Udacity's Data Scientist Nanodegree. It is simulated. It copies how customers use the Starbucks Rewards app, but it only has one product.

I couldn't find a license for it, so the raw data isn't in this repo. My own results are here, and they are enough to run the notebook.

## What is in `results/`

| File | What it is |
|---|---|
| [rounds.csv](results/rounds.csv) | Customers, average purchases and spread for every offer in every round. The main test only needs this one |
| [offers.csv](results/offers.csv) | The ten offers: if they were on social media, how many got them, and how many percent saw them in time |
| [alike.csv](results/alike.csv) | Age, income, share of women and purchases before the offers arrived |
| [rewards.csv](results/rewards.csv) | The rewards to customers who saw the offer first, too late or never: how many, what they were worth, and what could be saved |
| [checks.csv](results/checks.csv) | The same test, done in other ways |
| [types.csv](results/types.csv) | The four types of customers, and the offer that worked best for each of them on rounds 1 to 3 |
| [extra_by_type.csv](results/extra_by_type.csv) | Extra purchases for every offer and every type, on rounds 4 to 6 |
| [plans.csv](results/plans.csv) | A random offer, one offer for everyone, and one offer for each type |
| [plans_by_number.csv](results/plans_by_number.csv) | The same three plans with 3, 4, 5 and 6 types |
| [plans_in_dollars.csv](results/plans_in_dollars.csv) | The same three plans, counted in dollars instead of purchases |
| [model_data.csv](results/model_data.csv) | The customers the models learned from, and the ones they were tested on |
| [models.csv](results/models.csv) | How often each of the four models is right |
| [model_looks_at.csv](results/model_looks_at.csv) | How much worse the best model gets when one thing at a time is mixed up at random |

`extra` is the extra purchases per customer, and `low` and `high` are the 95% interval around it.

## The raw data

To run everything from the start, download the three files and save them in `data/raw/` with the same names. They come from a copy that another student has shared on [GitHub](https://github.com/Nemozone/Starbucks-Project/tree/main/data).

| File | What it is | Rows | Download |
|---|---|---:|---|
| `portfolio.json` | The ten offers: type, what to spend, the reward, how many days they are open, and where they were sent | 10 | [JSON](https://raw.githubusercontent.com/Nemozone/Starbucks-Project/main/data/portfolio.json) |
| `profile.json` | The customers: age, gender, income and the day they joined | 17,000 | [JSON](https://raw.githubusercontent.com/Nemozone/Starbucks-Project/main/data/profile.json) |
| `transcript.json` | Everything that happened in 30 days: offers received, seen and completed, and purchases | 306,534 | [JSON](https://raw.githubusercontent.com/Nemozone/Starbucks-Project/main/data/transcript.json) (40 MB) |

Then run:

```bash
python src/offer_effect.py      # a few seconds
python src/customer_types.py    # about two minutes
python src/who_responds.py      # a few minutes
```

## What I did with it

- **Matched every view and every reward to an offer.** The raw file only says that a customer saw an offer, not when they got it. Each event goes to the earliest offer of that kind that is still open. 1,158 of the 57,725 views don't fit any open offer, so they don't count.
- **Kept rewards that look like duplicates.** 397 rewards have a twin with the same customer, offer and time. The customer got the same offer twice, and one purchase completed both.
- **Found the customers without a profile.** 2,175 customers have no gender or income, and their age is 118, which is a code for missing. They count in the main test, because it doesn't need the profile. They are left out of the customer types and the models.
- **Gave the offers names.** "Spend $10, get $2 off (10 days)" is a discount of $2 when the customer spends $10 within 10 days. "Buy one, get one, $10" means spend $10 and get a reward worth $10. "Just an ad" has no reward.

## License

The [MIT license](../LICENSE) covers the code. It doesn't cover the raw data.

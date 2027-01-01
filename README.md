![Which offer brings customers back? What 76,000 simulated offers say](figures/banner.png)

**Short answer: the ones they see.** Offers that were also on social media reached almost twice as many customers, and they brought three times as many extra purchases as the rest. And when nobody sees the offer, the reward is wasted. That goes for three in ten.

This is an analysis of a 30-day test in the Starbucks Rewards app: 17,000 customers and ten different offers, sent 76,277 times. **The customers are simulated.** The data was made to look like the app, so this shows how to find the answer. It doesn't show facts about real Starbucks customers.

[**Notebook**](analysis.ipynb) · [**Slides as PDF**](slides/which-offer-brings-customers-back.pdf) · [**Data and sources**](data/README.md)

## Three findings

![Bar chart of extra purchases for ten offers. The six on social media bring 0.42 to 0.61, the other four 0.09 to 0.21](figures/1_ten_offers.png)

1. **The offers on social media work best.** Six of the ten offers were also sent there. They bring 0.53 extra purchases per customer in three days. The other four bring 0.17.
2. **Far more customers see them.** 92% of the customers saw the offers on social media, and 48% saw the others. It isn't just better deals: the same deal brings 2.3 to 3.0 times as many extra purchases when it is also on social media.
3. **A reward for an offer nobody saw is wasted.** Rewards worth $49,432 went to customers who hadn't seen the offer first. If an offer only counted from the moment the customer opens it, that would save **$35,146 in 30 days**, or 21% of all rewards.

## How it works

![The method in four steps: collect, clean, compare and check](figures/method.png)

There were six rounds. In each one, about three out of four customers got an offer, and the rest got nothing. The groups were alike before the offers arrived, so the customers who got nothing show what would have happened anyway. What the others buy on top of that is the effect of the offer.

The comparison itself is just one average minus another. Most of the work is in the cleaning, where every view and every reward has to be matched to the offer it belongs to. The [data page](data/README.md) lists what I did.

## More results

### The same deal, with and without social media

![Three deals in two versions. With social media they bring 0.61, 0.53 and 0.42 extra purchases, without it 0.20, 0.21 and 0.19](figures/2_same_deal.png)

The two versions of each deal are almost the same, but only one of them was on social media. Between 81% and 96% of the customers see that one. For the other it is 50% to 54%.

### A model finds the same

![What the model looks at. For the offer: social media 10.9, and then nothing above 1.8. For the customer: spent before 8.7 and days as a member 8.0](figures/3_model_looks_at.png)

I trained four models to tell who will respond, on 11,811 customers, and tested them on 2,953 they had never seen. The best one is gradient boosting: many small decision trees, where each one tries to fix what the others got wrong. Give it a customer who responded and one who didn't, and it picks the right one 79% of the time. A guess is right half the time.

Then I mixed up one thing at a time, to see what the model needs the most. For the customer, it is what they spent before and how long they have been a member. For the offer, it is social media, and nothing else comes close.

### What unseen offers cost

![Where the reward money went: $115,244 to customers who had seen the offer and $49,432 to customers who had not. 20% is wasted with social media, and 55% without](figures/4_unseen_offers.png)

A customer can earn a reward without knowing about the offer. They just buy something, and the app gives them the reward anyway. That happened with 10,092 of the 33,579 rewards, so the offer can't be what made them buy.

How much could be saved? I tried one rule on the data: an offer only counts from the moment the customer opens it. Then $35,146 of the $164,676 would not be paid. It isn't the full $49,432, because some of the customers who opened the offer late bought enough afterwards to earn the reward anyway.

This is the value of the rewards. The data doesn't say what they cost Starbucks to make. It also assumes that customers would buy the same as before.

### One good offer for everyone is enough

![Extra purchases for three plans: one offer for everyone 0.51, one for each type of customer 0.50, a random offer 0.32](figures/5_one_for_everyone.png)

I put the customers in four types with K-Means, which groups people who look alike. Then I gave each type the offer that had worked best for them. It brings no more purchases than giving everyone "Spend $10, get $2 off".

The types do differ. Type 3 spends the most each time, and buys more with money off than with buy one get one. Type 4 comes the most often, and likes both. But the offer for everyone is in the top three for all four types. Even if I pick the best one for each type afterwards, when I know the answer, it only goes from 0.51 to 0.53.

Our group project said the opposite. But it only compared with a random offer, and it made the types from the same days it tested on. This version fixes both.

## So, which offer brings customers back?

**The one they see.** In the first three days, even an ad without a discount brings more extra purchases than any of the deals that weren't on social media, as long as the ad was. So this is what I would do:

1. **Send it where they look.** That is social media, on top of email and mobile.
2. **Only reward an offer that has been seen.** It saves 21% of the rewards.
3. **Keep it simple.** "Spend $10, get $2 off" with 10 days to use it can go to everyone. It is the best one after three days and after seven.

## Be careful with

- **The customers are simulated.** I find the rules that somebody built into the data. Real customers may act in another way.
- **Social media isn't tested alone.** It always comes together with an offer, and there are only ten of them. But if it didn't matter, the chance that exactly these six came out on top would be 1 in 210.
- **I don't know how the offers were handed out.** The description of the data doesn't say. The groups are alike in age, income and earlier purchases, so I read it as random.
- **Three days is short.** After seven days social media is still ahead, but the gap is smaller, and the ad falls behind the deals.
- **I count purchases, not money.** In dollars, one offer for each type is a little ahead of one for everyone, $8.09 against $7.13 per customer. But it could be chance, and it comes from a few very large purchases. If I count at most $100 per customer, it is $7.14 against $6.98.

The [notebook](analysis.ipynb) tests the result in four other ways: only customers with a profile, only customers with no other open offer, only the first round, and seven days instead of three. The offers on social media bring 2.4 to 3.2 times as many extra purchases in all of them.

## Run it yourself

```bash
git clone https://github.com/TokiDjernis/which-offer-brings-customers-back.git
cd which-offer-brings-customers-back
pip install -r requirements.txt
jupyter notebook analysis.ipynb
```

You need Python 3.11 or newer. The notebook works right away, because the results are included.

To start from the raw data, follow the [data page](data/README.md). The test takes a few seconds, the customer types about two minutes, and the four models a few minutes.

## What is in the folder

```
├── analysis.ipynb         start here
├── data/                  the results, and where to find the raw data
├── figures/               the charts
├── slides/                the short version as a PDF
├── src/
│   ├── clean_data.py      from three raw files to clean tables
│   ├── offer_effect.py    the test: with an offer against without one
│   ├── customer_types.py  one offer for everyone, or one for each type
│   ├── who_responds.py    the four models, and what the best one looks at
│   └── charts.py          the charts
└── tests/                 small checks of the analysis
```

## About

Made by **Toki Djernis**, who studies General Management and Analytics at Copenhagen Business School. It grew out of a group project in Big Data Analytics at Audencia Business School in autumn 2026.

I worked with Claude (Anthropic) on the code, the checks, the text and the slides.

This is a student project. It isn't made with or approved by Starbucks, and the name and the logo belong to them.

The code has an [MIT license](LICENSE). I couldn't find a license for the data, so only my results are here, and not the data itself.

The photo is by [parikansh k on Pexels](https://www.pexels.com/photo/starbucks-storefront-at-night-31236798/), used under the [Pexels license](https://www.pexels.com/license/). I cropped it and cut the sign out.

## Reference

Starbucks, & Udacity. (n.d.). *Starbucks Capstone Challenge* [Data set]. Udacity Data Scientist Nanodegree. https://github.com/Nemozone/Starbucks-Project

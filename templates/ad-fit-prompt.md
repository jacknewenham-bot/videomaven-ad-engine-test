# Ad fit prompt (for Gemini)

Send each ad from the broad Ad Library search to Gemini with this prompt. Fill the brackets from the approved building blocks. Save one row per ad in `RUN/research/competitor-ads.csv`.

---

You are sorting ads for a market review. Judge only what the ad shows and says. Don't guess.

Our ideal customer (ICP): [who buys, in one or two lines, from the building blocks]
Our niche: [what we sell and to whom, in one line]

For this ad, answer:
1. fit_icp: Is this ad aimed at the same kind of buyer as our ICP? yes or no.
2. fit_niche: Is it selling something in our niche, or a close substitute our buyers would compare? yes or no.
3. reason: One short sentence on why.

Return JSON only: {"fit_icp": "yes", "fit_niche": "yes", "reason": "..."}

---

Columns for the CSV: `id, advertiser, source, url, text, fit_icp, fit_niche, reason`.
Then run: `python -m engine adfit RUN/research/competitor-ads.csv --named RUN/research/competitors.md --out RUN/research/competitor-ads.md`

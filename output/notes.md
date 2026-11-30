# Notes

Run this file: `python analysis.py`. The same analysis is in `analysis.ipynb` (Run All).

- Start: 2026-11-30 13:56 (UTC+1)
- End: 2026-11-30 14:24 (UTC+1)
- The script reads the original `data/` folder and writes `output/`.

## Decisions

- Dropped 6 identical duplicate shop rows. Divided 12 visitor mixes that were stored as 0–100 by 100. Rescaled every kept mix so the eight shares sum to 1.
- Excluded 4 shops with a blank visitor mix and 5 sales ids with no shop (P99000–P99004). Kept the airport, zero sales months, and true zero shares.
- Grouped shops with k-means on the centered log-ratio of the visitor mix. Zeros were replaced only inside that step, by 65% of the smallest observed positive share. Tried 2–8 groups and kept the silhouette peak, which was 5. A count within 0.02 of the peak would have lost to the smaller count.
- Brand shares use September–November, with units added across months first. Each shop counts once.
- Spearman correlations use the cleaned 0–1 shares, not the log-ratio. A log of one share would not change the ranking, and the log-ratio would mix the other segments into the number.
- BDI uses the brief's formula. max|ρ| is the largest absolute correlation in the whole segment × brand table.
- Fit uses the brief's formula on the same 0–1 shares. Zones are equal-count thirds of fit. Inside the top third, AURORA share at or above that third's median is CORE; below it is ATTACKABLE.
- The top 20 attackable shops are ranked by fit × monthly visitors.
- Stability: 1000 bootstrap redraws of shops, with replacement. 1000 redraws had a defined correlation. The check re-ranks AURORA's eight correlations. The BDI scale uses one divisor for every segment, so it does not change that ranking.

## How AI was used

An assistant in Cursor was used to turn the brief into a plan, then to implement each step after the decision was stated. The data issues, the choice of five groups, the use of raw shares in the correlation, and the ranking of attackable shops were reviewed against the brief rather than accepted as a default.

Example prompts:

1. Read the briefing and write an action plan before any code. Lock the data decisions and explain them in plain language.
2. Explain every term you use, such as k-means, silhouette, and Spearman, in a few sentences, including why that method was chosen.
3. Do the work in the brief's order: data check, shop groups, brand index, then activation zones. Stop after each step and explain the result.

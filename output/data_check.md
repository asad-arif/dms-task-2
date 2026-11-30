# A. Data check

Decisions below are applied before any clustering or correlation.
Shops used from here on: **796** (806 master rows, 800 shop ids, minus 4 shops with a blank visitor mix).

| # | Issue | What we found | Decision | Why |
|---|---|---|---|---|
| 1 | Repeated shop records | 6 shop ids appear twice, and the two copies are identical: P10994, P11568, P11862, P12758, P13339, P13829. 806 rows, 800 real shops. | Fix | Drop the extra copy so a shop is never counted twice. |
| 2 | Visitor mix stored as percentages | 12 shops have shares that add up to about 100 instead of 1: P11057, P11974, P12198, P12611, P12695, P13052, P13360, P14011, P14144, P14235, P14312, P14949. Every other complete mix adds up to about 1. No row sits between the two scales. | Fix | Divide those rows by 100. They are the same kind of number as the rest, written in the wrong unit. |
| 3 | Shares miss 1 by a rounding error | After the percentage fix, complete mixes add up to between 0.9998 and 1.0002. | Fix | Divide each row by its own sum so the eight shares add up to exactly 1. The largest change is 0.02 percent. Grouping shops treats the eight shares as one recipe, so the recipe has to be complete. |
| 4 | Visitor mix completely blank | 4 shops have all eight shares empty: P10000, P10672, P12114, P13262. Monthly visitors are filled in (2254, 2899, 6722, 4821). | Exclude | Who visits is the thing we are studying. Filling the blanks in would invent it. These shops are left out of grouping, correlations, fit, and zones, and they are named here so the removal is visible. |
| 5 | Sales for unknown shops | P99000, P99001, P99002, P99003, P99004 appear in sales only. 180 rows, 7,264 units, and no shop record or visitor mix. | Exclude | With no visitors and no location they cannot be grouped or scored. |
| 6 | A visitor share is exactly zero | 39 cells in 38 shops, after the blank rows are set aside. | Keep | A zero can be real: that group was not seen at the shop. The shares used for correlations and fit stay zero. Grouping uses a logarithm, and the log of zero is undefined, so only inside that step each zero is swapped for a tiny share taken from the other shares in the same shop. |
| 7 | Airport coded as district 0, with very large sales | P10042 is the only airport. Its district is 0, while every other shop is in districts 1–23. Its busiest month is 5,950 units. The typical brand-month across all sales is about 29 units. | Keep | District 0 means the airport, which is outside Vienna's 23 districts. High sales fit an airport. Each shop counts once, and the brand figures we use are shares of that shop's own sales, so this shop does not outweigh the others. |
| 8 | A few other shops sell far more than usual | 9 further shops have a month of 500 units or more (the highest single month among them is 920 at P14459). Shop types and districts are valid, and each has a visitor mix. | Keep | Footfall and sales vary by location. These rows are large, and they are not broken. |
| 9 | Some brand-months sold nothing | 944 rows have 0 units, spread across 290 shops. There are no negative units. Every shop in the sales file has all 6 brands in all 6 months, once each. | Keep | Zero means nothing sold. It is not a missing row. |

## Also checked, and left as they are

- Each brand belongs to one manufacturer throughout: AURORA and NORDWIND to the client, COBALT and BELMONT to competitor A, FALCON to competitor B, GRANITE to competitor C.
- Sales cover June–November 2026. Brand shares later use September–November only, because that is the window the brief names.
- No sales key (shop, month, brand) is repeated.
- No visitor share is negative.
- Coordinates sit in the Vienna region (latitude about 48.11–48.26, longitude about 16.26–16.57).

# B. Shop groups by visitor mix

796 shops are grouped on who visits, not on what they sell. AURORA's average share is attached afterwards so each group can be read in business terms.

## Pre-processing

The eight visitor shares are one recipe: they sum to 1, so a bigger student slice is always a smaller slice of someone else. Ordinary distance counts that same swap twice. Each shop is therefore rewritten with the centered log-ratio: the log of each share, minus the average of those eight logs. Distance between shops is then the distance between recipes (Aitchison distance).

Thirty-eight shops have a share of exactly zero, and the log of zero is undefined. Only inside this step, each zero is replaced by 0.0061 (65% of the smallest share that was actually observed, which is above zero). The shop's other shares are scaled down so the recipe still sums to 1. Correlations and the fit score keep the original zero.

## How many groups

K-means places each shop with the nearest group center in that recipe space. The number of groups is the silhouette peak for 2 through 8 groups. Silhouette measures how tight a group is and how far it sits from the others, from −1 to 1. If another count lands within 0.02 of the peak, the smaller count is kept, so the groups stay easy to tell apart.

| Groups | Silhouette | Smallest group |
|---|---|---|
| 2 | 0.3760 | 315 |
| 3 | 0.3264 | 148 |
| 4 | 0.3671 | 135 |
| 5 | 0.4112 | 132 |
| 6 | 0.4067 | 20 |
| 7 | 0.4108 | 12 |
| 8 | 0.3730 | 9 |

The highest silhouette is 0.4112 at 5 groups. Also within 0.02: 6 groups (silhouette 0.4067, smallest group 20), 7 groups (silhouette 0.4108, smallest group 12). The rule keeps the smaller count, which is 5.

Group numbers are size order: group 1 is the largest. K-means assigns arbitrary labels, so those labels are replaced.

## One line each

A segment is named in the line when its share is at least 4 percentage points above the average shop. AURORA's share is the shop's September–November units of AURORA divided by all units at that shop, then averaged inside the group. Each shop counts once. Across all 796 shops that average is 9.1%.

- Group 1: 205 shops, visitor mix close to the citywide average, with no segment ahead by 4 points or more; average AURORA share 4.9%.
- Group 2: 176 shops, led by suburban families (28.4%) and seniors (17.0%); average AURORA share 1.2%.
- Group 3: 147 shops, led by budget workers (29.0%) and commuters (19.0%); average AURORA share 0.7%.
- Group 4: 136 shops, led by students and young urbans (26.2%) and the night-life crowd (23.1%); average AURORA share 12.2%.
- Group 5: 132 shops, led by premium urbanites (28.8%), young professionals (17.5%), and the night-life crowd (16.2%); average AURORA share 32.5%.

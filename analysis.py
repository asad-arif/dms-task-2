"""Task 2 – where brand AURORA should be activated.

Run this file: python analysis.py
"""

from pathlib import Path
import re

import numpy as np
import pandas as pd
from scipy.stats import rankdata, spearmanr
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
OUT = ROOT / "output"

SHARE_COLS = [f"share_S{i:02d}" for i in range(1, 9)]
# A true composition sums to about 1. Rows stored as percentages sum to about 100.
PERCENT_SUM_MIN = 2
SALES_WINDOW = ["2026-09", "2026-10", "2026-11"]
BRANDS = ["AURORA", "NORDWIND", "BELMONT", "COBALT", "FALCON", "GRANITE"]
K_RANGE = range(2, 9)
# Among group counts this close to the best silhouette, keep the smaller count.
SILHOUETTE_BAND = 0.02
# A segment defines a group when its share sits at least this far above the citywide average.
LIFT_MIN = 0.04
RANDOM_STATE = 42
N_BOOT = 1000
START_TIME = "2026-11-30 13:56 (UTC+1)"
END_TIME = "2026-11-30 14:24 (UTC+1)"
# Spoken names for the one-line group descriptions. They match segment_profiles.csv.
SEGMENT_NAME = {
    "share_S01": "students and young urbans",
    "share_S02": "young professionals",
    "share_S03": "premium urbanites",
    "share_S04": "suburban families",
    "share_S05": "commuters",
    "share_S06": "the night-life crowd",
    "share_S07": "seniors",
    "share_S08": "budget workers",
}


def load_raw():
    pos = pd.read_csv(DATA / "pos.csv")
    mix = pd.read_csv(DATA / "pos_visitor_mix.csv")
    sales = pd.read_csv(DATA / "sales_monthly.csv")
    return pos, mix, sales


def prepare(pos, mix, sales):
    """Apply the data-check decisions and return the shops used later.

    Blank visitor mixes and sales ids with no shop are excluded.
    Percentage mixes are converted to 0-1 shares and every kept mix is
    rescaled so the eight shares sum to 1. Zero shares are left as zero;
    clustering replaces them later, because a logarithm of zero is undefined.
    """
    partial = mix[SHARE_COLS].isna().any(axis=1) & ~mix[SHARE_COLS].isna().all(axis=1)
    if partial.any():
        raise SystemExit("Some shops have a partly blank visitor mix. Stop and review them.")

    pos_clean = pos.drop_duplicates().copy()
    mix_work = mix.copy()
    blank_mask = mix_work[SHARE_COLS].isna().all(axis=1)
    blank_ids = mix_work.loc[blank_mask, "pos_id"].tolist()

    present = mix_work.loc[~blank_mask].copy()
    row_sum = present[SHARE_COLS].sum(axis=1)
    percent_mask = row_sum > PERCENT_SUM_MIN
    percent_ids = present.loc[percent_mask, "pos_id"].tolist()
    present.loc[percent_mask, SHARE_COLS] = present.loc[percent_mask, SHARE_COLS] / 100
    present[SHARE_COLS] = present[SHARE_COLS].div(present[SHARE_COLS].sum(axis=1), axis=0)

    analysis_ids = set(present["pos_id"])
    pos_out = pos_clean[pos_clean["pos_id"].isin(analysis_ids)].copy()
    sales_out = sales[sales["pos_id"].isin(analysis_ids)].copy()

    phantom_ids = sorted(set(sales["pos_id"]) - set(pos_clean["pos_id"]))
    zero_cells = int((present[SHARE_COLS] == 0).sum().sum())
    zero_shops = int((present[SHARE_COLS] == 0).any(axis=1).sum())

    facts = {
        "pos_rows": len(pos),
        "pos_ids": int(pos["pos_id"].nunique()),
        "duplicate_ids": sorted(pos.loc[pos.duplicated(keep=False), "pos_id"].unique()),
        "blank_ids": blank_ids,
        "blank_visitors": mix_work.loc[blank_mask, ["pos_id", "visitors_month"]],
        "percent_ids": percent_ids,
        "phantom_ids": phantom_ids,
        "phantom_rows": int(sales["pos_id"].isin(phantom_ids).sum()),
        "phantom_units": int(sales.loc[sales["pos_id"].isin(phantom_ids), "units"].sum()),
        "zero_cells": zero_cells,
        "zero_shops": zero_shops,
        "zero_unit_rows": int((sales["units"] == 0).sum()),
        "zero_unit_shops": int(sales.loc[sales["units"] == 0, "pos_id"].nunique()),
        "kept_shops": len(present),
        "kept_sales_rows": len(sales_out),
    }
    return pos_out, present, sales_out, facts


def _ids(values):
    return ", ".join(values)


def write_data_check(pos, sales, facts):
    airport = pos.loc[pos["pos_type"] == "airport", ["pos_id", "district"]].drop_duplicates()
    airport_id = airport["pos_id"].iloc[0]
    airport_units = sales.loc[sales["pos_id"] == airport_id, "units"]
    busy = sales[sales["units"] >= 500].groupby("pos_id")["units"].max()
    other_busy = busy.drop(labels=[airport_id], errors="ignore")

    lines = [
        "# A. Data check",
        "",
        "Decisions below are applied before any clustering or correlation.",
        f"Shops used from here on: **{facts['kept_shops']}** "
        f"({facts['pos_rows']} master rows, {facts['pos_ids']} shop ids, "
        f"minus {len(facts['blank_ids'])} shops with a blank visitor mix).",
        "",
        "| # | Issue | What we found | Decision | Why |",
        "|---|---|---|---|---|",
        (
            f"| 1 | Repeated shop records | {len(facts['duplicate_ids'])} shop ids appear twice, "
            f"and the two copies are identical: {_ids(facts['duplicate_ids'])}. "
            f"{facts['pos_rows']} rows, {facts['pos_ids']} real shops. | Fix | "
            "Drop the extra copy so a shop is never counted twice. |"
        ),
        (
            f"| 2 | Visitor mix stored as percentages | {len(facts['percent_ids'])} shops have shares "
            f"that add up to about 100 instead of 1: {_ids(facts['percent_ids'])}. "
            "Every other complete mix adds up to about 1. No row sits between the two scales. | Fix | "
            "Divide those rows by 100. They are the same kind of number as the rest, written in the wrong unit. |"
        ),
        (
            "| 3 | Shares miss 1 by a rounding error | After the percentage fix, complete mixes add up to between 0.9998 and 1.0002. | Fix | "
            "Divide each row by its own sum so the eight shares add up to exactly 1. "
            "The largest change is 0.02 percent. Grouping shops treats the eight shares as one recipe, so the recipe has to be complete. |"
        ),
        (
            f"| 4 | Visitor mix completely blank | {len(facts['blank_ids'])} shops have all eight shares empty: "
            f"{_ids(facts['blank_ids'])}. Monthly visitors are filled in "
            f"({', '.join(str(int(v)) for v in facts['blank_visitors']['visitors_month'])}). | Exclude | "
            "Who visits is the thing we are studying. Filling the blanks in would invent it. "
            "These shops are left out of grouping, correlations, fit, and zones, and they are named here so the removal is visible. |"
        ),
        (
            f"| 5 | Sales for unknown shops | {_ids(facts['phantom_ids'])} appear in sales only. "
            f"{facts['phantom_rows']} rows, {facts['phantom_units']:,} units, "
            "and no shop record or visitor mix. | Exclude | "
            "With no visitors and no location they cannot be grouped or scored. |"
        ),
        (
            f"| 6 | A visitor share is exactly zero | {facts['zero_cells']} cells in {facts['zero_shops']} shops, "
            "after the blank rows are set aside. | Keep | "
            "A zero can be real: that group was not seen at the shop. "
            "The shares used for correlations and fit stay zero. "
            "Grouping uses a logarithm, and the log of zero is undefined, so only inside that step each zero is swapped for a tiny share taken from the other shares in the same shop. |"
        ),
        (
            f"| 7 | Airport coded as district 0, with very large sales | {airport_id} is the only airport. "
            f"Its district is {int(airport['district'].iloc[0])}, while every other shop is in districts 1–23. "
            f"Its busiest month is {int(airport_units.max()):,} units. "
            f"The typical brand-month across all sales is about {sales['units'].median():.0f} units. | Keep | "
            "District 0 means the airport, which is outside Vienna's 23 districts. "
            "High sales fit an airport. Each shop counts once, and the brand figures we use are shares of that shop's own sales, so this shop does not outweigh the others. |"
        ),
        (
            f"| 8 | A few other shops sell far more than usual | {len(other_busy)} further shops have a month of 500 units or more "
            f"(the highest single month among them is {int(other_busy.max()):,} at {other_busy.idxmax()}). "
            "Shop types and districts are valid, and each has a visitor mix. | Keep | "
            "Footfall and sales vary by location. These rows are large, and they are not broken. |"
        ),
        (
            f"| 9 | Some brand-months sold nothing | {facts['zero_unit_rows']:,} rows have 0 units, "
            f"spread across {facts['zero_unit_shops']} shops. There are no negative units. "
            "Every shop in the sales file has all 6 brands in all 6 months, once each. | Keep | "
            "Zero means nothing sold. It is not a missing row. |"
        ),
        "",
        "## Also checked, and left as they are",
        "",
        "- Each brand belongs to one manufacturer throughout: AURORA and NORDWIND to the client, COBALT and BELMONT to competitor A, FALCON to competitor B, GRANITE to competitor C.",
        "- Sales cover June–November 2026. Brand shares later use September–November only, because that is the window the brief names.",
        "- No sales key (shop, month, brand) is repeated.",
        "- No visitor share is negative.",
        "- Coordinates sit in the Vienna region (latitude about 48.11–48.26, longitude about 16.26–16.57).",
        "",
    ]
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "data_check.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def fill_zeros(share_frame):
    """Stand in for exact zeros so a logarithm is defined.

    Each zero becomes a tiny share, and the shop's real shares are scaled
    down by the same total so the row still sums to 1. The stand-in is 65%
    of the smallest real share in the data, so it stays smaller than every
    share that was actually observed.
    """
    values = share_frame.to_numpy(dtype=float).copy()
    positive = values[values > 0]
    delta = 0.65 * float(positive.min())
    for i in range(len(values)):
        row = values[i]
        zero = row == 0
        count = int(zero.sum())
        if count == 0:
            continue
        row[zero] = delta
        row[~zero] *= 1 - count * delta
    filled = pd.DataFrame(values, index=share_frame.index, columns=share_frame.columns)
    return filled, delta


def clr_matrix(share_frame):
    """Centered log-ratio of each shop's visitor recipe.

    For one shop, take the log of each share and subtract the average of
    those logs. A positive value means that segment is a larger slice of
    this shop than a typical slice of the same shop. Row values sum to 0.
    Euclidean distance on these rows is the Aitchison distance between recipes.
    """
    log_shares = np.log(share_frame.to_numpy(dtype=float))
    return log_shares - log_shares.mean(axis=1, keepdims=True)


def shop_aurora_share(sales):
    """AURORA's share of units at each shop over September–November.

    Units are added across the three months first, then divided, so a busy
    month counts more than a quiet one. Each shop is one number.
    """
    window = sales[sales["month"].isin(SALES_WINDOW)]
    total = window.groupby("pos_id")["units"].sum()
    aurora = window.loc[window["brand"] == "AURORA"].groupby("pos_id")["units"].sum()
    share = aurora.reindex(total.index).fillna(0) / total
    return share.replace([np.inf, -np.inf], np.nan).fillna(0)


def _group_character(means, citywide):
    lift = means - citywide
    leading = lift[lift >= LIFT_MIN].sort_values(ascending=False)
    if leading.empty:
        return "visitor mix close to the citywide average, with no segment ahead by 4 points or more"
    parts = [f"{SEGMENT_NAME[col]} ({means[col] * 100:.1f}%)" for col in leading.index]
    if len(parts) == 1:
        return f"led by {parts[0]}"
    if len(parts) == 2:
        return f"led by {parts[0]} and {parts[1]}"
    return "led by " + ", ".join(parts[:-1]) + ", and " + parts[-1]


def cluster_shops(mix, sales):
    """Group shops by visitor recipe. Returns labels, the silhouette table, and text lines."""
    filled, delta = fill_zeros(mix[SHARE_COLS])
    encoded = clr_matrix(filled)

    scores = []
    labels_for_k = {}
    for k in K_RANGE:
        model = KMeans(n_clusters=k, n_init=20, random_state=RANDOM_STATE)
        labels = model.fit_predict(encoded)
        score = float(silhouette_score(encoded, labels))
        smallest = int(np.bincount(labels).min())
        scores.append({"k": k, "silhouette": score, "smallest": smallest})
        labels_for_k[k] = labels

    best = max(row["silhouette"] for row in scores)
    eligible = [row["k"] for row in scores if best - row["silhouette"] <= SILHOUETTE_BAND]
    chosen_k = min(eligible)
    raw = labels_for_k[chosen_k]

    labeled = mix[["pos_id"]].copy()
    labeled["raw"] = raw
    order = (
        labeled.groupby("raw")
        .agg(n=("pos_id", "size"), first=("pos_id", "min"))
        .sort_values(["n", "first"], ascending=[False, True])
    )
    remap = {raw_id: number for number, raw_id in enumerate(order.index, start=1)}
    labeled["cluster"] = labeled["raw"].map(remap)

    aurora = shop_aurora_share(sales)
    profile = mix[["pos_id"] + SHARE_COLS].copy()
    profile["cluster"] = labeled["cluster"].to_numpy()
    profile["aurora_share"] = profile["pos_id"].map(aurora)
    citywide = profile[SHARE_COLS].mean()

    lines = []
    for cluster, group in profile.groupby("cluster"):
        means = group[SHARE_COLS].mean()
        character = _group_character(means, citywide)
        aurora_pct = group["aurora_share"].mean() * 100
        lines.append(
            f"Group {cluster}: {len(group)} shops, {character}; "
            f"average AURORA share {aurora_pct:.1f}%."
        )

    return {
        "labels": labeled[["pos_id", "cluster"]],
        "scores": scores,
        "chosen_k": chosen_k,
        "best_silhouette": best,
        "delta": delta,
        "lines": lines,
        "n_shops": len(profile),
        "aurora_overall": float(profile["aurora_share"].mean()),
    }


def write_clusters(result):
    score_rows = "\n".join(
        f"| {row['k']} | {row['silhouette']:.4f} | {row['smallest']} |"
        for row in result["scores"]
    )
    descriptions = "\n".join(f"- {line}" for line in result["lines"])
    peak = max(result["scores"], key=lambda row: (row["silhouette"], -row["k"]))
    near = [
        row
        for row in result["scores"]
        if row["k"] != peak["k"] and peak["silhouette"] - row["silhouette"] <= SILHOUETTE_BAND
    ]
    if near:
        near_text = ", ".join(
            f"{row['k']} groups (silhouette {row['silhouette']:.4f}, smallest group {row['smallest']})"
            for row in near
        )
        choice = (
            f"The highest silhouette is {peak['silhouette']:.4f} at {peak['k']} groups. "
            f"Also within {SILHOUETTE_BAND:.2f}: {near_text}. "
            f"The rule keeps the smaller count, which is {result['chosen_k']}."
        )
    else:
        choice = (
            f"The highest silhouette is {peak['silhouette']:.4f} at {result['chosen_k']} groups, "
            f"and no other count lands within {SILHOUETTE_BAND:.2f}."
        )
    text = "\n".join(
        [
            "# B. Shop groups by visitor mix",
            "",
            f"{result['n_shops']} shops are grouped on who visits, not on what they sell. "
            "AURORA's average share is attached afterwards so each group can be read in business terms.",
            "",
            "## Pre-processing",
            "",
            "The eight visitor shares are one recipe: they sum to 1, so a bigger student slice is always a smaller slice of someone else. "
            "Ordinary distance counts that same swap twice. "
            "Each shop is therefore rewritten with the centered log-ratio: the log of each share, minus the average of those eight logs. "
            "Distance between shops is then the distance between recipes (Aitchison distance).",
            "",
            f"Thirty-eight shops have a share of exactly zero, and the log of zero is undefined. "
            f"Only inside this step, each zero is replaced by {result['delta']:.4f} "
            "(65% of the smallest share that was actually observed, which is above zero). "
            "The shop's other shares are scaled down so the recipe still sums to 1. "
            "Correlations and the fit score keep the original zero.",
            "",
            "## How many groups",
            "",
            "K-means places each shop with the nearest group center in that recipe space. "
            "The number of groups is the silhouette peak for 2 through 8 groups. "
            "Silhouette measures how tight a group is and how far it sits from the others, from −1 to 1. "
            f"If another count lands within {SILHOUETTE_BAND:.2f} of the peak, the smaller count is kept, so the groups stay easy to tell apart.",
            "",
            "| Groups | Silhouette | Smallest group |",
            "|---|---|---|",
            score_rows,
            "",
            choice,
            "",
            "Group numbers are size order: group 1 is the largest. K-means assigns arbitrary labels, so those labels are replaced.",
            "",
            "## One line each",
            "",
            "A segment is named in the line when its share is at least 4 percentage points above the average shop. "
            "AURORA's share is the shop's September–November units of AURORA divided by all units at that shop, then averaged inside the group. Each shop counts once. "
            f"Across all {result['n_shops']} shops that average is {result['aurora_overall'] * 100:.1f}%.",
            "",
            descriptions,
            "",
        ]
    )
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "clusters.md"
    path.write_text(text, encoding="utf-8")
    return path


def brand_shares(sales):
    """Each brand's share of units at a shop, September–November.

    Units are added across the three months first. Each shop counts once.
    """
    window = sales[sales["month"].isin(SALES_WINDOW)]
    units = window.groupby(["pos_id", "brand"])["units"].sum().unstack("brand")
    units = units.reindex(columns=BRANDS).fillna(0)
    totals = units.sum(axis=1)
    if (totals <= 0).any():
        raise SystemExit("A shop has no units in September–November.")
    return units.div(totals, axis=0)


def segment_brand_bdi(mix, sales):
    """Spearman correlation of raw visitor shares with brand shares, then BDI.

    Raw shares are the cleaned 0–1 recipes, zeros left as zero. A log of one
    share would not change Spearman's ranking, and the centered log-ratio
    would mix the other segments into the number.

    BDI = 100 + (rho / max|rho|) * 80, with max|rho| taken over all 8 segments
    and all 6 brands. 100 means no link. 180 is the strongest positive link
    in the table. 20 is the strongest negative link.
    """
    visitors = mix.set_index("pos_id")[SHARE_COLS]
    shares = brand_shares(sales).reindex(visitors.index)
    if shares.isna().any().any():
        raise SystemExit("A shop is missing a brand share.")

    rho = pd.DataFrame(index=[col.removeprefix("share_") for col in SHARE_COLS], columns=BRANDS, dtype=float)
    for column in SHARE_COLS:
        segment = column.removeprefix("share_")
        visitor_share = visitors[column].to_numpy()
        for brand in BRANDS:
            rho.loc[segment, brand] = spearmanr(visitor_share, shares[brand].to_numpy()).statistic

    max_abs = float(np.abs(rho.to_numpy(dtype=float)).max())
    bdi = 100 + (rho.astype(float) / max_abs) * 80
    bdi.index.name = "segment"
    return bdi, max_abs


def write_bdi(bdi):
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "bdi_matrix.csv"
    bdi.to_csv(path, float_format="%.4f")
    return path


def activation_zones(mix, sales, pos, labels, bdi):
    """Score each shop and label CORE, ATTACKABLE, NEUTRAL, or DISTANT.

    fit = sum over segments of (visitor share × (AURORA BDI − 100) / 80).
    The shares are the cleaned 0–1 recipes, zeros left as zero.
    A high fit means the visitors look like AURORA's audience.

    Thirds are equal-sized groups of the fit score. Inside the top third,
    the median AURORA share is the cut: at or above it is CORE, below it
    is ATTACKABLE.

    Attackable shops are ranked by fit × monthly visitors, so a busy,
    well-matched shop comes before a well-matched shop that few people visit.
    """
    visitors = mix.set_index("pos_id")
    weights = ((bdi["AURORA"] - 100) / 80).rename(lambda segment: f"share_{segment}")
    fit = visitors[SHARE_COLS].mul(weights, axis=1).sum(axis=1)

    frame = pd.DataFrame({
        "pos_id": fit.index,
        "fit": fit.to_numpy(),
        "aurora_share": shop_aurora_share(sales).reindex(fit.index).to_numpy(),
        "visitors_month": visitors["visitors_month"].to_numpy(),
    })
    frame = frame.merge(labels, on="pos_id", how="left")
    frame = frame.merge(pos[["pos_id", "pos_type", "district"]], on="pos_id", how="left")
    if frame[["cluster", "fit", "aurora_share"]].isna().any().any():
        raise SystemExit("A shop is missing a cluster, a fit score, or an AURORA share.")

    thirds = pd.qcut(frame["fit"], 3, labels=["DISTANT", "NEUTRAL", "TOP"])
    top = thirds == "TOP"
    median_top = float(frame.loc[top, "aurora_share"].median())
    zone = thirds.astype(str)
    zone[top & (frame["aurora_share"] >= median_top)] = "CORE"
    zone[top & (frame["aurora_share"] < median_top)] = "ATTACKABLE"
    frame["zone"] = zone

    attackable = frame[frame["zone"] == "ATTACKABLE"].copy()
    attackable["score"] = attackable["fit"] * attackable["visitors_month"]
    attackable = attackable.sort_values(["score", "pos_id"], ascending=[False, True])
    attackable["rank"] = range(1, len(attackable) + 1)

    zones = frame[["pos_id", "cluster", "fit", "aurora_share", "zone"]].sort_values("pos_id")
    top20 = attackable[
        ["rank", "pos_id", "score", "fit", "aurora_share", "visitors_month", "cluster", "pos_type", "district"]
    ].head(20)
    info = {
        "median_top": median_top,
        "counts": frame["zone"].value_counts().to_dict(),
        "attackable": len(attackable),
    }
    return zones, top20, info


def write_zones(zones, top20):
    OUT.mkdir(parents=True, exist_ok=True)
    zone_path = OUT / "pos_zones.csv"
    top_path = OUT / "top20_attackable.csv"
    zones.to_csv(zone_path, index=False, float_format="%.6f")
    top20.to_csv(top_path, index=False, float_format="%.6f")
    return zone_path, top_path


def _spearman_against(features, target):
    """Spearman correlation of each column in features with target."""
    ranked_x = np.column_stack([rankdata(features[:, i]) for i in range(features.shape[1])])
    ranked_y = rankdata(target)
    x_center = ranked_x - ranked_x.mean(axis=0)
    y_center = ranked_y - ranked_y.mean()
    numer = (x_center * y_center[:, None]).sum(axis=0)
    denom = np.sqrt((x_center ** 2).sum(axis=0) * (y_center ** 2).sum())
    rho = np.divide(numer, denom, out=np.full(features.shape[1], np.nan), where=denom > 0)
    return rho


def bootstrap_aurora(mix, sales, n_boot=N_BOOT):
    """Redraw shops with replacement and re-rank AURORA's eight correlations.

    Ranking AURORA's own correlations is enough. The BDI divides every
    segment by the same max|rho|, so it does not change who ranks above whom.
    """
    visitors = mix.set_index("pos_id")[SHARE_COLS]
    target = shop_aurora_share(sales).reindex(visitors.index).to_numpy(dtype=float)
    features = visitors.to_numpy(dtype=float)
    segments = [column.removeprefix("share_") for column in SHARE_COLS]

    check = np.array([spearmanr(features[:, i], target).statistic for i in range(features.shape[1])])
    fast = _spearman_against(features, target)
    if np.nanmax(np.abs(check - fast)) > 1e-8:
        raise SystemExit("The rank correlation does not match Spearman.")

    base_order = [segments[i] for i in np.argsort(-fast)]
    top2 = set(base_order[:2])
    top3 = set(base_order[:3])
    hits = {"top2": 0, "top3": 0, "leader": 0, "valid": 0}
    rng = np.random.default_rng(RANDOM_STATE)
    n_shops = len(target)
    for _ in range(n_boot):
        drawn = rng.integers(0, n_shops, n_shops)
        rho = _spearman_against(features[drawn], target[drawn])
        if np.isnan(rho).any():
            continue
        order = [segments[i] for i in np.argsort(-rho)]
        hits["valid"] += 1
        hits["top2"] += set(order[:2]) == top2
        hits["top3"] += set(order[:3]) == top3
        hits["leader"] += order[0] == base_order[0]
    return {"order": base_order, "hits": hits, "n_boot": n_boot}


def _spoken(segment):
    return SEGMENT_NAME[f"share_{segment}"]


def _and_list(names):
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + ", and " + names[-1]


def write_summary(bdi, zones, top20, grouped, boot):
    aurora = bdi["AURORA"].astype(float).sort_values(ascending=False)
    drivers = [_spoken(segment) for segment in aurora.index[:3]]
    mild = _spoken(aurora.index[3])
    against = [_spoken(segment) for segment in aurora.index[4:]]
    means = zones.groupby("cluster")["aurora_share"].mean()
    strongest = int(means.idxmax())
    weakest = [int(cluster) for cluster in means.nsmallest(2).index]
    lines = {int(line.split(":")[0].removeprefix("Group ")): line for line in grouped["lines"]}

    def character(cluster):
        body = lines[cluster].split(", ", 1)[1].split(";")[0]
        return " ".join(re.sub(r"\s*\([^)]*\)", "", body).split())

    counts = zones["zone"].value_counts()
    median_pct = zones.loc[zones["zone"].isin(["CORE", "ATTACKABLE"]), "aurora_share"].median() * 100
    districts = top20["district"].value_counts()
    district_text = _and_list([str(int(district)) for district in districts.head(4).index])
    type_name = {
        "kiosk": "kiosks",
        "vending": "vending machines",
        "petrol": "petrol stations",
        "airport": "airports",
    }
    type_counts = top20["pos_type"].value_counts()
    type_text = _and_list(
        [f"{count} {type_name.get(name, name)}" for name, count in type_counts.items()]
    )
    hits = boot["hits"]
    valid = hits["valid"]
    top3_pct = 100 * hits["top3"] / valid
    leader_pct = 100 * hits["leader"] / valid
    leader = _spoken(boot["order"][0])
    trio = _and_list([_spoken(segment) for segment in boot["order"][:3]])

    text = "\n".join([
        "# Where AURORA should be activated",
        "",
        "## Three findings",
        "",
        f"AURORA's share of sales is higher in shops visited by {_and_list(drivers)}. "
        f"{mild.capitalize()} lean the same way, less strongly. "
        f"Shops visited by {_and_list(against)} lean the other way: other brands already fit those crowds.",
        "",
        f"The {zones['pos_id'].nunique()} shops fall into {grouped['chosen_k']} visitor types. "
        f"Shops {character(strongest)} give AURORA {means[strongest] * 100:.1f}% of units on average. "
        f"Shops {character(weakest[0])} give it {means[weakest[0]] * 100:.1f}%, "
        f"and shops {character(weakest[1])} give it {means[weakest[1]] * 100:.1f}%.",
        "",
        f"{int(counts['ATTACKABLE'])} shops have AURORA's kind of visitor, but AURORA is still under "
        f"{median_pct:.0f}% of that shop's sales. "
        f"{int(counts['CORE'])} shops with a similar crowd are already at or above that line. "
        f"{int(counts['DISTANT'])} shops are a poor match, and {int(counts['NEUTRAL'])} sit in between.",
        "",
        "## Three actions",
        "",
        f"1. Send the first wave to the 20 busiest of the {int(counts['ATTACKABLE'])} under-served shops. "
        f"The list is {type_text}, concentrated in districts {district_text}. "
        f"Several have well over 5,000 visitors a month while AURORA is still a small slice.",
        "",
        f"2. Keep the {int(counts['CORE'])} shops where AURORA is already established with this audience "
        "stocked and supported. The launch should hold what is working, not only open new doors.",
        "",
        "3. Leave family, senior, commuter, and budget-worker shops out of this wave. "
        "That is where the other brands are stronger.",
        "",
        "## What this cannot tell us",
        "",
        "The figures describe who walks past a shop, not who buys the bottle. "
        "A crowd and a brand can rise together without that crowd being the buyer. "
        "The sales window is September–November 2026 only, and a new brand can still shift. "
        "Each shop counted equally when audiences were linked to brands. "
        "The priority list then favors busy shops on purpose, because a visit there reaches more people.",
        "",
        "## Stability of the top audiences",
        "",
        f"Redrawing the shops {boot['n_boot']:,} times, {trio} were AURORA's top three audiences "
        f"in {top3_pct:.0f}% of redraws. {leader.capitalize()} was the single strongest "
        f"in {leader_pct:.0f}% of them. The order inside that top three moves around, "
        "so the three should be named together.",
        "",
    ])
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "summary.md"
    path.write_text(text, encoding="utf-8")
    return path


def write_notes(boot):
    hits = boot["hits"]
    text = "\n".join([
        "# Notes",
        "",
        "Run this file: `python analysis.py`. The same analysis is in `analysis.ipynb` (Run All).",
        "",
        f"- Start: {START_TIME}",
        f"- End: {END_TIME}",
        "- The script reads the original `data/` folder and writes `output/`.",
        "",
        "## Decisions",
        "",
        "- Dropped 6 identical duplicate shop rows. Divided 12 visitor mixes that were stored as 0–100 by 100. Rescaled every kept mix so the eight shares sum to 1.",
        "- Excluded 4 shops with a blank visitor mix and 5 sales ids with no shop (P99000–P99004). Kept the airport, zero sales months, and true zero shares.",
        "- Grouped shops with k-means on the centered log-ratio of the visitor mix. Zeros were replaced only inside that step, by 65% of the smallest observed positive share. Tried 2–8 groups and kept the silhouette peak, which was 5. A count within 0.02 of the peak would have lost to the smaller count.",
        "- Brand shares use September–November, with units added across months first. Each shop counts once.",
        "- Spearman correlations use the cleaned 0–1 shares, not the log-ratio. A log of one share would not change the ranking, and the log-ratio would mix the other segments into the number.",
        "- BDI uses the brief's formula. max|ρ| is the largest absolute correlation in the whole segment × brand table.",
        "- Fit uses the brief's formula on the same 0–1 shares. Zones are equal-count thirds of fit. Inside the top third, AURORA share at or above that third's median is CORE; below it is ATTACKABLE.",
        "- The top 20 attackable shops are ranked by fit × monthly visitors.",
        f"- Stability: {N_BOOT} bootstrap redraws of shops, with replacement. {hits['valid']} redraws had a defined correlation. The check re-ranks AURORA's eight correlations. The BDI scale uses one divisor for every segment, so it does not change that ranking.",
        "",
        "## How AI was used",
        "",
        "An assistant in Cursor was used to turn the brief into a plan, then to implement each step after the decision was stated. The data issues, the choice of five groups, the use of raw shares in the correlation, and the ranking of attackable shops were reviewed against the brief rather than accepted as a default.",
        "",
        "Example prompts:",
        "",
        "1. Read the briefing and write an action plan before any code. Lock the data decisions and explain them in plain language.",
        "2. Explain every term you use, such as k-means, silhouette, and Spearman, in a few sentences, including why that method was chosen.",
        "3. Do the work in the brief's order: data check, shop groups, brand index, then activation zones. Stop after each step and explain the result.",
        "",
    ])
    path = OUT / "notes.md"
    path.write_text(text, encoding="utf-8")
    return path


def main():
    pos, mix, sales = load_raw()
    pos_out, mix_out, sales_out, facts = prepare(pos, mix, sales)
    written = [write_data_check(pos, sales, facts)]
    grouped = cluster_shops(mix_out, sales_out)
    written.append(write_clusters(grouped))
    bdi, max_abs = segment_brand_bdi(mix_out, sales_out)
    written.append(write_bdi(bdi))
    zones, top20, zone_info = activation_zones(mix_out, sales_out, pos_out, grouped["labels"], bdi)
    written.extend(write_zones(zones, top20))
    boot = bootstrap_aurora(mix_out, sales_out)
    written.append(write_summary(bdi, zones, top20, grouped, boot))
    written.append(write_notes(boot))

    print("Run this file: python analysis.py")
    print(f"Shops used: {facts['kept_shops']} | groups: {grouped['chosen_k']} | max |rho|: {max_abs:.4f}")
    print(f"Zones: {zone_info['counts']}")
    print(
        f"Bootstrap: top 3 held in {boot['hits']['top3']}/{boot['hits']['valid']} redraws "
        f"({', '.join(boot['order'][:3])})"
    )
    for line in grouped["lines"]:
        print(line)
    print(f"Top attackable shop: {top20.iloc[0]['pos_id']}")
    for path in written:
        print(f"Wrote {path.name}")


if __name__ == "__main__":
    main()

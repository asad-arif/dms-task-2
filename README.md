# Task 2 – Micro-Marketing Analysis: Where Should Brand AURORA Be Activated?

**Time box:** 90–120 minutes of work. Please note your start and end time.
**Tools:** Python (pandas, numpy, scikit-learn, scipy, …) or R. Notebook or scripts, your choice. AI assistants are allowed.
**Afterwards:** a 15-minute call in which you present your results and explain your decisions.

---

## 1. Context

Our client is a consumer-goods manufacturer (`manufacturer = CLIENT`). Its brand **AURORA** launched recently and is growing. The marketing team asks:

> *"Which consumer segments drive AURORA, and which points of sale (POS) should we prioritize for activation?"*

We measure the visitor mix at each POS from anonymized, aggregated GPS movement data. Each POS has a share of visitors in each of **8 consumer segments** (S01–S08). Combined with sales data, this lets us link segments to brands.

All data is synthetic demo data for the region of Vienna.

## 2. The data (`data/`)

| File | Content |
|---|---|
| `pos.csv` | POS master data: `pos_id`, `pos_type`, `district`, coordinates |
| `pos_visitor_mix.csv` | Visitor share per segment (`share_S01` … `share_S08`) and monthly visitors per POS |
| `sales_monthly.csv` | Units sold per POS × month × brand, June–November 2026, for 6 brands (2 CLIENT, 4 competitors) |
| `segment_profiles.csv` | Short description of each segment |

The data comes from several sources and is not perfectly clean. Check it before you analyze it.

## 3. Tasks

Work through the list in order. **You are not expected to finish everything.** We care more about sound reasoning than about completeness.

### Must

**A. Data check**
List the issues you find. For each one, state your decision (fix, exclude or keep) and why. A short table is enough.

**B. POS segmentation**
Cluster the POS by their visitor mix.
- The visitor mix is a set of shares that sum to 1. Consider what that means for distances and correlations, and pre-process accordingly.
- Choose the number of clusters and justify your choice.
- Describe each cluster in one line, including the average AURORA share.

**C. Segment–brand affinity**
1. For each brand, compute its **share of total units per POS** over September–November.
2. For every segment × brand pair, compute the Spearman correlation **ρ** between the segment's visitor share and the brand's share across POS. Say whether you used raw or transformed shares.
3. Convert ρ into a **Brand Dominance Index**:

   `BDI = 100 + (ρ / max|ρ|) × 80`

   Here max|ρ| is the largest absolute ρ across **all** brands and segments.
4. Which segments drive AURORA, and which work against it?

**D. Activation zones for AURORA**
1. Compute a **fit score** per POS: `fit = Σ_s share_s × (BDI_s,AURORA − 100) / 80`
2. Classify each POS:
   - **CORE**: fit in the top third, and AURORA share at or above the median share *of that top third*
   - **ATTACKABLE**: fit in the top third, and AURORA share below that median
   - **NEUTRAL**: fit in the middle third
   - **DISTANT**: fit in the bottom third
3. Rank the ATTACKABLE POS and pick the **top 20**. Explain in one or two sentences how you ranked them.

**Management summary**
Half a page for the client's marketing manager, who is not technical:
- 3 key findings
- 3 recommended actions
- the main caveats, i.e. what this analysis cannot tell us

### Should

**E. Robustness:** How stable is the finding "segments X and Y are the top drivers of AURORA"? Use a bootstrap or a comparable method. One or two sentences are enough.

## 4. What to hand in

A zip file containing:

| File | Content |
|---|---|
| Notebook or scripts | Must run from top to bottom on the original `data/` folder. Say in one line which file to run. |
| `output/data_check.md` | Your table from A |
| `output/bdi_matrix.csv` | 8 rows (`segment` = S01…S08) × 6 brand columns with the BDI values |
| `output/pos_zones.csv` | One row per POS used in the analysis: `pos_id, cluster, fit, aurora_share, zone` |
| `output/top20_attackable.csv` | `rank, pos_id, score` plus any columns you find useful |
| `output/summary.md` | The management summary, plus your result for E if you did it |
| `output/notes.md` | Start and end time, your main decisions and assumptions, and how you used AI tools (2–3 example prompts) |

## 5. How we evaluate

| Area | What we look for |
|---|---|
| Data handling | Issues found, decisions transparent, no silent data loss |
| Methodology | Pre-processing that fits the data type, a justified choice of k, correct index computation |
| Interpretation | Plausible, concise conclusions that separate correlation from causation |
| Communication | A management summary that a non-expert understands |
| Working style | Structured approach, effective and critical use of AI tools |

Questions are welcome at any time. Email us, just as you would ask a project lead.

Good luck!

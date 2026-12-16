# Planning for Rajasthan’s daily peak under asymmetric costs

On 713 measured days in 2021–2022, the empirical quantile plan had the lowest simulated penalty of the three strategies at every tested cost ratio. Its advantage over persistence ranged from 0.95% at equal penalties to 59.35% at ten times the penalty for insufficient capacity. Higher plans also left more excess capacity. This is an exploratory replay on previously studied development data.

## What does a planning error cost?

Let Q be planned capacity and D the reported peak load met, both in MW. One day represents one peak event. Co is the penalty for one excess MW and Cu the penalty for one insufficient MW, each in abstract cost units (CU) per MW per event.

    Cost(Q, D) = Co × max(Q − D, 0) + Cu × max(D − Q, 0)

Only the positive gap counts. If Q is 100 MW above the peak and Co is 1, the penalty is 100 CU. If Q is 100 MW below the peak and Cu is 5, the penalty is 500 CU. Planning exactly the peak costs zero under this simplified loss. The model omits the cost of procuring the matched portion.

## Why a quantile?

Imagine adding a tiny amount to the plan. When the peak is already below the plan, each extra MW adds Co. When the peak is above it, each extra MW avoids Cu. Write F(Q) for the probability that the peak is at or below Q. For a continuous distribution, the expected change in cost per added MW is

    Co × F(Q) − Cu × (1 − F(Q)).

If this is negative, adding capacity lowers expected cost. If positive, adding capacity raises it. The balance occurs when

    (Co + Cu) × F(Q) = Cu
    q = F(Q) = Cu / (Cu + Co).

A quantile is the load value where the cumulative share reaches q. With discrete scenarios the share can jump across q. Take the first sorted load at which the share reaches or exceeds q. This minimises loss for those equally weighted scenarios. It cannot guarantee the lowest penalty tomorrow.

At equal penalties q is 50%, the median. For ratios 2, 5 and 10 the targets are 66.67%, 83.33% and 90.91%. The median of past signed errors can differ from zero, so even the median plan can differ from persistence.

## Historical replay

The [prespecified protocol](../docs/economic_protocol.md) fixes Co at 1 and varies Cu. The central plan copies the last available original peak. The reserve plan multiplies it by 1.05, an illustrative buffer. The quantile plan adds each available signed error (original peak minus its earlier forecast) to the current central forecast and takes the chosen quantile, floored at zero MW. Signed errors preserve direction, which absolute interval widths discard.

At 6 PM IST on the previous day, original reports through two days before the target are assumed available. Actual historical arrival times are unknown. Each day uses the 365 calendar days ending at that cutoff, with at least 30 observable errors. This assumes recent errors represent future uncertainty. New reports enter only as they become eligible. Released quality-controlled peaks are used for scoring alone.

Of 730 calendar dates, 17 lacked a measured peak. All remaining dates qualified for all three plans. The five-model comparison needed complete additional features and used 628 dates. This replay needs only persistence and its past errors. The 2023–2024 period and live trial are excluded.

## Results

Each capacity gap averages all 713 dates, counting zero on the opposite side. Exceedance means D strictly greater than Q. Relative cost is 100 times total penalty divided by the central plan’s total at the same ratio. Compare strategies within each ratio because the penalty changes between groups.

| Cu/Co | Plan | Total CU | Mean excess MW | Mean insufficient MW | Exceeded | Relative cost |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Central | 426,012.0 | 292.5 | 305.0 | 56.52% | 100.00% |
| 1 | Reserve | 572,033.9 | 714.2 | 88.1 | 19.07% | 134.28% |
| 1 | Quantile | 421,982.0 | 332.4 | 259.4 | 51.05% | 99.05% |
| 2 | Central | 643,449.0 | 292.5 | 305.0 | 56.52% | 100.00% |
| 2 | Reserve | 634,869.9 | 714.2 | 88.1 | 19.07% | 98.67% |
| 2 | Quantile | 558,070.0 | 464.5 | 159.1 | 34.22% | 86.73% |
| 5 | Central | 1,295,760.0 | 292.5 | 305.0 | 56.52% | 100.00% |
| 5 | Reserve | 823,377.9 | 714.2 | 88.1 | 19.07% | 63.54% |
| 5 | Quantile | 782,763.0 | 714.2 | 76.7 | 17.95% | 60.41% |
| 10 | Central | 2,382,945.0 | 292.5 | 305.0 | 56.52% | 100.00% |
| 10 | Reserve | 1,137,557.9 | 714.2 | 88.1 | 19.07% | 47.74% |
| 10 | Quantile | 968,677.0 | 928.0 | 43.1 | 10.24% | 40.65% |

The fixed buffer illustrates why counting exceedances alone can mislead. With equal penalties it cut exceedances from 403 to 136 days but raised cost by 34.28%. At a ratio of 5 the reserve and quantile plans had almost identical average excess, yet the quantile plan reduced mean insufficiency from 88.1 to 76.7 MW. At a ratio of 10 the quantile plan left 928.0 MW of average excess to reduce mean insufficiency to 43.1 MW. These different ratios express different preferences. The study cannot determine which preference is right for a utility.

## Limits and reproduction

The recorded peak measures supplied power. Supply constraints may hide additional demand. A peak above the hypothetical plan does not establish a shortage or outage. Daily peaks give no duration or hourly energy profile, and the simulation uses no energy conversion, actual tariffs, dispatch constraints or financial savings. The small equal-cost advantage could change in a new period. Independent prospective evidence would be needed for an operational claim.

After preparing the electricity calendar, run `python scripts/11_economic_simulation.py` to regenerate the [full results](economic_simulation.csv). The excess and insufficiency penalty columns give Co and Cu in CU per MW per event. Run `python -m pytest -q tests/test_economics.py` for the mathematical and timing checks.

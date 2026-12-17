# DRAFT LAB — current-year pro draft data

## Data file
- `pro_stats_current.json` is the season-independent snapshot consumed by the site.
- The sync script reads OP.GG's current-year league catalog and queries its public `ListChampionStatisticsBySerieId` GraphQL operation for every series registered in the current year.
- EWC, Worlds and MSI include all stages listed under their OP.GG series. LCK and LPL include all current-year series/splits listed by OP.GG.
- GitHub Actions checks OP.GG every 30 minutes. The browser checks the published snapshot every 10 minutes and offers a manual refresh button.
- The current year is derived automatically; the stats tabs are generated from the published snapshot, so the selector rolls forward when OP.GG adds the next season.

## Metrics
- Pick rate, ban rate, pick+ban presence, pick count, ban count, and win rate are calculated from OP.GG's series-level champion statistics.
- Pick rate = picks / total games. Ban rate = ban actions / total games; it can exceed 100% when both teams ban the same champion in a game.
- The combined meta averages each of EWC, Worlds, MSI, LCK, and LPL's pick and ban rates with equal event weight, so the regional leagues' larger samples do not completely overwhelm international events.
- Combined pick and ban counts are sums across included series; the displayed combined rates are equal-weight event averages, not counts divided by the combined game total.
- The first-pick score is a transparent rules-based ranking using pro pick/ban priority, win rate, role flexibility, team-composition gaps, and current patch changes. It is not a trained machine-learning model or a guarantee of match outcomes.

## Coverage caveats
- Coverage follows the series and tournament stages currently registered in OP.GG's league catalog. A missing or delayed OP.GG series will not appear until the catalog exposes it.
- The dataset contains champion-level aggregates, not every match's 20-step draft log, player-by-player pick history, or lane matchup win rates.
- If an OP.GG request fails or returns an incomplete response, the sync keeps the last good snapshot rather than publishing partial numbers.
- Pro tournament statistics are not mixed with solo-queue statistics.

## Source pages
- https://esports.op.gg/ewc/stats/champion
- https://esports.op.gg/worlds/stats/champion
- https://esports.op.gg/msi/stats/champion
- https://esports.op.gg/lck/stats/champion
- https://esports.op.gg/lpl/stats/champion
- https://esports.op.gg/lpl/schedules?year=2026&month=7

## Other boundaries
- Riot Games and OP.GG do not endorse this fan-made tool.

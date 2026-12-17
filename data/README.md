# DRAFT LAB — current-year pro draft data

## Data file
- `pro_stats_current.json` is the season-independent snapshot consumed by the site.
- The sync script derives the year from UTC, reads the OP.GG Esports champion-stat pages for EWC, Worlds, MSI, LCK, and LPL, and writes the current-year data to this file.
- GitHub Actions checks OP.GG every 30 minutes. The browser checks the published snapshot every 10 minutes and offers a manual refresh button.

## Metrics
- Pick rate, ban rate, pick+ban presence, pick count, ban count, and win rate are retained from OP.GG when available.
- The combined meta averages each available event/league's pick and ban rates with equal event weight, so LCK/LPL's larger samples do not completely overwhelm international events.
- Combined pick and ban counts are sums across the included pages; the displayed combined rates are equal-weight event averages, not counts divided by the combined game total.
- The first-pick score is a transparent rules-based ranking using pro pick/ban priority, win rate, role flexibility, team-composition gaps, and current patch changes. It is not a trained machine-learning model or a guarantee of match outcomes.

## Coverage caveat
- OP.GG's champion-stat pages can open on one selected stage or split rather than the full event. The snapshot records that scope instead of presenting it as a complete annual total.
- The current 2026 snapshot uses EWC Group B, Worlds Play-In, MSI Play-In, and the current OP.GG stats views for LCK and LPL. These are useful current samples, but they do not represent every stage of EWC/Worlds/MSI or every split of LCK/LPL.
- When a full champion table cannot be parsed, the sync may fall back to the league's top-five pick/ban summary. Missing rates remain blank; the app does not invent percentages.
- Failed or partially rendered pages do not replace the last good snapshot.

## Source pages
- https://esports.op.gg/ewc/stats/champion
- https://esports.op.gg/worlds/stats/champion
- https://esports.op.gg/msi/stats/champion
- https://esports.op.gg/lck/stats/champion
- https://esports.op.gg/lpl/stats/champion
- https://esports.op.gg/lpl/schedules?year=2026&month=7

## Other boundaries
- Pro tournament statistics are not mixed with solo-queue statistics.
- The dataset contains champion-level aggregates, not every match's 20-step draft log, player-by-player pick history, or lane matchup win rates.
- Riot Games and OP.GG do not endorse this fan-made tool.

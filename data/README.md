# DRAFT LAB — 2026 pro draft data

## Files
- `pro_stats_current.json`: current-year OP.GG Esports champion pick/ban snapshot for EWC, Worlds, MSI, LCK, and LPL. The sync job updates it every 30 minutes and the app reads this season-independent path.

## Worlds 2026
- 98 games, 46 series, 19 teams.
- Event window: 2026-10-15 to 2026-11-14.
- Sources: GGEZ / Leaguepedia aggregation and Liquipedia champion statistics.
- Pick rate = picks / games. Ban rate = bans / games. Win rate = wins / picks.
- If a source did not expose a champion's ban count in the captured table, the field is null and the UI displays an em dash.

## LCK 2026
- 502 games in the season snapshot; latest game listed by the source was 2026-09-13.
- Published rounded pick, ban and win rates are retained from the cited sources. They are not recalculated from rounded percentages.

## Important limitations
- This is a dated snapshot, not a live API feed. The site displays its update date and links to original sources.
- This file contains champion-level aggregates. It does not yet contain every individual match's 20-step draft log, player-by-player pick history, or lane matchup win rates.
- Do not combine solo-queue statistics from LOL.PS with professional tournament statistics. They answer different questions.
- Tactical champion profiles in the site are rules-based tags inspired by the two referenced draft-analysis videos; they are not trained model outputs or official Riot statistics.

## Sources
- https://ggez.gg/worlds/in-numbers
- https://liquipedia.net/leagueoflegends/World_Championship/2026/Statistics
- https://liquipedia.net/leagueoflegends/LCK/2026/Statistics
- https://www.nerfplz.com/lol-pro-meta/lck/
- https://esportsvalue.com/en/meta?league=LCK&year=2026
- https://oracleselixir.com/tools/downloads
- https://lol.ps/statistics
- https://youtu.be/fM71MWz2My0
- https://youtu.be/ulzO6KivA0g

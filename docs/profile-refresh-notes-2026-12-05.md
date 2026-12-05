# Profile refresh maintenance notes

2026-12-05 — Notes from inspection of the existing profile generator and published snapshot. These are maintenance observations, not claims of completed test runs.

- The existing README layout and visual assets remain the design baseline.

- The scheduled workflow runs at minute 17 of each UTC hour; GitHub may delay scheduled jobs.

- The same workflow supports manual dispatch from the Actions page.

- Pushes to README.md, docs/**, scripts/**, tests/**, or the workflow file on master trigger regeneration.

- The profile-cards concurrency group cancels older in-progress runs when a newer run starts.

- The workflow checks out master with complete history, then rebases generated changes before pushing.

- Generated card commits are authored by github-actions[bot]; they must not be assumed to increase the account owner's contribution count.

- The generator prefers METRICS_TOKEN and falls back to GITHUB_TOKEN. Private contribution visibility depends on token access and account settings.

- Contribution timestamps are interpreted using UTC dates in the custom cards; the current day is allowed to remain unfinished.

- The inspected snapshot at 2026-12-05 19:19 UTC reported 607 lifetime commits and 660 contributions for 2026. These are baseline figures, not live results.

- That same snapshot reported 18 stars, 23 pull requests, 12 issues and 16 public repositories.

- The baseline snapshot reported a current streak of 0, a longest streak of 33 days, and 56 active days.

- The inspected snapshot contains 366 dated records from 2025-12-05 through 2026-12-05.

- The baseline calendar records 3 contributions on December 2, 15 on December 3, and zero on December 4 and 5.

- Lifetime commit counts are retrieved by the generator's all_time_activity function; annual contributions are queried separately from GitHub.

- The existing activity curve starts on September 26, 2026. Keep that historical anchor when refreshing the curve.

- The activity SVG uses its existing 900 × 280 canvas; the verifier checks those dimensions.

- The generated heatmap uses the most recent 365 UTC dates and excludes future calendar padding.

- The offline verifier enforces the existing five-color heatmap palette, preserving visual continuity.

- The longest streak is a run of consecutive active UTC dates; the current streak starts from today or yesterday, depending on activity.

- The recent activity card totals contributions for today, the trailing seven days, and the trailing 31 days. These totals are not commit-only counts.

- Language percentages use the summed language byte counts from included repositories, excluding the generator's ignored languages.

- Featured project cards use repository descriptions, primary languages, star counts and fork counts from GitHub.

- The existing profile-view snapshot retains the last good value if the upstream view counter is unavailable.

- The README image version parameters use the first 12 hexadecimal characters of each generated SVG's SHA-256 digest.

- The external streak service URL is versioned using the local streak and stats SVG contents plus the UTC date.

- The workflow runs unit tests, refreshes profile views, generates cards, and audits the published assets before committing any changes.

- The offline verifier rejects active script content, embedded HTML and event-handler attributes in the required generated SVG cards.

- After a successful run, inspect assets/activity-data.json for its timestamp, current counters and today's contribution count; compare against the live GitHub calendar if indexing is delayed.

- The refresh is complete only when the workflow succeeds and the generated snapshot is verified. Preserve the existing README structure, theme, layout, card dimensions and project ordering; do not manually inflate metrics.

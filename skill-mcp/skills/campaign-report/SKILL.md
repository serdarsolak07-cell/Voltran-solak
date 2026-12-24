---
name: campaign-report
description: "Cross-platform performance report with blended KPIs (spend, conversions, CPA, ROAS). Calls each connected ad platform and GA4, normalizes monetary values, outputs a blended report."
disable-model-invocation: true
user-invocable: true
allowed-tools: google_ads_list_campaigns, google_ads_get_campaign, google_ads_get_report, google_ads_query, meta_ads_list_campaigns, meta_ads_get_insights, meta_ads_campaign_insights, tiktok_ads_list_campaigns, tiktok_ads_get_report, linkedin_ads_list_campaigns, linkedin_ads_get_analytics, ga4_run_report, ga4_conversions, ga4_traffic_sources, ga4_top_pages
argument-hint: "[7d|14d|30d|mtd] [--format md|csv|html]"
model: sonnet
source: pandaos
---

# Cross-Platform Campaign Performance Report

## STEP 1: PARSE ARGUMENTS

Parse the user's input for two parameters:

**Period** (first positional arg, default `7d`): `7d`, `14d`, `30d`, `mtd` (month-to-date), or any `Nd`.

**Format** (`--format`, default `md`): `md` (markdown tables), `csv`, or `html` (inline-styled).

Compute concrete `startDate`/`endDate` in `YYYY-MM-DD`. Also resolve platform-specific date formats:
- Google Ads GAQL: `LAST_7_DAYS`, `LAST_30_DAYS`, `THIS_MONTH`, or custom range via `google_ads_query`
- Meta: `last_7d`, `last_14d`, `last_30d`, `this_month`
- TikTok / LinkedIn: concrete `YYYY-MM-DD` start/end
- GA4: relative (`7daysAgo`, `30daysAgo`) or concrete dates; endDate = `today`

## STEP 2: DATA COLLECTION

Pull data from each platform in parallel. If a platform errors (not connected / not authenticated), skip it gracefully. Track which platforms returned data vs skipped.

**Google Ads** -- Call `google_ads_get_report` with `level: "campaign"` and the GAQL date range. If customerId is unknown, call `google_ads_list_campaigns` first to discover it. Extract per-campaign: impressions, clicks, cost_micros, conversions, conversions_value.

**Meta Ads** -- Call `meta_ads_get_insights` with the ad account objectId and Meta date preset. If objectId is unknown, call `meta_ads_list_campaigns` first. Extract: impressions, clicks, spend, actions (look for `offsite_conversion.fb_pixel_purchase` or `lead` for conversions), action_values (revenue).

**TikTok Ads** -- Call `tiktok_ads_get_report` with `level: "campaign"` and concrete dates. Extract: spend, impressions, clicks, conversions, cost_per_conversion.

**LinkedIn Ads** -- Call `linkedin_ads_get_analytics` with `pivotBy: "CAMPAIGN"` and concrete dates. Extract: impressions, clicks, costInLocalCurrency (cents), externalWebsiteConversions, leads.

**GA4** -- Call `ga4_conversions` and `ga4_traffic_sources` with the property ID and resolved dates. These provide cross-reference data for Step 6.

## STEP 3: NORMALIZATION

Normalize all monetary values to display currency:

| Platform     | Raw unit | Conversion          |
|--------------|----------|---------------------|
| Google Ads   | micros   | `raw / 1,000,000`   |
| Meta Ads     | cents    | `raw / 100`         |
| LinkedIn Ads | cents    | `raw / 100`         |
| TikTok Ads   | standard | no conversion       |

Round currency to 2 decimals, percentages to 2 decimals, integers to whole numbers. Treat `0`/`null` conversions as 0 (never divide by zero). If a platform has no revenue data, set ROAS to `N/A`.

## STEP 4: BLENDED KPIs

Calculate aggregate metrics across all platforms that returned data:

| KPI              | Formula                                    |
|------------------|--------------------------------------------|
| Total Spend      | sum(spend)                                 |
| Total Impressions| sum(impressions)                           |
| Total Clicks     | sum(clicks)                                |
| Blended CTR      | (total clicks / total impressions) * 100   |
| Blended CPM      | (total spend / total impressions) * 1000   |
| Blended CPC      | total spend / total clicks                 |
| Total Conversions| sum(conversions)                           |
| Blended CPA      | total spend / total conversions            |
| Total Revenue    | sum(revenue)                               |
| Blended ROAS     | total revenue / total spend                |

If a denominator is 0, show `N/A`. Show ROAS as `Nx` (e.g., `3.42x`). Currency with `$` prefix, 2 decimals.

## STEP 5: PER-PLATFORM BREAKDOWN

Build a table sorted by spend descending, with a **Total** row at the bottom:

| Platform | Spend | Impressions | Clicks | CTR | Conversions | CPA | Revenue | ROAS |

Only include platforms that returned data. Use commas for thousands, `$` for currency, `%` for CTR. Show `--` for unavailable Revenue/ROAS.

## STEP 6: GA4 CROSS-REFERENCE

Compare platform-reported conversions vs GA4-attributed conversions. Use `ga4_traffic_sources` data to match paid traffic: `sessionMedium` in (`cpc`, `paid`, `ppc`, `paidsocial`) and `sessionSource` maps to each platform (google, facebook/instagram, tiktok, linkedin).

Build a comparison table:

| Source | Platform Conversions | GA4 Conversions | Delta | Delta % |

Flag any row where `|Delta %| > 20%` with a warning. Add a note that discrepancies are expected due to differing attribution models (platform click-through vs GA4 last-click).

If GA4 is not connected, skip this section and state: "GA4 not connected -- attribution cross-reference unavailable."

## STEP 7: FORMAT OUTPUT

Render the full report in the requested format with this structure:

1. **Executive Summary** (3 bullets from Step 8)
2. **Blended Performance** (key-value KPI list)
3. **Per-Platform Breakdown** (table from Step 5)
4. **GA4 Attribution Cross-Reference** (table from Step 6)
5. **Notes** -- platforms included/skipped, period, timestamp, normalization applied

**CSV**: output platform table as CSV with headers, then a blank line, then GA4 cross-ref as a second CSV block.

**HTML**: use `<table>` with inline styles -- `border-collapse: collapse`, `padding: 8px 12px; border-bottom: 1px solid #e5e7eb` on cells, `background: #f9fafb` on headers, `font-weight: 600` on totals row, red (`#dc2626`) on negative deltas, green (`#16a34a`) on ROAS > 1.

## STEP 8: EXECUTIVE SUMMARY

Write 3 bullets placed at the TOP of the output:

1. **Top-line**: total spend, total conversions, blended CPA. E.g., "Spent $12,450 across 4 platforms generating 342 conversions at a blended CPA of $36.40."
2. **Top win**: best platform/campaign by CPA or ROAS. E.g., "Meta Ads delivered the lowest CPA at $22.10 with a 4.2x ROAS."
3. **Top concern**: worst performer, any CPA > blended average, or significant GA4 attribution gap. E.g., "LinkedIn CPA ($89.20) is 2.4x the blended average." If nothing is concerning, say "No significant underperformers identified."

Use concrete numbers. If only one platform, reference campaigns instead of platforms.

## ANOMALY DETECTION

Auto-flag the following conditions in the executive summary and per-platform breakdown. Do not wait for the user to ask — surface these proactively.

| Flag Condition | Threshold | Severity |
|---------------|-----------|----------|
| CTR too low | CTR < 0.5% | Warning |
| CPA spike | CPA > 2x blended average | Critical |
| Spend up, conversions flat | Spend +30% vs. prior period, conversions change <5% | Warning |
| Zero conversions with spend | 0 conversions with >$50 spend | Critical — likely broken conversion tracking |
| Metric collapse | Any metric -40% or more vs. prior period | Critical |

For each flagged condition, state the specific campaign and the exact values, not just the label.

## ATTRIBUTION DIFFERENCES

Platform-reported conversions are NOT the same as GA4-attributed conversions. Always state which source is being cited.

**Platform inflation vs. GA4 (typical ranges):**
- **Google Ads**: 15-40% above GA4 due to data-driven attribution and 30-day click lookback
- **Meta Ads**: View-through attribution (7-day click / 1-day view) significantly inflates reported conversions — view-through conversions are not equivalent to click conversions; treat them with a discount
- **TikTok Ads**: Similar view-through inflation to Meta; 7-day click / 1-day view default
- **LinkedIn Ads**: 30-day click / 7-day view; highest view-through ratio of all platforms

When the GA4 cross-reference delta exceeds 20% on any platform, flag it in the executive summary and explain the likely attribution cause. Do not present platform-reported and GA4 numbers as equivalent.

## PLATFORM-SPECIFIC NOTES

**Google Ads**
- Performance Max (PMax) campaigns are black boxes — analysis is campaign-level only, no keyword or placement breakdown available
- Smart Bidding requires 15-30 conversions per month to function correctly; below that threshold, data-driven optimization is unreliable and manual CPC may outperform it
- Brand vs. non-brand spend should be segmented; brand search CPA is structurally lower and inflates blended efficiency

**Meta Ads**
- Campaign Budget Optimization (CBO) distributes budget across ad sets automatically — poor ad sets may still receive spend; analyze at ad set level to find waste
- Creative fatigue moves faster on Meta than other platforms; expect CTR decline within 2-4 weeks on active audiences

**TikTok Ads**
- Higher day-to-day CPA and ROAS variance than Google or Meta is normal — do not act on single-day swings; require 3+ days of consistent trend before recommending changes

**LinkedIn Ads**
- CPCs are structurally 3-10x higher than other platforms for B2B audiences — this is expected, not a problem
- B2B audiences are 80%+ weekday-active; never judge LinkedIn performance on weekend data; compare weekday vs. weekday across periods

## ANTI-PATTERNS

- DO NOT fabricate data. If a tool fails or returns empty, report 0 or skip that platform.
- DO NOT call mutation tools (update_budget, update_status, update_bid). Read-only skill.
- DO NOT prompt the user for IDs. Discover them via list_campaigns tools or use project context.
- DO NOT mix raw and normalized values. All output must be in display currency.
- DO NOT show more than 2 decimal places on currency or percentages.
- DO NOT include UI navigation tools (open, navigate). Text report only.
- DO NOT run ad-level or keyword-level reports. Campaign-level only.

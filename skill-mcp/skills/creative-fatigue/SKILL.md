---
name: creative-fatigue
description: "Scan for creative fatigue signals across all ad platforms: declining CTR, rising frequency, engagement decay. Recommends which creatives need refresh."
disable-model-invocation: true
user-invocable: true
allowed-tools: google_ads_*, meta_ads_*, tiktok_ads_*, linkedin_ads_*
argument-hint: [7d|14d|30d]
model: sonnet
source: pandaos
---

# Creative Fatigue Scanner

Scan all connected ad platforms for creative fatigue signals and produce an actionable report. Silently skip platforms that fail with auth errors.

## Step 1: Parse Arguments

Parse the period argument (default `14d`):

| Period | Meta dateRange | Google dateRange | TikTok/LinkedIn |
|--------|---------------|-----------------|-----------------|
| 7d | `last_7d` | `LAST_7_DAYS` | YYYY-MM-DD start/end |
| 14d | `last_14d` | `LAST_14_DAYS` | YYYY-MM-DD start/end |
| 30d | `last_30d` | `LAST_30_DAYS` | YYYY-MM-DD start/end |

## Step 2: Creative Inventory

Pull ad-level data from each platform. Run calls in parallel where possible.

**Google Ads:** `google_ads_list_campaigns` (status=ENABLED) -> for each campaign `google_ads_list_ad_groups` -> for each ad group `google_ads_list_ads`. Then `google_ads_get_report` at level=ad_group for metrics.

**Meta Ads:** `meta_ads_list_campaigns` (status=ACTIVE) -> for each campaign `meta_ads_list_ad_sets` -> for each ad set `meta_ads_list_ads`. Then `meta_ads_get_insights` per ad with the dateRange for impressions, clicks, CTR, reach, frequency, spend.

**TikTok Ads:** `tiktok_ads_list_campaigns` (status=CAMPAIGN_STATUS_ENABLE) -> `tiktok_ads_list_ad_groups` -> `tiktok_ads_list_ads`. Then `tiktok_ads_get_report` at level=ad with startDate/endDate.

**LinkedIn Ads:** `linkedin_ads_list_campaigns` (filter active) -> `linkedin_ads_list_creatives` per campaign. Then `linkedin_ads_get_analytics` with pivotBy=CREATIVE and start/end dates.

If >50 creatives total, focus on top 20 by spend and note the truncation.

## Step 3: Fatigue Signal Detection

### CTR Decline
Compare creative CTR against campaign average. If daily breakdown available, compare first half vs second half of window.

- **Healthy**: <10% decline | **Watch**: 10-20% | **Fatigued**: 20-40% | **Critical**: >40%

Creatives with CTR below 60% of campaign average are also flagged.

### Frequency Overexposure

| Platform | Type | Watch | Fatigued | Critical |
|----------|------|-------|----------|----------|
| Meta | Image | >2.5 | >3.5 | >5.0 |
| Meta | Video | >2.0 | >3.0 | >4.5 |
| Google | Display | >3.0 | >4.0 | >6.0 |
| TikTok | Video | >2.0 | >2.5 | >3.5 |
| LinkedIn | Sponsored | >3.0 | >4.0 | >6.0 |

Google Search: skip frequency (not meaningful). Calculate as impressions/reach where available; note if unavailable.

### Engagement Rate Decay
Flag if engagement rate is below 50% of campaign best-performer. Check Meta actions/reactions, LinkedIn social engagement, TikTok engagement rate.

## Step 4: TikTok Video Funnel

For TikTok ads, analyze video completion metrics from the report:

- **Hook quality**: >50% impressions -> 2s views = strong; <30% = weak hook
- **Hold quality**: >25% of 2s viewers -> 6s+ = strong; <15% = weak hold
- **Diagnosis**: High impr + low 2s = hook failure. Good 2s + low 6s = early content failure. Good 6s + low completion = content fatigue/too long.

Weight hook/hold failure into the severity score. A creative with failing hook AND declining CTR scores more severely.

## Step 5: Severity Ranking

Weighted composite score (0.0 - 3.0):

| Signal | Weight | 0 (Healthy) | 1 (Watch) | 2 (Fatigued) | 3 (Critical) |
|--------|--------|-------------|-----------|--------------|---------------|
| CTR Decline | 40% | <10% | 10-20% | 20-40% | >40% |
| Frequency | 30% | Below thresh | Watch | Fatigued | Critical |
| Engagement | 20% | Top 50% | 25-50% | Bottom 25% | Bottom 10% |
| Video Funnel | 10% | Strong both | Weak hold | Weak hook | Both weak |

Status mapping: **Healthy** 0-0.7 | **Watch** 0.8-1.4 | **Fatigued** 1.5-2.1 | **Critical** 2.2-3.0

Sort all creatives by severity descending.

## Step 6: Refresh Recommendations

Apply this decision tree for Fatigued/Critical creatives:

- **Critical + frequency above critical threshold** -> **PAUSE**. Audience oversaturated, wasting budget.
- **Critical + CTR decline >40%** -> **NEW CREATIVE**. Exhausted effectiveness; new angle/visual/value prop needed.
- **Fatigued + CTR decline >20% + frequency below watch** -> **REFRESH COPY**. Visual still viable, message is stale. Test new headlines/CTAs.
- **Fatigued + frequency above fatigued threshold** -> **AUDIENCE ROTATION**. Narrow/expand targeting or exclude engaged users.
- **Fatigued + TikTok + hook failure** -> **NEW HOOK**. Re-cut first 3 seconds with stronger visual hook or pattern interrupt.
- **Fatigued + TikTok + hold failure** -> **SHORTEN VIDEO**. Move CTA earlier, tighten pacing in middle section.
- **Default Fatigued** -> **REFRESH COPY + MONITOR** for 3-5 days; escalate to new creative if no CTR recovery.

Watch creatives: note with monitoring recommendation only, no immediate action.

## Performance Ranking

Before analyzing fatigue, rank all creatives by effectiveness to establish the performance baseline.

**Composite Scoring**

With conversions available:
```
Score = CTR_normalized * 0.40 + CPA_inverted_normalized * 0.30 + CVR_normalized * 0.30
```

Without conversions:
```
Score = CTR_normalized * 0.60 + CPC_inverted_normalized * 0.40
```

Normalize each metric to a 0-1 scale across the creative set. For inverse metrics (CPA, CPC), use `1 - (value / max_value)` so lower cost = higher score.

**Verdict Labels**

| Percentile | Verdict |
|------------|---------|
| Top 10% | WINNER |
| Top 25% | STRONG |
| 25th - 75th | AVERAGE |
| 75th - 90th | WEAK |
| Bottom 10% | UNDERPERFORMER |

Present the ranked table with verdict labels before the fatigue analysis. Never pause a WINNER unless it is simultaneously showing CRITICAL fatigue signals — recommend iteration instead.

## A/B Test Interpretation

When multiple variants exist in the same ad group or ad set, interpret them as a structured test.

**Confidence Tiers**

| Confidence | Threshold |
|------------|-----------|
| HIGH | >15% relative difference AND >500 clicks per variant |
| MEDIUM | >10% relative difference AND >200 clicks per variant |
| LOW | Below MEDIUM thresholds — inconclusive, need more data |

Do not declare a winner below MEDIUM confidence. State the minimum additional data needed.

**Learning Extraction Format**

For each completed test, state:
```
Test: [element being tested, e.g. "question hook vs. benefit headline"]
Winner: Variant A / Variant B / Inconclusive
Confidence: HIGH / MEDIUM / LOW
Implication: "[What this result tells you about this audience]"
Apply to: [Which future creatives or platforms should incorporate this learning]
```

Example: "Question headline won by +23% CTR vs. benefit statement — curiosity-driven hooks outperform direct benefit framing for this cold audience. Apply to next TikTok launch."

## Step 7: Report

Output this exact structure:

```
# Creative Fatigue Report
**Period:** {start} to {end} ({period})
**Platforms scanned:** {list}
**Total creatives analyzed:** {count}
**Requiring action:** {fatigued + critical count}
```

### Summary

| Status | Count | % of Total |
|--------|-------|------------|
| Critical | | |
| Fatigued | | |
| Watch | | |
| Healthy | | |

### Action Required (sorted by severity desc)

| # | Platform | Campaign | Ad Name | Status | CTR | CTR Trend | Freq | Score | Recommendation |
|---|----------|----------|---------|--------|-----|-----------|------|-------|----------------|

CTR Trend = e.g. "down 32%". Freq = number or "N/A". Score = 0.0-3.0 with label.

### Watch List

| Platform | Ad Name | CTR | Signal | Note |
|----------|---------|-----|--------|------|

### TikTok Video Funnel (if applicable)

| Ad Name | Impressions | 2s Views | 2s Rate | 6s Views | 6s Rate | Hook | Hold | Diagnosis |
|---------|-------------|----------|---------|----------|---------|------|------|-----------|

### Recommended Actions (Priority Order)

1. **PAUSE** -- {ad} on {platform}: {reason}
2. **NEW CREATIVE** -- {ad} on {platform}: {reason}
3. **REFRESH COPY** -- {ad} on {platform}: {reason}
...

**Notes:** If no creatives are fatigued/critical, report portfolio healthy and suggest proactive refresh every 4-6 weeks. Note any skipped platforms at the bottom.

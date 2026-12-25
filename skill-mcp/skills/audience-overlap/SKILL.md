---
name: audience-overlap
description: "Cross-reference targeting specs across all ad platforms and campaigns. Identify audience cannibalization, estimate wasted spend from overlap, recommend exclusion lists."
disable-model-invocation: true
user-invocable: true
allowed-tools: google_ads_*, meta_ads_*, tiktok_ads_*, linkedin_ads_*, ga4_*
model: sonnet
source: pandaos
---

# Audience Overlap Analysis

Cross-reference targeting specifications across Google Ads, Meta Ads, TikTok Ads, and LinkedIn Ads. Identify audience cannibalization within and across platforms, estimate wasted spend from overlap, and recommend exclusion lists or targeting refinements.

---

## Step 1: Targeting Inventory

Pull the full targeting structure from every connected ad platform. Collect all active campaigns and their targeting-level entities.

### Google Ads

1. Call `google_ads_list_campaigns` with `status: "ENABLED"` to get all active campaigns.
2. For each campaign, call `google_ads_list_ad_groups` to enumerate ad groups.
3. For each ad group, call `google_ads_get_ad_group` to retrieve targeting details (keywords, audiences, demographics, placements).
4. Call `google_ads_list_keywords` for each ad group to get the full keyword list with match types.

Record per ad group:
- Campaign name and ID
- Ad group name and ID
- Keywords (exact, phrase, broad) and negative keywords
- Audience segments (in-market, affinity, custom intent, remarketing lists)
- Demographic targeting (age, gender, household income, parental status)
- Geographic targeting
- Device targeting
- Current spend (from the ad group metrics)

### Meta Ads (Facebook / Instagram)

1. Call `meta_ads_list_campaigns` with `status: "ACTIVE"` to get active campaigns.
2. For each campaign, call `meta_ads_list_ad_sets` to enumerate ad sets.
3. For each ad set, call `meta_ads_get_ad_set` to retrieve the full targeting spec.

Record per ad set:
- Campaign name, ID, and objective
- Ad set name and ID
- Targeting: interests, behaviors, demographics, custom audiences, lookalike audiences
- Age range, gender, locales
- Placements (automatic vs manual, Facebook/Instagram/Audience Network/Messenger)
- Optimization goal and billing event
- Daily or lifetime budget and current spend

### TikTok Ads

1. Call `tiktok_ads_list_campaigns` with `status: "CAMPAIGN_STATUS_ENABLE"` to get active campaigns.
2. For each campaign, call `tiktok_ads_list_ad_groups` to enumerate ad groups.

Record per ad group:
- Campaign name and ID
- Ad group name and ID
- Targeting: interest categories, behavior categories, demographics
- Age range, gender, languages
- Device and OS targeting
- Audience type (custom audiences, lookalike audiences)
- Budget and current spend

### LinkedIn Ads

1. Call `linkedin_ads_list_campaign_groups` to get the top-level groupings.
2. Call `linkedin_ads_list_campaigns` to get all campaigns (optionally filter by group).
3. For each campaign, call `linkedin_ads_get_campaign` to retrieve targeting facets.

Record per campaign:
- Campaign group name
- Campaign name and ID
- Targeting facets: job titles, job functions, industries, company sizes, seniority levels, skills, member groups, schools
- Geographic targeting
- Language targeting
- Audience expansion settings
- Budget and current spend

### Output

Compile a **Targeting Inventory Table** with one row per targeting entity (ad group or ad set) and columns for: platform, campaign, entity name, audience type, key targeting dimensions, monthly spend.

---

## Step 2: Cross-Platform Overlap Detection

Compare targeting across platforms to find audiences being reached by multiple paid channels simultaneously.

### Keyword and Intent Overlap (Google vs LinkedIn)

- Extract all Google Ads keywords (from `google_ads_list_keywords` results).
- Extract LinkedIn campaign targeting facets (job titles, skills, industries).
- Identify keyword-to-facet overlaps: e.g., Google broad match keyword "project management software" overlapping with LinkedIn targeting of "Project Manager" job title + "project management" skill.
- Flag cases where the same user intent is being bid on across both platforms.

### Interest and Behavior Overlap (Meta vs TikTok)

- Extract Meta ad set interest and behavior targeting.
- Extract TikTok ad group interest and behavior categories.
- Map equivalent categories across platforms using these known mappings:
  - Meta "Interests > Technology > Software" ~ TikTok "Interest > App & Software"
  - Meta "Behaviors > Digital activities > Technology early adopters" ~ TikTok "Behavior > App Install"
  - Meta "Interests > Business > Marketing" ~ TikTok "Interest > Business Services"
  - Meta "Interests > Fitness" ~ TikTok "Interest > Sports & Outdoors"
- Score overlap as HIGH (directly equivalent category), MEDIUM (parent category overlap), or LOW (tangential).

### Demographic Overlap (All Platforms)

- Compare age ranges, gender targeting, and geographic targeting across all platforms.
- Identify entities with identical demographic profiles running on multiple platforms.
- Flag broad demographic targeting (e.g., "18-65, all genders") that guarantees cross-platform overlap.

### Audience List Overlap

- Identify custom audience / remarketing lists used across platforms (same CRM uploads, same pixel-based audiences).
- Flag lookalike audiences seeded from the same source across platforms (e.g., Meta 1% lookalike and Google similar audiences from the same customer list).

### Output

Produce an **Overlap Matrix** listing each overlap pair:
- Entity A (platform, campaign, ad group/ad set)
- Entity B (platform, campaign, ad group/ad set)
- Overlap type (keyword, interest, demographic, audience list)
- Overlap severity (HIGH / MEDIUM / LOW)
- Overlapping dimensions (the specific keywords, interests, or demographics)

---

## Step 3: Within-Platform Overlap Detection

Identify campaigns or ad groups cannibalizing each other on the same platform.

### Google Ads Internal Overlap

- Compare keywords across ad groups within the same campaign and across campaigns.
- Flag duplicate exact-match keywords in different ad groups (guaranteed auction self-competition).
- Flag broad-match keywords in one ad group that subsume exact-match keywords in another.
- Identify audience segment overlap between ad groups (e.g., two ad groups both targeting "in-market for CRM software").
- Use `google_ads_get_report` with segmentation by ad group to compare impression share and auction overlap.

### Meta Ads Internal Overlap

- Compare ad set targeting specs within the same campaign and across campaigns.
- Flag ad sets with identical or near-identical interest stacks.
- Identify custom audience overlap (e.g., "Website Visitors 30d" vs "Website Visitors 60d" -- the 30d audience is a subset of 60d).
- Flag broad targeting ad sets (no interests, just demographics) that overlap with narrowly targeted ad sets.
- Check `meta_ads_audience_insights` where available to estimate audience overlap between ad sets.

### TikTok Ads Internal Overlap

- Compare ad group targeting within and across campaigns.
- Flag ad groups with identical interest or behavior targeting.
- Identify overlapping custom or lookalike audiences.

### LinkedIn Ads Internal Overlap

- Compare targeting facets across campaigns.
- Flag campaigns targeting the same job function + seniority combination.
- Identify campaigns where audience expansion is ON that may expand into another campaign's core targeting.

### Output

Produce a **Within-Platform Overlap Table** with:
- Platform
- Entity A (campaign, ad group/ad set)
- Entity B (campaign, ad group/ad set)
- Overlap type
- Severity
- Specific overlapping targeting specs

---

## Step 4: Wasted Spend Estimation

Estimate the dollar amount of wasted spend from audience overlap.

### Methodology

For each overlap pair identified in Steps 2 and 3:

1. **Estimate Overlap Audience Size**
   - If both entities target a broad demographic with specific interests, estimate the intersection as: `min(audience_A, audience_B) * overlap_coefficient`
   - Overlap coefficients by severity:
     - HIGH (identical targeting): 0.70-0.90
     - MEDIUM (partial overlap): 0.30-0.50
     - LOW (tangential): 0.10-0.20

2. **Calculate Overlap Spend**
   - `overlap_spend = (overlap_audience / total_audience_A) * spend_A + (overlap_audience / total_audience_B) * spend_B`
   - The wasted portion is the incremental cost of reaching the same user twice: `wasted = overlap_spend * (1 - 1/frequency)`
   - Use a default frequency estimate of 2.0 for HIGH overlap, 1.5 for MEDIUM, 1.2 for LOW.

3. **Aggregate by Platform Pair**
   - Sum wasted spend for all overlap pairs grouped by platform combination (e.g., Google-Meta, Meta-TikTok, within-Google).

4. **Pull Actual Spend Data**
   - Use `google_ads_get_report` (campaign level, last 30 days) for Google spend figures.
   - Use `meta_ads_get_insights` or `meta_ads_campaign_insights` for Meta spend.
   - Use `tiktok_ads_get_report` (campaign level, last 30 days) for TikTok spend.
   - Use `linkedin_ads_get_analytics` (pivotBy CAMPAIGN, last 30 days) for LinkedIn spend.

### Output

Produce a **Wasted Spend Summary**:
- Total estimated monthly wasted spend across all overlaps
- Breakdown by platform pair
- Top 10 overlap pairs ranked by estimated wasted spend
- Percentage of total ad spend that is estimated waste

---

## Step 5: Exclusion Recommendations

For each identified overlap, recommend a specific action to eliminate or reduce cannibalization.

### Cross-Platform Exclusions

- **CRM-based exclusion lists**: If the same customer list is used for targeting on multiple platforms, recommend designating one platform as the primary channel for that audience and excluding them on others.
- **Platform role assignment**: Based on CPM/CPC efficiency per platform for the overlapping audience, recommend which platform should own that audience. For example, if Meta CPC is $0.80 and LinkedIn CPC is $4.50 for the same B2B audience, recommend concentrating that targeting on Meta and excluding on LinkedIn (unless LinkedIn conversion rate justifies the premium).
- **Sequential targeting**: Instead of parallel targeting across platforms, recommend a sequential strategy: e.g., awareness on TikTok (exclude converters), retargeting on Meta (exclude from TikTok), bottom-funnel on Google (exclude from Meta/TikTok).

### Within-Platform Exclusions

- **Google Ads**:
  - Add negative keywords to prevent ad group cannibalization (specific negatives in the broader ad group).
  - Consolidate duplicate keywords into a single ad group.
  - Use audience exclusions to prevent overlap between prospecting and remarketing campaigns.
- **Meta Ads**:
  - Apply ad set-level audience exclusions (exclude Custom Audience X from ad set Y).
  - Consolidate near-identical ad sets into a single ad set with broader budget.
  - For funnel-stage overlap, exclude lower-funnel audiences from upper-funnel ad sets.
- **TikTok Ads**:
  - Apply audience exclusions at the ad group level.
  - Consolidate overlapping interest targets.
- **LinkedIn Ads**:
  - Narrow targeting facets to create mutual exclusivity (e.g., Campaign A = Director+VP, Campaign B = Manager only).
  - Disable audience expansion on campaigns that already overlap with other campaigns.

### Prioritization

Rank all recommendations by:
1. Estimated monthly savings (from Step 4)
2. Implementation effort (LOW = toggle a setting, MEDIUM = upload exclusion list, HIGH = restructure campaigns)
3. Risk level (LOW = no downside, MEDIUM = may reduce reach, HIGH = may impact conversions)

### Output

Produce an **Action Plan Table** with columns:
- Priority rank
- Platform
- Action description
- Affected entities
- Estimated monthly savings
- Implementation effort
- Risk level

---

## Step 6: GA4 Verification

Use GA4 data to validate whether overlap is actually resulting in duplicate user reach.

### Traffic Source Analysis

1. Call `ga4_traffic_sources` with `startDate: "30daysAgo"` and `endDate: "today"` to get the session breakdown by medium and source.
2. Look for paid traffic from multiple platforms reaching the same property:
   - `cpc` / `google` (Google Ads)
   - `paid_social` / `facebook`, `instagram` (Meta)
   - `paid_social` / `tiktok` (TikTok)
   - `paid_social` / `linkedin` (LinkedIn)

### Multi-Touch Path Analysis

1. Call `ga4_run_report` with:
   - Dimensions: `["sessionSource", "sessionMedium", "sessionCampaignName"]`
   - Metrics: `["sessions", "activeUsers", "conversions", "totalRevenue"]`
   - Date range: last 30 days
   - Order by: `sessions` descending
2. Identify users who arrived via multiple paid channels (same user, different source/medium combinations).

### Conversion Path Overlap

1. Call `ga4_run_report` with:
   - Dimensions: `["sessionSourceMedium", "firstUserSourceMedium"]`
   - Metrics: `["activeUsers", "sessions", "conversions"]`
   - Date range: last 30 days
2. Compare `sessionSourceMedium` (current session) vs `firstUserSourceMedium` (acquisition channel).
3. Flag users whose first touch was on one paid platform but who also have sessions from another paid platform -- these are the overlap users being paid for twice.

### Frequency Validation

1. Call `ga4_run_report` with:
   - Dimensions: `["sessionMedium"]`
   - Metrics: `["sessions", "activeUsers"]`
   - Date range: last 30 days
2. Calculate sessions-per-user per medium. High sessions-per-user on paid channels may indicate the same user being retargeted across platforms.

### Output

Produce a **GA4 Verification Summary**:
- Confirmed cross-platform user overlap count (if identifiable)
- Sessions-per-user by paid channel
- Conversion path analysis showing multi-platform touches
- Whether GA4 data supports or contradicts the overlap estimates from Step 4

---

## Step 7: Final Report

Compile all findings into a structured overlap analysis report.

### Report Structure

```
AUDIENCE OVERLAP ANALYSIS REPORT
Generated: {date}
Analysis Period: Last 30 days

EXECUTIVE SUMMARY
- Total active targeting entities analyzed: {count}
- Cross-platform overlaps detected: {count} ({high} HIGH, {medium} MEDIUM, {low} LOW)
- Within-platform overlaps detected: {count} ({high} HIGH, {medium} MEDIUM, {low} LOW)
- Estimated monthly wasted spend: ${amount} ({percentage}% of total ad spend)
- Top recommendation: {one-liner}

OVERLAP MAP
{For each overlap pair, show: entities, overlap type, severity, estimated waste}

Sorted by estimated wasted spend, descending. Group by:
1. Cross-platform overlaps (Google<>Meta, Google<>LinkedIn, Meta<>TikTok, etc.)
2. Within-platform overlaps (Google internal, Meta internal, etc.)

WASTED SPEND BREAKDOWN
- By platform pair: table with platform_A, platform_B, overlap_count, estimated_waste
- By severity: HIGH/MEDIUM/LOW with totals
- Top 10 costliest overlaps with full detail

ACTION PLAN
{Ranked recommendations table from Step 5}

Quick wins (LOW effort, HIGH savings):
{filtered list}

Strategic changes (HIGH effort, HIGH savings):
{filtered list}

GA4 VALIDATION
{Summary from Step 6}
- Confidence level in overlap estimates: HIGH/MEDIUM/LOW
- Data gaps or caveats

APPENDIX
- Full targeting inventory (Step 1 output)
- Complete overlap matrix (Step 2 output)
- Within-platform overlap details (Step 3 output)
- Methodology notes and assumptions
```

### Formatting Guidelines

- All currency values in the account's native currency.
- Percentages to one decimal place.
- Severity badges: HIGH, MEDIUM, LOW.
- Use tables for structured data, bullet lists for recommendations.
- Include the specific tool calls and data sources used for each finding so the user can verify.

---
name: pricing-strategy
description: "Pricing strategy analysis: value-based pricing, tier design, freemium vs. free trial, anchoring, and competitive benchmarking."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
---

# Pricing Strategy

Analyzes and recommends pricing structure based on customer value, competitive landscape, and business model.

## STEP 1: DEFINE THE CONTEXT

Parse $ARGUMENTS for:
- Product type: SaaS, marketplace, consumer app, professional service
- Target customer segments (SMB, mid-market, enterprise)
- Current pricing (if any)
- Primary competitors

## STEP 2: VALUE-BASED PRICING ANALYSIS

Pricing should reflect the value delivered, not the cost to produce.

Estimate customer value:
- What does the customer currently pay for the problem you solve (alternative solutions, employee time, lost revenue)?
- What is a measurable outcome your best customers achieve (saved hours, increased revenue, reduced costs)?
- What would a customer reasonably pay for that outcome?

Rule of thumb: charge 10-20% of the value you deliver.

## STEP 3: CUSTOMER SEGMENT ANALYSIS

For each target segment:
- **Willingness to pay**: What can they afford? What do they spend on adjacent tools?
- **Decision maker**: Who approves the purchase? What do they optimize for?
- **Buying cycle**: Self-serve vs. sales-led? Annual vs. monthly?
- **Required features**: What is the minimum viable feature set for this segment?

## STEP 4: PRICING MODEL SELECTION

Evaluate the right model for the product:

| Model | When to use |
|-------|-------------|
| Flat rate | Simple product, single customer type |
| Per-seat | Collaboration tools, team usage |
| Usage-based | Infrastructure, API, volume-driven value |
| Tiered | Multiple segments with different needs |
| Freemium | Viral products, self-serve B2C/SMB |

## STEP 5: TIER DESIGN (if tiered)

Design tiers using the "good-better-best" framework:
- **Starter**: Removes the biggest barrier to entry. Not embarrassing to use.
- **Pro**: Where most customers should land. Highest margin tier.
- **Enterprise**: Custom pricing. 3-5x Pro price. Includes SLAs, SSO, admin controls.

Price anchoring: the most expensive tier makes the Pro tier look reasonable.

## STEP 6: FREEMIUM VS. FREE TRIAL

**Freemium**: Works when the product has network effects or viral loops. Risk: feature poverty in free tier gives wrong impression.

**Free trial**: Better when the product has a clear "aha moment" achievable in 14-30 days. Risk: requires strong onboarding.

Recommendation: free trial for B2B, freemium only if the free plan itself drives referrals.

## STEP 7: COMPETITIVE BENCHMARKING

For each competitor, document:
- Price points
- What is included at each tier
- Any pricing page "gotchas" (limits, overages, required annual contract)

Position your pricing: cheaper, premium, or at parity (with differentiated value prop).

## STEP 8: RECOMMENDATION

Output a structured recommendation:
- Recommended pricing model and rationale
- Specific price points per tier
- What features belong in each tier
- Freemium/trial recommendation
- How to test and iterate on pricing

## ANTI-PATTERNS

- Cost-plus pricing (ignores customer value and competition)
- Identical pricing for all customer segments
- Too many tiers (3-4 is the limit — more creates decision paralysis)
- Annual-only pricing without a monthly option (blocks self-serve)
- Not testing: pricing is a hypothesis, run experiments

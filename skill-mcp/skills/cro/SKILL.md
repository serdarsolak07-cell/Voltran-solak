---
name: cro
description: "Conversion rate optimization: audit the funnel, identify drop-off points, prioritize fixes by impact, and write copy/UX improvements."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
---

# Conversion Rate Optimization

Systematic funnel analysis and optimization to increase the percentage of visitors who complete the desired action.

## STEP 1: DEFINE THE FUNNEL

Parse $ARGUMENTS for:
- The conversion goal (signup, purchase, demo booking, trial activation)
- The funnel steps (e.g., landing page → pricing → signup → onboarding)
- Current conversion data if available

## STEP 2: FUNNEL AUDIT

For each step in the funnel, assess:

**Traffic quality**: Are visitors arriving with the right intent? High traffic + low conversion often means wrong audience, not bad page.

**Friction audit**:
- How many form fields? (Fewer = higher conversion)
- How many steps to complete? (Each step loses people)
- How much information is required before value is delivered?
- Is there unnecessary cognitive load (too many choices, confusing copy)?

**Trust signals**:
- Social proof near the CTA (reviews, logos, testimonials)
- Security indicators (SSL, payment icons) on checkout/signup
- Clear privacy policy link where personal data is collected

**Value clarity**:
- Is the value proposition clear within 5 seconds of landing?
- Does the CTA match the intent of the page (sign up vs. learn more)?
- Is the price/commitment barrier visible and justified?

## STEP 3: IDENTIFY DROP-OFF POINTS

Rank funnel steps by:
- Drop-off rate (highest drop-off = highest impact to fix)
- Volume (pages with most traffic have the most leverage)
- Fixability (some drop-off is normal; not all needs fixing)

Focus on the top 2-3 highest-impact drop-off points.

## STEP 4: PRIORITIZE FIXES WITH ICE SCORING

For each proposed fix, score:
- **Impact** (1-10): How much will conversion improve if this works?
- **Confidence** (1-10): How sure are you this is the right fix?
- **Ease** (1-10): How easy to implement?

ICE Score = (Impact + Confidence + Ease) / 3. Rank by score. Work on highest scores first.

## STEP 5: WRITE SPECIFIC IMPROVEMENTS

For each prioritized fix:
- Exact copy change or UX change
- Expected mechanism (why will this convert better?)
- How to test it (A/B test or just implement?)

## STEP 6: REPORT

```
FUNNEL:
  Step 1 → Step 2: [X%] drop-off
  Step 2 → Step 3: [X%] drop-off
  ...

TOP OPPORTUNITIES (by ICE score):
1. [Fix] — ICE: [score] — [why it will work]
2. ...

IMPLEMENTATION PRIORITY:
[Ordered list with estimated impact]
```

## ANTI-PATTERNS

- Optimizing low-traffic pages with high conversion rates (not worth it)
- Adding more content to low-converting pages (usually makes it worse)
- Testing too many changes at once (invalidates A/B results)
- Ignoring mobile — majority of traffic is mobile for most businesses

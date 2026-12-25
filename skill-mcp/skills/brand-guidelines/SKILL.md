---
name: brand-guidelines
description: "Audit and enforce brand consistency across a codebase: colors, typography, spacing, voice, and component usage."
source: anthropic
allowed-tools: "*"
user-invocable: true
---

# Brand Guidelines Audit

Audit a project's UI for brand consistency. Checks colors, typography, spacing, voice/tone, and component usage against established guidelines.

## STEP 1: DISCOVER BRAND DEFINITIONS

Search the codebase for brand-related configuration:

- Design tokens (CSS custom properties, Tailwind theme, SCSS variables)
- Color palettes, typography scales, spacing systems
- Brand guidelines documents (if any exist in the repo)
- Component library or design system usage patterns

Parse $ARGUMENTS for any specific brand rules or focus areas.

## STEP 2: AUDIT COLORS

Scan all stylesheets, component files, and templates for color usage:

- Identify hardcoded color values (hex, rgb, hsl) not using design tokens
- Flag colors that don't match the defined palette
- Check for sufficient contrast ratios (WCAG AA minimum)
- Look for inconsistent opacity or shade variations
- Report: total hardcoded colors, off-palette colors, contrast failures

## STEP 3: AUDIT TYPOGRAPHY

Check all text rendering for consistency:

- Font families used vs. approved brand fonts
- Font sizes not using the type scale
- Line heights and letter spacing outside the system
- Heading hierarchy violations (skipped levels, inconsistent sizing)
- Font weight usage patterns

## STEP 4: AUDIT SPACING AND LAYOUT

Review spacing patterns:

- Hardcoded margin/padding values not using the spacing scale
- Inconsistent gap values in flex/grid layouts
- Border radius inconsistencies
- Max-width and container inconsistencies

## STEP 5: AUDIT VOICE AND COPY

If text content exists in the codebase (labels, messages, tooltips, error messages):

- Check for consistent tone (formal vs. casual)
- Flag jargon or inconsistent terminology
- Review capitalization patterns (title case vs. sentence case)
- Check button labels and CTAs for consistency

## STEP 6: REPORT

Produce a structured report:

### Summary
- Overall brand consistency score (percentage of compliant elements)
- Critical violations (things that look broken or off-brand)
- Minor inconsistencies (things that work but aren't ideal)

### Findings by Category
For each category, list:
- What was checked
- Violations found (with file paths and line numbers)
- Suggested fixes

### Recommendations
- Quick wins (easy fixes with high impact)
- Systematic improvements (token adoption, component extraction)

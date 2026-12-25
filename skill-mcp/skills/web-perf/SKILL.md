---
name: web-perf
description: "Web performance audit: Core Web Vitals, bundle size, image optimization, caching, and render-blocking resources."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Glob
---

# Web Performance Audit

Systematic performance audit covering Core Web Vitals, JavaScript bundle size, asset loading, and caching strategy.

## STEP 1: CORE WEB VITALS

Identify current performance targets from $ARGUMENTS (e.g., page URL, component name) or check the whole application.

Target thresholds (Google's "Good" tier):
- **LCP** (Largest Contentful Paint): < 2.5s
- **FID** / **INP** (Interaction to Next Paint): < 200ms
- **CLS** (Cumulative Layout Shift): < 0.1

Run `npx lighthouse {url} --output json` if available.

## STEP 2: JAVASCRIPT BUNDLE ANALYSIS

- Run `npm run build` and check bundle sizes
- Identify bundles over 250KB (uncompressed)
- Check for large dependencies that could be code-split or replaced with smaller alternatives
- Verify tree-shaking is working: no entire libraries imported when only one function is used

Code splitting opportunities:
- Route-level splitting with `React.lazy` and `Suspense`
- Heavy components loaded only when needed
- Third-party scripts loaded async

## STEP 3: IMAGE OPTIMIZATION

- Images use modern formats: WebP or AVIF preferred over PNG/JPEG
- Images have explicit `width` and `height` to prevent CLS
- Lazy loading on below-the-fold images (`loading="lazy"`)
- Responsive images use `srcset` for different device pixel ratios
- The largest image on the page (LCP candidate) is NOT lazy-loaded

## STEP 4: RENDER-BLOCKING RESOURCES

- CSS in `<head>` is limited to critical styles only; non-critical CSS deferred
- No render-blocking scripts without `defer` or `async`
- Third-party scripts (analytics, chat, ads) loaded after main content

## STEP 5: CACHING STRATEGY

- Static assets (JS, CSS) have cache-busting hashes in filenames
- `Cache-Control` headers set appropriately for each resource type
- API responses that rarely change use `stale-while-revalidate`

## STEP 6: NETWORK REQUESTS

- No N+1 fetch patterns on page load
- HTTP/2 or HTTP/3 enabled (multiple requests served over single connection)
- Critical data fetched early (not waiting for component tree to mount)

## STEP 7: REPORT

Output a prioritized list:
- **High impact**: fixes that improve scores by >10 points
- **Medium impact**: 5-10 point improvements
- **Low impact**: polish

Include specific file references and implementation steps for each.

## ANTI-PATTERNS

- Lazy loading the LCP image (delays the most important render)
- Loading all routes' JavaScript on first page load
- Large uncompressed images
- `console.log` in production builds (minor but eliminates it)
- Synchronous localStorage access blocking the main thread

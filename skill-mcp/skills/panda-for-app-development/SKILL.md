---
name: panda-for-app-development
description: "Build and ship apps and websites. Use when the user asks for a new app, page, screen, feature, API, mobile build or deployment, and to decide which of Vercel, Supabase, Cloudflare, Neon, Figma, Stripe, Shopify Dev or Context7 to use."
source: pandaos
---

# Panda for App Development

This plugin needs the coding tools to be on in the project you use it in. Reviews, tests, CI and incidents belong to Panda for Engineering.

## Which app to use
- **Vercel**: deployments, build logs, domains and environment variables of the project's Vercel app.
- **Supabase or Neon**: the app's database, auth and storage.
- **Cloudflare**: Workers, storage and DNS.
- **Figma**: the designs to build from.
- **Stripe**: payments and subscriptions inside the app.
- **Shopify Dev**: building a Shopify app or theme.
- **Context7**: current docs for the frameworks and libraries the app uses.

Without any of them, work from what the user shares (a file, a pasted thread, a spreadsheet).

## Common requests
- A new app or feature: use the scaffold skill to follow the project's patterns, and the full-stack-feature skill when it spans database, API and screen.
- An API: use the api-and-interface-design skill.
- Web and mobile from one codebase: use the multi-platform skill. A mobile app: preview it with the mobile-preview-loop skill and ship it with the mobile-store-release skill.
- A slow page: use the web-perf skill, and the react-perf skill for React apps.
- Before going live: use the deploy-checklist skill. For a failed deployment, read the build log, name the first real error and propose the fix.

Anything the user will keep or share as a document, report or deck goes on the Design canvas: use the pandaos-design-document skill, or pandaos-design-slides for a deck, and the user exports it to PDF from there. Never write PDF, Word or HTML files yourself.

Vercel and Supabase are linked per project. If the current project has no link, say so and offer to link it instead of guessing another project. Never change a live database, domain or payment setting without the user's explicit go-ahead.

---
name: pandaos-app-storage
description: "Where a PandaOS app keeps its data: declared keys PandaOS owns, the same everywhere or per project, never localStorage for data an action writes."
user-invocable: false
surface: app
source: pandaos
---

# What an app keeps

An app's data lives in storage PandaOS owns, declared in the manifest, so it is backed up,
travels with the app or the project, and is the same whether the app is on screen or running
for one of its automations with the app closed. `localStorage` is not that: it is one bag per
app, invisible to PandaOS, shared across every project, and empty on reinstall.

## 1. The app's kind decides the scopes

The brief says whether the app is **the same everywhere** (like Gmail) or **different per
project** (like Supabase). `app_update` `scope: "global" | "project"`; the user can change it
under Where it works on the app's page. Switching a per-project app to Everywhere asks them
first, then deletes each project's copy.

The user sees what the app keeps as plain JSON files, one per key, opened from Where it works.
Name keys for a person reading a file list (`orders`, `settings`, `last_refresh`), never like
database tables or caches (`orders_cache`, `kpi_today`).

- A global app has one copy of everything: every key is `"scope": "app"`.
- A per-project app has its own settings once (`"scope": "app"`: prompts, layout, the sources
  list) and everything it collects per project (`"scope": "project"`: rows it fetched, scan
  results, per-client state). Opened from project A it reads A's copy, from B an empty one. It
  asks for a project when opened outside one, and an automation of it runs for one project.

## 2. Declare every key

`app_update` `storage`, one entry per key, each with a shape (the same vocabulary as an
action's `output`):

```json
"storage": [
  { "key": "settings", "scope": "app", "description": "The query and the layout",
    "shape": [{ "name": "query", "type": "string", "description": "The SQL that fills the dashboard" }] },
  { "key": "orders", "scope": "project", "description": "The rows the last refresh fetched",
    "shape": [{ "name": "rows", "type": "list", "description": "One per order",
                "items": { "type": "object", "fields": [
                  { "name": "id", "type": "number", "description": "Order id" },
                  { "name": "total", "type": "number", "description": "In cents" } ] } },
              { "name": "fetched_at", "type": "string", "description": "ISO time of the refresh" }] }
]
```

A key holds one object with the declared fields; a list goes under a named field. An
undeclared key, or a value of another shape, is refused with a sentence naming the field. The
app's page lists every key with where it lives and how much is there, and can clear one.

## 3. Read and write by key only

```js
const settings = (await window.pandaosApp.storage.get('settings')) ?? { query: DEFAULT_QUERY }
await window.pandaosApp.storage.set('orders', { rows, fetched_at: new Date().toISOString() })
window.pandaosApp.storage.onChange('orders', async () => render(await window.pandaosApp.storage.get('orders')))
```

Never name a folder or a project: PandaOS picks the copy from the app's kind and where the
call comes from (the screen's project, the chat's project, the automation's project). `get`
returns `null` before the first write. `onChange` fires in every open copy of the app when a
background run wrote, so the screen refreshes without a reload.

## 4. `localStorage` is for the screen only

Fine: which tab is open, a collapsed section, a half-typed draft, scroll position, anything
you would not miss. Refused in review: anything an action handler reads or writes, anything
a project should see differently, anything a person would miss if it were gone. Those are
storage keys.

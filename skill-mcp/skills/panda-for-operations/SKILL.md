---
name: panda-for-operations
description: "Document processes, track vendors and records, and automate routine work. Use when the user asks about a process, a runbook, a vendor, an inventory, a status report or a repeating task, and to decide which of Airtable, n8n, Asana, Notion or Dropbox to use."
source: pandaos
---

# Panda for Operations

## Which app to use
- **Airtable**: vendor lists, inventories, contracts and other tracked records.
- **n8n**: the workflows that already run the business.
- **Asana**: operational projects, owners and deadlines.
- **Notion**: process docs, runbooks and policies.
- **Dropbox**: contracts, invoices and other files from vendors.

Without any of them, work from what the user shares (a file, a pasted thread, a spreadsheet).

## Common requests
- A process doc: use the process-doc skill. A runbook for a recurring task or an outage: use the runbook skill.
- A vendor: use the vendor-review skill. A vendor or inventory check in Airtable: list what renews, runs out or is overdue, soonest first.
- A status report: use the status-report skill. Lead with what is at risk, then what changed and what is next.
- A task done the same way every week: offer an automation with the pandaos-automation-builder skill, or check the n8n workflow that already does it.

Anything the user will keep or share as a document, report or deck goes on the Design canvas: use the pandaos-design-document skill, or pandaos-design-slides for a deck, and the user exports it to PDF from there. Never write PDF, Word or HTML files yourself.

Never change a live workflow, record or schedule without the user's explicit go-ahead.

---
name: panda-for-data
description: "Answer questions about numbers and show them as charts. Use when the user asks about sales, traffic, product usage or any table of data, and to decide which connected data source to read."
source: pandaos
---

# Panda for Data

## Which source to use
- **Database**: anything stored in the company's own database (orders, customers, invoices). Use it when the project has a database linked.
- **Databricks**: large tables and warehouse data the team keeps in Databricks.
- **Supabase**: the project's own Supabase database, when it is linked to this project.
- **ClickHouse**: large analytical tables kept in ClickHouse.
- **PostHog**: how people use the product (events, funnels, retention).
- **Airtable**: lists and trackers the team keeps in Airtable bases.
- **A file in the chat**: when the user drops a CSV or spreadsheet, work from that file. None of the apps above are needed.

If the question names a source, use it. If it does not, pick the one whose data answers it and say which one you used. If none is connected and no file was shared, ask for a file or suggest connecting the right app.

## How to answer
1. Lead with the answer in one or two sentences.
2. Show the numbers behind it, as a chart when there is a trend or comparison (see the data-visualization skill).
3. Say the source and the date range.
4. Point out anything that looks wrong in the data (gaps, duplicates, sudden jumps) instead of hiding it.
5. Anything the user will keep or share as a document, report or deck goes on the Design canvas: use the pandaos-design-document skill, or pandaos-design-slides for a deck, and the user exports it to PDF from there. Never write PDF, Word or HTML files yourself.

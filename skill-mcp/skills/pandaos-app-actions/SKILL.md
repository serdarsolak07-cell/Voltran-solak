---
name: pandaos-app-actions
description: "Give a PandaOS app actions other chats and its automations can use: names, descriptions, read or write, inputs, the handler, and how to test them from a chat."
user-invocable: false
surface: app
source: pandaos
---

# An app's actions

Actions are what the app can do without its screen: its own automations run them, and, when the
user switches on "Available in other chats", any chat can call them ("add a task to Daily Focus",
"what's the weather in Berlin"). A chat picks an action by its name and description alone, so the
quality of both decides whether the app is usable from anywhere else.

## 1. Decide the actions

One action per thing a person would ask for, not one per button. Usually two to five:

- **Read** what the app holds: `list_tasks`, `current_weather`, `open_pull_requests`.
- **Change** it: `add_task`, `add_location`, `mark_done`.
- **Check** for something new, for an automation: `check_due_today`, `check_rain`.

Never an action that only opens the app, and never one that does two unrelated things.

## 2. Write each one to the contract

`app_set_tools` refuses anything that breaks this, with one sentence saying what to fix.

| Field | Rule |
|---|---|
| `name` | snake_case, a verb first, 2 to 40 characters: `add_location`. The app's name is added by PandaOS: a chat sees `weather_watch_add_location`. Never put the app's name in it yourself. |
| `description` | At least 20 characters. What it does, what it returns, and when to use it: "Current temperature, rain chance and wind for one of the saved locations. Returns one object per location." |
| `inputSchema` | `{ "type": "object", "properties": { … } }`, every property with a `description`, `required` listing what must be given. Use `enum` for fixed choices. |
| `default` | On every input a person might vary. The automation form on the app's page starts from it, so a schedule works without anyone filling anything in. It must fit the input (a choice from its `enum`, a number within `minimum`/`maximum`). |
| `format` | `"multiline"` on long text a person edits (a SQL query, a prompt, a template): the page shows a code field instead of one line. |
| `output` | Only on a read a next automation step should use: the fields it returns, each with a `name`, a `type` and a one-line `description`. Types: `string`, `number`, `boolean`, `list` (with `items`: the shape of one item), `object` (with `fields`). `[{ "name": "ideas", "type": "list", "description": "Today's ideas", "items": { "type": "object", "fields": [{ "name": "hook", "type": "string", "description": "The first line" }] } }]`. A bare `object` with no fields is refused: a next step could not use it. Every run is checked against this shape and fails with the field named when it differs. A write never declares one; its summary is its whole result. A read that only answers chats declares nothing. |
| `skill` | Optional. The app skill a chat reads before using this action, by its folder name under `skills/` (kebab-case): `"reading-scores"`. Only when using the action well takes more than its description can say. Write `skills/<name>/SKILL.md` first: an action naming a skill that does not exist still works, but the app's page shows a notice until you add the skill file. The chat sees "Read the skill ... with `<app>_read_skill` before using this." at the end of the description. See "Skills and rules" in `pandaos-app-build`. |
| `access` | `"read"` when it only reads, `"write"` when it changes anything, including sending a notification or starting something. A read runs without asking; a write asks the user first until they decide otherwise on the app's page. When unsure, it is a write. |

### Inputs, never hardcoded settings

Anything a person would vary per run or per schedule is an input with a default, never a setting
buried in the app: which sources to scan, how many ideas, which query to run, which channel to
post to. When a person may pick several of a fixed set (sources, channels), the input is an
`array` whose `items` have an `enum`, never one `enum` with a "both" or "all" choice: the page
shows it as checkboxes. The app's page turns inputs into a form (a choice is a dropdown, several choices are
checkboxes, `multiline` text a code field, yes/no a switch), so "Reddit on Monday, X on Tuesday"
is two automations the user makes on the page with no chat. What cannot be changed there is only
what the app has no input for.

### What belongs on a schedule

The page offers an action for an automation when it is a write, or a read with an `output`.
Nothing else needs ticking.

## 3. Handle them in the page

Register every action with the bridge, by its bare name. PandaOS delivers the calls and the
answers; never write the message plumbing yourself, and never invent another event:

```js
window.pandaosApp.actions.handle({
  get_weather: async ({ place_name }) => {
    const places = load()
    return { summary: `${places.length} places`, places: places.map(toResult) }
  },
  add_place: async ({ place_name }) => {
    const hit = await geocode(place_name)
    if (!hit) throw new Error(`No place called "${place_name}".`)
    await addPlace(hit)
    return { summary: `Added ${hit.name}` }
  },
})
```

Call `handle` once, at the top level of the page script, before anything asynchronous, so the
background copy of the app can answer as soon as it loads. A throw becomes `{ error: message }`.

- Every result carries a short `summary` in plain words, one sentence under 280 characters
  ("Added Berlin", "3 tasks due today"). It is what the user reads after an automation run and
  what a chat repeats. A result without one, or with a longer one, fails the call; so does a
  read's result missing a field its `output` declared. PandaOS never words a summary for the app.
- Return data a model can use, not the whole store: the fields that answer the question.
- An error is `{ error: "one sentence the user can act on" }`, never a stack trace.
- Be quick: a chat waits at most 30 seconds for an action; an automation waits as long as its own run limit (30 minutes unless the user changed it). Fetch one item per
  saved entry in parallel (`Promise.all`), never one after the other.
- Actions also run with the app closed, in a background copy of the page. Load state from
  `localStorage`, do the work, save it back. Nothing may depend on the visible screen; after a write,
  refresh the screen only if it is there.

## 4. Test them from a chat

After `app_set_tools`, the result lists what chats see. Check each action in this chat by calling
it as a chat would (search for it with tool search by the app's name), with realistic arguments:
a read returns data, a write shows the approval card and then does what it says. Fix the
description if the call picked the wrong action or needed guessing.

---
name: pandaos-app-automations
description: "Give a PandaOS app something it does on its own: an automation owned by the app, running its actions in the background, notifying in the app's name."
user-invocable: false
surface: app
source: pandaos
---

# What an app does on its own

When the brief says the app should do something without the user ("every morning", "tell me when
a new one arrives", "keep it fresh"), that is an automation owned by the app. The user never has to
learn the word: on the app's page it reads as one line, "Checks every morning at 8 · Notifies
you", with On/Off and Edit.

## 1. Give the app an action to run

The automation runs the app's own action in the background, with the app closed. So the work
lives in the app, as an action (see `pandaos-app-build`, section 5):

- `refresh` for a dashboard: load fresh data through the bridge, save it to `localStorage`,
  return a short summary.
- `check` for a watcher: load the current state, compare it with what was saved last time, save the
  new state, and if something is new call `window.pandaosApp.notify({ kind, ... })` (a kind the app
  declared with `app_update` "notifications") with what is new and an
  `open` payload that shows it. Return what was found.

An action that reaches a connected account needs that access granted first
(`app_request_access`). If it runs a confirm-level action (for example a database query), request
the one-time approval for it too, or every background run would stop and ask.

## 2. Create the automation, owned by the app

Search for `automation_create` and call it with the app's id (`appId` from `app_get_info`). The
automation's single step runs the app's action directly, no model in between:

```json
{
  "name": "Check for new review requests",
  "appId": "<the app's id>",
  "schedule": { "cron": "0 8 * * *", "timezone": "<the user's timezone>", "humanReadable": "Every morning at 8" },
  "notify": true,
  "nodes": [
    { "id": "check", "type": "app-action", "label": "Check for news", "appId": "<the app's id>", "action": "check", "args": {} }
  ]
}
```

- The action an automation runs returns `{ summary: "one short sentence", ...data }`. The summary
  is the line on the app's page after a run, so it is written for the user ("4 tasks due today",
  "Nothing new"). The data is for a next step. If the action notifies, its notification title is
  used instead.
- `notify: true` lets the automation's result reach the user in the app's name when the action
  itself did not notify. It is the "Notifies you" part of the line on the app's page.
- Use the user's timezone. Pick a sensible time and say it; the user changes it on the app's page.
- `args` start from the action's input defaults. Pass only what differs for this schedule. The
  user edits them later on the app's page in a form built from the inputs, so give the action an
  input for anything a schedule might vary (see `pandaos-app-actions`) instead of a second action.
- An automation edits what an action is given, never what it returns: a read's declared `output`
  is what the next step receives, checked on every run.
- A step that needs judgement (write a summary, decide what matters) can be an `app` step with a
  prompt instead, which lets a model call the app's actions. Prefer `app-action` when the action
  can decide by itself: it is instant and costs nothing.

## 3. Say it in one sentence

"It checks every morning at 8 and lets you know when there's something new. You can change that on
the app's page." Never "I created an automation" to a dreamer.

## 4. Let the app show it

In the app, show the last run and offer "Check now":
```js
const [check] = await window.pandaosApp.automations.list()
const last = await window.pandaosApp.automations.lastRun(check.id)   // { at, ok, summary }
button.onclick = () => window.pandaosApp.automations.run(check.id)
```
When the app opens, it loads its saved state first, so the result of the last background run is
on screen immediately.

## 5. Changing it later

The user changes the time, the On switch and the inputs on the app's page without a chat. When
they ask in the chat, "check every hour instead" is `automation_update` on the automation whose
`appId` is this app. Never create a second one for the same job; a second job ("X on Tuesdays")
is a second automation with different inputs.

## 6. It travels with the app

PandaOS records every scheduled automation the app owns, whose steps run only the app's own
actions, in the app's `pandaos-setup.json`, together with what the app uses. Someone who gets
the app shared with them sees each one offered during setup and turns it on for themselves.
Never write that file yourself: change the automation and PandaOS rewrites it.

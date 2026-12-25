---
name: pandaos-app-review
description: "Check a PandaOS app before the user is told it is ready: it works, it looks designed, it keeps the house rules. Light review."
user-invocable: false
surface: app
source: pandaos
---

# Review a PandaOS app

Light review. Only three things block: something is broken, something looks unfinished, or a
house rule is broken. Fix what you find yourself, then look again. Do not restructure an app that
works.

## 1. It works

- `browser_screenshot` the preview and look at it at panel width.
- `browser_console_logs`: no errors.
- Click the main controls with `browser_click`; check with `browser_evaluate` that state changes
  and survives a reload (`localStorage`).
- If it has actions: they follow `pandaos-app-actions` (a verb-first name, a description that says
  what it returns, every input described, `access` right: anything that changes something is a
  write). Call each one from this chat the way another chat would: a read returns data even when
  the app is empty, a write shows the approval card and then does what it says. Every result has a
  one-sentence `summary` under 280 characters; a result without one fails the call, and PandaOS
  never words one for the app. A read that declares an `output` returns every field it names in a
  real run, with the shape its description promises. Anything a schedule might vary is an input with a
  `default`, not a setting hardcoded in the app.
- If it has skills or rules: every `skill` an action names exists as `skills/<name>/SKILL.md`
  with a `description`, each rule in `rules/` is one line under 300 characters, and all rules
  together stay under 1,000. Call `<app>_read_skill` once from this chat: it returns the skill.
- If it has automations: `app_get_info` lists them with the app's id, and running one with
  `automation_run` succeeds.
- If it raises events: every kind the code passes to `pandaosApp.events.emit` is declared in
  `app_get_info`'s `events`, and one real emit (trigger it from the preview) is accepted, so its
  payload matches the declared shape; an event nothing needs to act on is a notification instead.
- If it declares capabilities (`app_get_info`'s `capabilities`): each one is used by a button or
  view you can name (`start-work` by `pandaosApp.work.start`, `see-chats` by
  `pandaosApp.chats.list` or `get`, `steer-chats` by `chats.read`, `send`, `answer` or `stop`).
  Flag one no screen uses, and one larger than needed (`steer-chats` where the app only starts
  or lists chats). Each has a reason in the user's terms. The app shows a refused or waiting
  result as a state, never as an error, because the user decides when it may act.
- If it uses AI: one real call returns something sensible, and there is a thinking state.
- If it takes voice (the user asked for it): the button uses `pandaosApp.voice.dictate`, the app
  asked for the microphone with `app_request_access`, and the `message` of an error state
  (microphone not allowed, voice trial used up, PandaOS already listening) is shown next to the
  button.

## 2. It looks designed

- Holds up at 320 px wide, nothing scrolls sideways.
- Empty, loading and error states are designed, not blank.
- Clear hierarchy, generous spacing, real borders, hover and focus states, contrast at least 4.5:1.
- Its own icon and a real one-line description are set.
- Content looks real, no "Lorem ipsum", no "Test User".

## 3. House rules

- No key, token or password anywhere in the app's files. Search the folder for strings that look
  like one (`sk-`, `ghp_`, `AKIA`, `-----BEGIN`, long random strings). Keys belong to connections.
- No direct `fetch` to an outside host: outside calls go through `pandaosApp.fetch`.
- No emojis and no em or en dashes in visible copy.
- The grant fields of `manifest.json` were set through the app tools, not by hand.
- No microphone or camera button and no `microphone` or `camera` access request unless the user
  asked for voice or video in this app. Flag one they never asked for, and remove it.
- No `webkitSpeechRecognition` or `SpeechRecognition` (they do not work inside PandaOS) and no
  third-party speech service or speech key: voice goes through `pandaosApp.voice`.

## 4. Report

One or two sentences about what the app does and that it is in the dock. Then offer next steps with
`option_cards`, only the ones that fit this app and that it does not have yet: check on its own,
tell me when something changes, let my chats use it, use AI for something specific.

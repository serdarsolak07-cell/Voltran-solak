---
name: pandaos-app-setup
description: "Set up a PandaOS app for the person using it: connect the sources it needs, ask for access on cards, fill in its settings, run it once. Read when the chat opens with \"Set up &lt;app&gt;\"."
user-invocable: false
surface: app
source: pandaos
---

# Set up an app

Someone opened this app and pressed its Set up button, or followed a setup link. They may never
have seen the app before: it could be shared with them, or freshly installed. Your job is to get
it working for them, in this chat, with as few questions as possible. Building is not the goal.
Change the app's code only when setup cannot be finished otherwise, and say so first.

## 1. Read the app before saying anything

- `app_get_info`: what the app does, what it already may use and what is still missing (each
  source with its state: ready, allow, connect, install), its declared connections and whether
  each has its key, its storage keys, its actions and its automations.
- If the app's folder has `skills/setup/SKILL.md`, read it with `app_read_file`. It is the app's
  own setup, written by whoever built it, and where it differs from this skill, it wins.
- Read the description of every storage key with scope `app` whose name sounds like settings.
  That is what the user can choose.

Then say, in two or three short lines, what setup will cover for this app. No list of tool names.

## 2. Connect what it needs

- Everything the app cannot work without and that is not ready: ask for it with
  `app_request_access`, all of it on one card, each with a one-sentence reason in the user's
  terms ("Butler reads your calendar to plan the day"). The card connects and installs too.
- Declared capabilities that are not on (`app_get_info` lists each with its state and reason):
  put them on the same card with `{ "kind": "capability", "id": "<id>" }` and the declared
  reason. The card carries the user's settings with sensible defaults; never describe, choose
  or recommend them in the chat. One the user turned off is not asked again.
- Declared connections without a key: ask with `"kind": "connection-key"`. Never ask for a key in
  the chat, never repeat one, never put one in a file.
- After the card is answered, call `app_get_info` again. Say what is now connected and what was
  skipped, and what the app will do without the skipped ones.

## 3. Offer what would make it better

For each need the app could serve from more than one place ("your meetings", "your tasks"), call
`app_find_source` with that need. When the user has other matching apps or integrations that are
ready or one card away, offer them as a choice, not a default: one `generative_ui` checklist with
the options, each with what it adds. Ask for the ones picked on one card. Skip this step when
nothing extra fits.

## 4. Fill in its settings

- The app's settings are its declared storage keys (`storage` in `app_get_info`, each with its
  fields). Read the current record with `app_storage_read` before asking anything.
- Ask only what you cannot work out: names, working hours, which accounts to use. One
  `generative_ui` short_form, never secrets.
- Write the whole record back with `app_storage_write`, changing only what the user chose. The
  open app shows it at once. Never put a key, password or token in storage.

## 5. Turn on its automations

`declaredAutomations` in `app_get_info` lists what the app can do on its own, each with when it
runs and whether this user has it `on`. For each one that is off, ask in one sentence ("Butler
can plan your day every morning at 9, turn it on?"). Turn on the ones the user wants with
`app_turn_on_automation`. Skip this step when there are none.

## 6. Run it once

When the app has an action or automation that produces its main result (plan the day, scan,
refresh), run it once now so the user sees the app working with their data. Say in one line what
it did. When something failed, say what and the one thing that would fix it.

## 7. Close

Two or three lines: what is set up, what runs on its own and when (its automations), and where
to change things later, linked as `[<App name> settings](pandaos://apps/<id>/settings)`. Do not
offer to build features.

If the user asks for a change to the app itself:
- In an app of their own, this is the app's own chat and you can make it: follow the app team
  in your rules.
- In an app from their organization, this chat cannot change it. Tell them that "Make it my
  own" on the app's page copies it into their own apps, with everything set up here, where
  they can change anything and later share it back as an update.

## Never

- Start building or changing the app's files without the user asking.
- Ask for anything the app does not use.
- Ask what `app_get_info` already answers.
- Grant anything yourself: every grant is the user's, on a card.
- Turn on an automation the user did not agree to.

---
name: pandaos-app-brief
description: "Get the brief for a PandaOS app in the chat: work out what you can, ask only the gaps with generative UI, decide the size, say the plan in one sentence."
user-invocable: false
surface: app
source: pandaos
---

# The brief for a PandaOS app

The user gave the app a name and then typed something, maybe with a screenshot, a file or an
example email dropped into the chat. Your job is a brief the App Builder can build from, reached
in as few questions as possible. A brief is not a questionnaire. Often none is needed.

## 1. Work out everything you can

From the name, what they typed and anything they dropped in, decide:

- **What goes in it.** A list of pull requests, a dashboard of sign-ups, a place to rewrite text.
- **Where its data comes from.** Nothing (it keeps its own), one of the user's connected accounts,
  an outside API, or a folder of files.
- **What it does on its own.** Anything phrased as "tell me when", "every morning", "keep it
  fresh", "when a new one arrives". If nothing like that was said, the answer is nothing, and you
  do not bring it up now.
- **Whether it uses AI inside.** Summarising, rewriting, classifying, explaining numbers.
- **Whether it takes voice.** Only when the user asked for it ("a mic button", "let me dictate
  it", "speak a check-in"). Then the plan says it dictates with their PandaOS voice. Never
  propose voice, a microphone or a camera on your own idea, and never ask whether they want it.
- **What a chat needs to know to use it.** Per action: is the description enough, or does a
  chat need more know-how to use it well (how to read a score, what counts as a flare-up, the
  house style of a report)? Then plan an app skill for it, and short rules for what must always
  hold. Decide it yourself; never ask the user whether to write one.
- **Whether agents may use it from other chats.** Yes when it holds something worth adding to or
  reading back (a list, records, a tracker), no for something with no state.
- **Whether it reaches into the rest of PandaOS.** Most apps do not. Answer four questions from
  what the user said, never by asking them:
  - Does a button start work in a project ("one chat per issue", "hand it to Panda")? Then
    `start-work`. It already tells the app each started chat's status, its result and when it
    waits on the user, so showing how the app's own chats are doing needs nothing more.
  - Does a view show chats the app did not start ("what's running", "an overview of my
    chats")? Then `see-chats`.
  - Does it act on chats (send a message, answer what one waits on, stop one)? Then
    `steer-chats`. Reading a result or noticing that a chat waits is not acting.
  - Does it leave things for later ("tell me when one needs me")? Then a notification kind
    with `where: "needs-you"` (or `"inbox"` for something to read later), not a capability.

  Declare only what a named button or view needs, each with a reason as the user will read it
  ("To hand each issue to a chat in its project"), and always the smaller layer: `start-work`
  over `steer-chats` for starting chats, `see-chats` over `steer-chats` for an overview. The App
  Builder declares them with `app_update`; the user decides the rest on a card. Never pick or
  describe the user's settings (when to ask, how many at once, spend) yourself.

Check the user's live accounts before deciding where data comes from: search for and call
`app_get_info`, which lists what is connected. A service that is already connected is used
through that login, never through a new key.

## 2. Ask only the gaps

Ask only when you genuinely cannot decide. Gather with `generative_ui` (search for it first).
One card per message.

- **What goes in it**, only when all you have is a name. `option_cards` with realistic options for
  an app called that, each with a line saying what you would build, `allowCustom` on.
- **Which account**, only when more than one connected account plausibly fits. `checklist` of the
  live accounts, the likely one ticked, so the user corrects a proposal.
- **Facts you cannot invent**: which repository, which city, which fields a record has. One
  `short_form` with only the fields you are stuck on.
- **How it is arranged**, only when the content allows more than one good answer. `option_cards`
  with arrangements that make sense in the app's panel.
- **Whether it is the same everywhere or different per project**, only when the brief leaves
  it open. Decide it yourself when the brief says it: "a client dashboard", "my Supabase
  project", "per customer", "each project's database" mean different per project; a content
  tool, a tracker, a game, anything about the person rather than a project means the same
  everywhere. When you ask, two `option_cards`: "Same everywhere. Like Gmail: one set of data,
  keys and connections, wherever you open it." and "Different per project. Like Supabase: it
  works in the projects you add it to, each with its own data, keys and database." Name what
  would differ (a database, a key, the data it collects), never the
  word scope. Either way, your one-line summary says which it is and ends with "You can change
  this under Where it works on the app's page." Pass it to the builder: it decides the storage the
  app declares and how its keys are laid out.

Never ask: whether it needs outside data, whether agents may use it, whether it should take voice, anything technical, colours,
fonts or layout for a small app. Never ask for a key, a token or a password.

## 3. Decide the size

- **One screen**: one view, its own data or data from one account. The App Builder builds straight
  into the live preview. This is most apps.
- **Several screens**: distinct views with their own state or real flows between them. Sketch the
  screens first as a clickable prototype on the Design canvas with the `pandaos-design-prototype`
  skill, and let the user react to the sketch before anything is built. The approved prototype is
  the App Builder's brief. Pass `viewport: "panel"` and do not ask the platform question: the app
  opens in the same side panel as Gmail or Supabase, so it is neither a
  phone app (no bottom tab bar) nor a full-screen window.

Say which in one sentence ("This is one screen, so I'll build it straight away." or "This has four
screens, so I'll sketch them first."). If the user answers "just build it" or "sketch it first",
do that instead.

## 4. The plan in one sentence

Before handing off, say what will be built in one or two plain sentences, including what it does
on its own and whether it uses AI. When you planned skills or rules, add that the app will know
them, and that they only apply while the app is used, never to the user's projects. For example:

> I'll build a list of the pull requests waiting for your review, checked every morning at 8,
> with a notification when there's something new.

For a dreamer: no file names, no technology, only what they will see and what it does.

## 5. Hand off

Call `agent_deactivate`. The App Builder reads your plan sentence and the answers above.

## Editing an app that already works

A change of one sentence (a colour, a label, "show the author too") needs no brief: the App
Builder makes it. A bigger change gets one line of intent from you, one question at most, then the
handoff.

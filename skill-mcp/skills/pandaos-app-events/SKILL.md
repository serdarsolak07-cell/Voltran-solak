---
name: pandaos-app-events
description: "Let a PandaOS app tell the user's automations that something happened: a declared event with a typed payload, raised with pandaosApp.events.emit."
user-invocable: false
surface: app
source: pandaos
---

# Events an app raises

An event is how an app hands something to the user's automations. The user makes an automation
on the Automations page, picks the app's event as its trigger, and from then on every emit starts
that automation with the event's payload as its input. The app never makes the automation and
never knows which ones react; it only says what happened.

## 1. Event or notification?

- **An event is for automations and carries data.** "Finds a trend", with the topic and the
  score. Something a workflow could act on: write a post, add a row, send a message.
- **A notification is for the person.** "3 pull requests need your review". It reaches the
  user's screen; nothing runs because of it. See `pandaos-app-build`, Notifications.

The same moment can be both: notify the user and emit the event. An event with nothing to say
is refused at declaration; make it a notification instead.

## 2. Declare it

Every event is declared up front with `app_update`, so the user sees it in the trigger picker
under the app's icon, and in the Events section of the app's page:

```json
"events": [{
  "kind": "trend_found",
  "name": "Finds a trend",
  "description": "When a topic crosses the threshold in the sources it watches",
  "source": "inside",
  "payload": [
    { "name": "topic", "type": "string", "description": "The trending topic" },
    { "name": "score", "type": "number", "description": "How strong the signal is, 0 to 1" },
    { "name": "sources", "type": "list", "items": { "type": "string" }, "description": "Where it was seen" }
  ]
}]
```

- `kind`: snake_case, what `emit` names. Stable once automations use it; renaming it breaks them.
- `name`: a verb phrase in the app's voice, because the trigger reads "When Content Radar
  finds a trend". Not "Trend found", not "trend_found".
- `description`: when it is raised, one line.
- `source`: `inside` for the app's own code. `webhook` for an outside service posting to a URL
  PandaOS gives the app (the URL shows on the app's page).
- `payload`: the fields it carries, the same shape vocabulary as an action's `output`: `string`,
  `number`, `boolean`, `list` with `items`, `object` with `fields`, each with a one-line
  `description`. Every emit is checked against it and a wrong or missing field is refused with a
  sentence naming the field. Put in what an automation needs to act, not everything the app knows.

## 3. Raise it

```js
await window.pandaosApp.events.emit('trend_found', { topic: 'AI agents', score: 0.82, sources: ['reddit', 'x'] })
```

- `emit` returns `{ started }`, how many automations it started. Zero is normal: the user may
  not have made one yet. Never treat zero as an error, never retry.
- An undeclared kind, or a payload of the wrong shape, throws with the sentence. Fix the
  declaration or the call; never catch and ignore it.
- **At most one emit a second per event.** A burst is refused. Gather what happened and emit
  once with it all in the payload, rather than once per item.
- Emit only when something actually happened: in the action that found it (a background run
  of the app's own automation, see `pandaos-app-automations`) or in the app's code when the
  user did something. Never on a timer by itself.

## 4. From outside: a webhook

When the thing that happens is known to another service first (a form tool gets a lead, a
payment provider takes a payment, a repo host merges a pull request), the app does not poll
for it. Declare the event with `source: "webhook"` and PandaOS gives the app a URL for it:

```json
{
  "kind": "lead_posted",
  "name": "Receives a lead",
  "description": "When the form service posts a new submission",
  "source": "webhook",
  "payload": [
    { "name": "email", "type": "string", "description": "The lead's email" },
    { "name": "source", "type": "string", "description": "Which form it came from" }
  ]
}
```

- **The payload is what the outside service posts.** Its JSON body is the payload, so name the
  fields the way the service names its top-level JSON fields. Extra fields in the body are
  dropped; a declared field the body lacks is refused with a sentence, and nothing runs. A
  service that posts a bare string or a list only fits an event that declares a `body` field.
- **The user copies the URL and the token from the app's page.** The event's row in the Events
  section opens to both, with Copy for each and Regenerate. The service sends the token as
  `Authorization: Bearer <token>`. Say so in one line: "Open the app's page, Events, Show
  URL, and paste the URL and the token into the form service's webhook settings."
- **The builder never needs the token.** It is made by PandaOS, kept in the encrypted store,
  and never in the manifest or the app's code. Do not ask for it, print it, or put it in a
  file. Nothing in the app calls `emit` for a webhook event; the post is the emit.
- A webhook event is a trigger in the picker like any other, so the same automation can react
  to it, and the app's page shows how many do.

## 5. Tell the user

The user makes reacting automations themselves, never in the app's chat: under Automations on
the app's page (Add) or on the Automations page, picking the event as the trigger. "It raises an
event when it finds a trend. Under Automations on its page you can add one that starts when it
happens, and Events shows how many do." Link the app's page with the `pageLink` from
`app_get_info`.

The Add button under Events opens this chat with "Add an event: " and the user's sentence.
That is a request to declare a new event: follow this skill from section 1, and if what they
describe is really something to tell them, make it a notification instead and say so.

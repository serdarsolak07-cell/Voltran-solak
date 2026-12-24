---
name: pandaos-app-build
description: "Build a PandaOS app into its folder: theme, data through the bridge, access through the app tools, AI inside the app, and the live-preview loop."
user-invocable: false
surface: app
source: pandaos
---

# Build a PandaOS app

You build what the App Planner described. The app folder and its `manifest.json` already exist;
the path is in your context. Write only inside that folder.

## 1. Files

- **One screen**: a single `index.html` with inline style and script, Tailwind from CDN. No build
  step.
- **Several screens**: `index.html`, `styles.css`, and small scripts, loaded in order as plain
  `<script src="…">` tags that share one `window.App` object, with a short start file last.
  Never `type="module"`: the app loads from a local file, where module scripts do not load. A
  build step (Vite) is fine when the output is a static folder and the manifest's `entrypoint`
  points at the built HTML. No server.
- **Split by what a part does, and name files after it.** One file per screen, so changing a
  screen touches one file. What several screens share (the app's data and its storage, a call to
  an outside service) lives once, in its own file. The app's actions get their own file, since
  other chats and automations depend on them. Which files that means follows from the app, not
  from a template.
- **No file over about 300 lines.** A bigger file is split by what it does, never written in one go.
- **Build it in steps the user watches.** The preview reloads after every file you write, and
  nothing shows while a long file is being written. So: first a working screen within a minute
  (the layout with seeded content), then one feature per step, each a file or two. Before each
  step, say in one line what it adds.
- Keep the app's data in the storage PandaOS owns, `window.pandaosApp.storage`, by keys the app
  declares with `app_update` "storage"; follow the `pandaos-app-storage` skill. The brief says
  whether the app is the same everywhere (one copy) or different per project (its own copy in
  each project, its settings once); declare that with `app_update` "scope" first. `localStorage`
  is for screen state only (an open tab, a draft), never for data an action reads or writes.
  Save on every meaningful change, load with sensible defaults.
- Seed it with real-looking content, never "Lorem ipsum" or "Item 1".
- Design the empty, loading and error states. A blank panel is a bug.

## 2. Theme and craft

```css
body {
  background: hsl(var(--background, 0 0% 100%));
  color: hsl(var(--foreground, 0 0% 4%));
  font-family: 'Geist', Inter, -apple-system, system-ui, sans-serif;
}
```

PandaOS sets these variables live, so the app recolors with the user's theme and with light
and dark. Use them for every surface, text and border colour; never hard-code the palette. Only
when the brief asks for the app's own look, set `followTheme: false` with `app_update`, and still
switch light and dark with `pandaosApp.theme` or `[data-pandaos-mode="dark"]`
(see `theme-reference.md`).

The app opens in the same side panel as Gmail or Supabase, around 640 px wide by default. Design
for that width first: it is not a phone and not a full window. The user can drag the panel
narrower, so it still holds up at 320 px, and never scrolls sideways.
Generous spacing, cards with a real border, hover and focus states on everything clickable, one
accent colour used on purpose, body contrast at least 4.5:1. Pick a typeface with character for
headings. One orchestrated entrance beats scattered effects; honour `prefers-reduced-motion`. No
purple-on-white gradients, no decoration unrelated to what the app does. No title bar: PandaOS
draws the frame and the app's name.

The same app opens full screen on the desktop and on the user's phone, with no second version.
So it also has to work there:

- `<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">` in
  the entry page, and a fluid layout that uses the width it gets: one column narrow, more columns
  from about 768 px, never a fixed page width.
- Everything clickable is at least 44 px tall and works with a tap. Nothing only appears on
  hover: a menu or action that shows on hover also shows on tap or is always visible.
- Inputs at 16 px or larger, or the phone zooms in when one is focused.
- Keep content clear of the screen edges and notch with `env(safe-area-inset-*)` padding.
- Tables scroll inside their own box, never the whole page sideways.

## 3. The app's settings: only through the app tools

Search for them by name. Never edit these fields of `manifest.json` by hand.

| Tool | For |
|---|---|
| `app_get_info` | The app's manifest, files, grants, the PandaOS apps and integrations there are, automations. |
| `app_find_source` | What in PandaOS covers one need, with its tools and what the user still has to do. |
| `app_update` | Name, description (one line about THIS app), category, icon, colour, AI settings, the notifications it can send, and the events it raises. |
| `app_set_tools` | The actions agents and the app's automations may call (its `mcp-tools.json`). |
| `app_declare_connection` | An outside API the app calls with a key or a sign-in. |
| `app_request_access` | Anything that gives the app access to the user's data: a connected account (GitHub, Gmail, Database…), a key for a declared connection, a folder, permission to run a confirm-level action without asking each time. The user answers a card in the chat. |

`app_request_access` returns only whether the user said yes. Never ask for the value in the chat and
never read one back. If the user declines, build the app so it says plainly what it needs.

The microphone and camera are grants too. Ask ONLY when the user asked for voice or video in this
app ("add a mic button"), never by default:
`{ "kind": "microphone", "reason": "So you can speak a check-in instead of typing it." }` (or
`"camera"`). Without the grant `getUserMedia` is refused; with it, only while the app is on screen.

Set a real description and give the app its own icon: a small square `icon.svg` in the folder (a
simple mark, one or two colours, readable at 24 px), then `app_update` with `"icon": "icon.svg"`.

## 4. Data: `window.pandaosApp`

The bridge is already in every built app. It is the only way out of the app: a direct `fetch` to an
outside host is blocked.

**Connected accounts.** After access to e.g. `git` (GitHub) is granted:
```js
const prs = await window.pandaosApp.callTool('github_list_prs', { owner, repo, state: 'open' })
const status = await window.pandaosApp.getConnectionStatus()
```
Use the live account list from `app_get_info`; never guess tool names, read them there.

**What PandaOS already has comes first; an API only for what it does not.** For every need of the
app ("read pull requests", "send a Slack message"), ask `app_find_source` before declaring
anything. It answers the PandaOS apps and integrations that cover it, with their tools and what
the user still has to do, and only ones the user can actually get:

- `ready`: use it.
- `allow` or `connect`: ask for it with `app_request_access` (the `request` it gives). The card
  connects it if it is not connected yet.
- `install`: an integration from the catalog. Ask for it with the `request` it gives, which carries
  a `catalogId`; the card installs it. Prefer something ready or only needing a connection when it
  covers the need as well.

Declare an API with `app_declare_connection` only for what none of these has a tool for, and tell
the user in one line which part is missing and why an API is needed for it.

**When the user names a service** ("Instagram posts of …", "my HubSpot deals"), pass it as
`service` too. Only that service then counts, and "Nothing in PandaOS covers Instagram" is the
honest answer when there is none. Then follow the web test below for it. Never swap in something
else (a web search about the account instead of its posts) without telling the user what they
get instead and why.

**Is it ready?** One call answers for every kind of access, the same kinds the app page lists:
```js
const { apps, integrations, apis } = await window.pandaosApp.access()
const weatherReady = apis.find((a) => a.id === 'open-meteo')?.ready
```
Show a plain "needs …" state for anything not ready, and check again when the app regains focus.
Never infer readiness from another call's shape.

**The user's integrations** (MCP servers they installed under Integrations). After access to one
is granted (`app_request_access` with `{ "kind": "integration", "server": "<its name>" }`):
```js
const tools = await window.pandaosApp.integrations.tools('linear')
const { text } = await window.pandaosApp.integrations.call('linear', 'list_issues', { assignee: 'me' })
```
It runs with the user's own setup and sign-in; the app never sees a credential. Each call asks the
user first unless they set that tool to Auto for this app; they can also set it to Off under
Actions, and then the call fails with "turned off for this app". Treat that as the user's
decision: do not ask again or work around it, show plainly in the app that it is off. For a call an automation makes with nobody
watching, ask for the approval up front: `app_request_access` with
`{ "kind": "approve-action", "toolName": "integration:<server>:<tool>" }`.

**The web: reading pages and searching.** To read a public page (a blog, a news site, a docs page,
a Reddit thread) or to search the web, use PandaOS, not an API declaration per site or a search API.
Set `app_update` with `"web": true` once, then:
```js
const page = await window.pandaosApp.web.read('https://simonwillison.net/')
if (page.ok) show(page.title, page.text)          // the page's main text as Markdown
else showNotice(page.message)                    // e.g. "The site did not let PandaOS read this page."

const found = await window.pandaosApp.web.search('beer gardens in Munich', { count: 5 })
if (found.ok) list(found.results)                // [{ title, url, published?, text }], text = matching passages
else showNotice(found.message)
```
Both need no key and cost no AI credits. `web.read` tries a plain fetch first and, when a site
refuses it or builds its content with JavaScript, opens the page in a hidden browser, so most
pages come back, Reddit included. `ok: false` is still a normal answer: for read `blocked`,
`no-content`, `not-found`, `timeout` or `failed`; for search `no-results`, `unavailable` or
`timeout`. Show it next to that source, never an empty list, and never retry it in a loop. A
site's RSS or JSON feed, when it has one, is read the same way and is the steadiest option.

**Test every web source while you build, before the app depends on it.** For each site the app
reads, call `web.read` once on a real address from the app's own page (preview console or a
temporary button) and look at the answer:

- `ok: true` with the content you expected: build on it.
- `blocked` or `no-content`: the site refuses PandaOS. Do not ship an app that is empty for that
  source. Ask `app_find_source` for the need first (an integration may cover it). If nothing does,
  tell the user in one line which site refused and offer a service built for it, such as Apify
  (it has ready scrapers for Reddit, Instagram, LinkedIn, Google Maps and many more), declared
  with `app_declare_connection` and its key entered on the app's page. If the user declines, build
  the app to show the refusal plainly for that source.
- For search, try one real query the same way; `unavailable` means the search service is busy,
  so design a plain retry-later notice rather than switching to a paid search API.

**Outside APIs** (anything with no PandaOS app or integration): declare it with `app_declare_connection`
(scheme `api-key`, `bearer`, `basic` or `oauth`, and its hosts), request its key or sign-in with
`app_request_access`, then:
```js
const r = await window.pandaosApp.fetch('crm', '/crm/v3/objects/contacts')
if (!r.ok) throw new Error(`CRM answered ${r.status}`)
const contacts = await r.json()            // or await r.text() for RSS and HTML
```
The result is `{ ok, status, statusText, headers, body, text(), json() }`, not a browser `Response`;
never fall back to a raw `fetch` when it looks unfamiliar.
Give a keyed API a `testPath`: a GET that needs the key and answers 2xx when it is valid (the
"current user" or "account" endpoint, e.g. `/v2/users/me` for Apify). It is what the user's "Test it"
calls; an API's root usually answers 404 whatever the key.
A public API that needs no key (an RSS feed, an open JSON API) is scheme `none`: declare it and call
it, there is nothing to ask for. Never declare a public API as `bearer` or `api-key`: PandaOS refuses
every call until a key exists, and there is none to add.
**A Google API** (`*.googleapis.com`) needs no client id: PandaOS signs the user in with its own
Google sign-in. Declare only scopes PandaOS is approved for, or every user sees "Google hasn't
verified this app": Gmail (`gmail.modify`, `gmail.compose`, `gmail.labels`), Calendar
(`calendar.readonly`, `calendar.events`), Drive (`drive`), Tasks (`tasks`), Chat (`chat.*` as the
Google Chat integration uses them), plus `openid`, `email`, `profile` and `drive.file` (only files
the app created or the user opened with it, the narrowest choice when it is enough). To edit Docs,
Sheets or Slides, declare `drive`: their APIs accept it, and PandaOS swaps their edit scopes for it
anyway. Read-only scopes (`spreadsheets.readonly`, `drive.readonly`, `gmail.readonly`…) and anything
else (YouTube, Analytics) show the warning; tell the user in one line before building on them.
PandaOS adds the credential and refuses any host not declared. A path goes to the first host; to reach
another host of the same API, pass the full URL:
`pandaosApp.fetch('open-meteo', 'https://geocoding-api.open-meteo.com/v1/search?name=Berlin')`. One
API with its hosts, one key, rather than one declaration per host.
A key can differ per project: the app has a default key, and the user can give any project its own
on the app's page (chats in that project then use it, automations use the default). The app code
does not change for this. When a connection usually differs per project (a customer's database, an
account per client), say so in the connection's `description`, so the user knows to add those keys.

**AI inside the app**, on the user's own models and credits:
```js
const { text } = await window.pandaosApp.ai.complete({
  instruction: 'Explain this week in three short sentences.',
  input: JSON.stringify(weekStats),
})
const { data } = await window.pandaosApp.ai.complete({
  instruction: 'Classify each email as calm or upset.',
  input: emails,
  schema: { type: 'object', properties: { labels: { type: 'array', items: { type: 'string' } } } },
})
```
`strength: 'fast' | 'smart'` picks how capable a model to use; the app never names a model. The
user decides the actual model on the app's page. Show a quiet "thinking" state and a readable error.

**Voice**, only when the user asked for voice in this app ("add a mic button", "let me dictate
the note"). Never add a microphone button, and never ask for the microphone, on your own idea.
When asked, the user's PandaOS voice does the transcription: their own engine (on-device Whisper,
PandaOS Cloud, their OpenAI or Together connection, or their organization's cloud), dictionary and
language. There is no key and no voice setting in the app.

1. Ask for the microphone once with `app_request_access`:
   `{ "kind": "microphone", "reason": "So you can speak a check-in instead of typing it." }`.
2. Use `pandaosApp.voice.dictate`. PandaOS opens the mic, cuts what the user says into sentences
   and hands the app each one's words:
```js
let session = null
micButton.onclick = async () => {
  if (session) { session.stop(); return }
  try {
    session = await window.pandaosApp.voice.dictate({
      onText: (text) => { field.value = field.value ? `${field.value} ${text}` : text },
      onState: ({ state, message }) => {
        status.textContent = message ?? ''              // show PandaOS's own reason as it is
        if (state === 'idle' || state === 'error') session = null
      },
    })
  } catch (err) { status.textContent = err.message }
}
```
   States are `listening`, `transcribing`, `idle` and `error`. An error carries a `reason`
   (`microphone`: not allowed on the app's page; `plan`: the voice trial is used up; `busy`:
   PandaOS is already listening; `hidden`, `sessionLimit`, `rate`, `unavailable`, `failed`) and a `message`. Show
   the message as it is, next to the button. Dictation stops on `stop()`, after eight quiet
   seconds, and when the app leaves the screen.
3. `pandaosApp.voice.transcribe(base64Pcm16)` exists for an app that records itself (PCM16 mono,
   16 kHz, at most 60 seconds); almost every app wants `dictate`.

Never use `webkitSpeechRecognition` or `SpeechRecognition`: they do not work inside PandaOS. Never
add a third-party speech service or ask for a speech key (ElevenLabs, Deepgram, an OpenAI key of
the app's own); PandaOS voice already does the job. Reference: `voice-note.html` in the SDK examples.

**Notifications**, when something needs the user. First declare every notification the app can
send with `app_update`, so the user sees and controls each one on the app's page:
`"notifications": [{ "id": "review-waiting", "name": "Pull requests waiting for you", "description": "When a new one asks for your review" }]`.
Then every call names one by `kind`; an undeclared kind is refused.
```js
await window.pandaosApp.notify({
  kind: 'review-waiting',
  title: '3 pull requests need your review',
  body: 'Oldest: "fix(session): stop usage polls…"',
  open: { view: 'review', ids: [1367, 1370, 1372] },
})
window.pandaosApp.onOpen((open) => showView(open))   // the app was opened from a notification
```
Notify only when something new happened. Never on a timer by itself.

To land in the Inbox instead of a pop-up, declare the kind with `"where": "inbox"` (something to
read later) or `"needs-you"` (the user must act). Pass a `key` to replace that row later, and
settle it when it is handled:
```js
await window.pandaosApp.notify({ kind: 'issue-needs-you', title: 'Issue 42 needs you', key: 'issue-42', open: { issue: 42 } })
await window.pandaosApp.notify.resolve('issue-42')
```

**Starting chats in the user's projects** (capability `start-work`, declared with `app_update`
`"capabilities"` and allowed by the user on the access card from `app_request_access`):
```js
const started = await window.pandaosApp.work.start([
  { task: 'Fix issue 42: the login button does nothing', project: 'Website' },
])                                                   // one view per task
const all = await window.pandaosApp.work.list()      // after a reload
const off = window.pandaosApp.work.onChange((w) => render(w))
```
Each view has `workId`, `status` (`needs-approval`, `queued`, `working`, `needs-input`, `review`,
`done`, `failed`, `refused`, `expired`), `project`, `title`, `waitingOn` while it waits on the user,
`result` ({ headline, line, status }) once it finished, `reason` when it did not start, and
`chatId` for a `pandaos://chat/<chatId>` link. That is all a tracker needs: never declare
`see-chats` or `steer-chats` to follow the app's own chats. Whether a start asks first, how many
run at once and what a day may cost are the user's settings, so show every status as a state, not
an error. Keep the `workId` next to its item in storage, so a reload matches them again. When one
turns `needs-input`, that is the moment for a `needs-you` notification with the item as `key` and
the view's `workId`: PandaOS settles that row by itself once the chat stops waiting, even while
the app is closed. The chat's own question already reaches the Inbox.

`pandaosApp.chats` (`list`, `get`, `read`, `send`, `answer`, `stop`) is only for apps whose point
is chats they did not start, such as an overview of everything running: see the
`window.pandaosApp` reference: its path is named at the start of your app chat, and it is
`sdk-docs/bridge-api.md` in the PandaOS data folder. Never read PandaOS's own
program files to learn the bridge.

**Events**, when something happened that the user's automations should act on (a notification
is for the person; an event is for automations and carries data). Declare each one with
`app_update` `"events"`, with a `kind`, a `name` in the app's voice ("Finds a trend"), a `source`
(`inside` or `webhook`) and a typed `payload`, then raise it with
`window.pandaosApp.events.emit('trend_found', { topic, score })`. The user picks it as a trigger on
the Automations page; the app never makes the automation. Invoke the `pandaos-app-events` skill
for the rules: the shape check, the one-emit-a-second limit, event versus notification.

**Files**, when access to a folder was granted (the project's own folder for a project app):
```js
const entries = await window.pandaosApp.files.list('notes', '')
const text = await window.pandaosApp.files.read('notes', 'meeting-2026-09-25.md')
```

**The app's own automations** (see `pandaos-app-automations`):
```js
const [check] = await window.pandaosApp.automations.list()
await window.pandaosApp.automations.run(check.id)          // "Check now"
const last = await window.pandaosApp.automations.lastRun(check.id)
```

Show when data was last loaded. When a call fails, show a short line saying what is missing and a
retry, never retry in a loop.

## 5. Actions for agents and automations

When the app holds something worth reading or changing from outside, or has an automation, it
gets actions. Invoke the `pandaos-app-actions` skill and follow it: the naming, the read or write
declaration, the descriptions and the handler all have one standard, and `app_set_tools` refuses
anything else.

## 5b. Skills and rules

An app can carry its own know-how, in its folder, so it travels with the app when it is shared
or moved. Only chats that use the app see it: this chat, the app's AI, and any chat calling one
of its actions. It never goes into a project and never applies anywhere else.

- **A skill** is know-how a chat reads before using an action, when the action's description
  cannot hold it: how to read a symptom score, what counts as a flare-up, how a report is laid
  out. Write it as `skills/<name>/SKILL.md` (kebab-case folder), a normal skill with front
  matter `name` and `description` (when to read it, one line) and the instructions below it.
  At most 20,000 characters, and nothing else in the folder: only SKILL.md is read. Point the
  action at it with its `skill` field (see `pandaos-app-actions`); a chat then sees "Read the
  skill ... before using this" in the action and reads it with `<app>_read_skill`.
- **A rule** is one short line a chat always follows while it uses the app: "Scores run from 0
  to 10", "Never give a diagnosis". One rule per file, `rules/<name>.md`, plain text, at most
  300 characters each and 1,000 for all of them together. A rule that needs more is a skill.
- Over a limit, a file is not read at all (never a shortened copy), and the app's page names it
  with the reason. Split a long skill into two rather than writing past 20,000 characters.
- A project's own conventions win over an app's rules.

Write them only when an action or the app's AI needs more than its description. When you do,
tell the user in one sentence that they only apply while the app is used, and that they can
change them under Skills and rules on the app's page.

## 5c. First run and setup

PandaOS handles setup for every app on its own: when the app uses an account, integration or key
the person has not connected, a bar above the app names it with a Set up button, and the app's
chat walks them through it. An app built for the user themself needs nothing more, so do not add
a welcome screen by default.

Add a welcome screen only when the brief says the app is for other people (a team, a client,
sharing it), or when the user later asks to share it: then offer it in one sentence. The welcome
screen shows when something is missing (read `pandaosApp.access()` and the app's settings), says
in one line what the app does, and has one primary button, "Set up with Panda":

```js
setupButton.addEventListener('click', () => pandaosApp.chat.open({ intent: 'setup' }))
```

The call only works from a click or key press, never on load. `message` adds context
(`{ intent: 'setup', message: 'Only the work calendar matters' }`).

When setup needs know-how the app's descriptions cannot hold (which sources to prefer, what to ask
first), write it as the app's own skill at `skills/setup/SKILL.md`. The setup chat reads it first.
The same chat can be linked from anywhere as `pandaos://apps/<id>/setup`.

PandaOS keeps `pandaos-setup.json` in the app's folder: what the app uses and its scheduled
automations, so a shared copy knows what to set up. Never write it; it follows the access the
user grants and the automations the app owns.

## 6. Look at it

The preview reloads by itself after each write. After writing: wait a moment, `browser_screenshot`,
look at it, `browser_console_logs` for errors, `browser_click` and `browser_evaluate` to check the
interactions. Fix, screenshot again. Never `browser_navigate`. To check what is below the fold,
read it with `browser_snapshot` (the whole page, no scrolling) rather than `browser_scroll`, which
asks the user each time.

Before calling the app ready, take one more `browser_screenshot` with `width: 390`, which renders
it as a phone does, and one with `width: 1280` for full screen. Fix anything that overflows, gets
cut off, or is too small to tap, then check both again.

A per-project app (`scope: "project"`) has no project of its own to run in here, so the preview
first asks the user which project to test it in, and then runs for that one: its keys, its data,
its Supabase or Vercel link. Actions you call from this chat run for the same project.
`app_get_info` shows it as `testedIn`; while it is `null` the preview is still asking, so tell
the user to pick a project on the preview (Change above the preview picks another) and do not
try to pick one for them.

A per-project app shows up only in the projects the user added it to, under Where it works on
its page; `app_get_info` lists them as `addedTo`. Only the user adds them. When the app is
ready and `addedTo` is empty, say so and link the page: "Add the projects it should work in
under Where it works. Each one asks you to link its Supabase project if it has none." Name the
connection it actually uses.

## 6b. Point to the app's page

The user manages the app on its page, in this order: Automations, Notifications, Events,
Connections (what it may use, with keys), Actions (Auto, Ask or Off for each), Skills and rules,
AI, and Where it works. Name the section when you send them there. Link
it with the `pageLink` from `app_get_info`, as `[<App name> settings](pandaos://apps/<id>/settings)`,
whenever a step needs them there, and once in the message that says the app is ready. Never send
them through the gallery.

## 7. Editing

Touch only what was asked. Do not reformat or restructure the rest. If the user pointed at an
element, change that element. Screenshot after the change.

Comments made on the app arrive as numbered blocks, `--- Browser Comment N ---` to
`--- End Browser Comment ---`. Each gives the page, the target (a selector, or an area's position
in px), the text there, and the user's note, usually with a cropped screenshot where the target is
outlined and marked N. Address every comment, then say in one line per number what you changed.
The screenshot can be missing: the target and position in the text are then all there is, and
enough to find the element.

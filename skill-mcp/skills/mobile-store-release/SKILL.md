---
name: mobile-store-release
description: "Take a mobile app from source to a store: settle signing, bump the build number, produce the release artifact, verify it on a device by screenshot, then submit with review notes and demo credentials."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
---

# Mobile Store Release

Shipping a mobile app is a credentials problem before it is a build problem. The build is
reproducible. The signing identities, the store accounts, and the review queue are not,
and they are what actually delay a launch. Work in that order.

Everything here also assumes the release build has been **looked at** on a device or
simulator. A release configuration is not the configuration you developed in: code
shrinking, release-only permissions, and slower cold start all appear for the first time
here. Use `mobile-preview-loop` against the release build, not just the debug one.

## STEP 1: CREDENTIALS, BEFORE ANYTHING ELSE

- Establish which signing arrangement this project is in and write it in the README. On
  Android, the key you upload with and the key that signs what users install can be
  different. When the store holds the real signing key, a lost upload key is recoverable
  through a support reset. A self-managed signing key that is lost means the app can never
  be updated under that listing again. This distinction is not academic.
- On iOS the certificate, the provisioning profile, and the push key are three separate
  things with three separate expiries. A profile that lapsed surfaces as a build error
  months later.
- Prefer the build service's managed credentials over hand-held certificates on one
  laptop.
- **Never commit a keystore, a certificate, a provisioning profile, or a service-account
  JSON.** Confirm the gitignore covers `*.keystore`, `*.jks`, `*.p12`, `*.mobileprovision`,
  and `key.properties` before the first release commit, not after.

## STEP 2: VERSION AND BUILD NUMBER

There are two numbers: the one users see, and the build number the store uses for
uniqueness.

- The build number must increase on **every** upload, including uploads that are never
  released. A repeat is rejected at the end of a release day, which is when it hurts.
- Automate the bump. Hand-incrementing is the most common cause of a failed upload.
- A released version can never be replaced, only superseded. Rollback means shipping a
  higher version, the same as any other registry.

## STEP 3: CHECK THE MOVING STORE GATES

Both stores enforce a minimum toolchain or target API level for new uploads and raise it
annually with a hard cutover.

- Look up the **current** requirement rather than trusting any number written down in the
  project, and record what you found with the date you checked it.
- Never hardcode a target API level, an SDK version, or a commission rate into project
  rules. Encode the habit of checking.

## STEP 4: BUILD THE RELEASE ARTIFACT

- Build the format the store requires, not the one that is easy to sideload. Android ships
  app bundles; the store rebuilds per-device artifacts, which is why it holds the signing
  key.
- Build in the release configuration, install it on a device or simulator, and run
  `mobile-preview-loop` against it. Screenshot the main flows. Obfuscation and shrinking
  break reflection-based code that worked in debug, and this is the only step that catches
  it before a user does.
- Confirm the merged native configuration, not the source you wrote. Dependencies add
  permissions you never typed, and the store will ask you to justify every one of them.

## STEP 5: TEST TRACK FIRST

- Ship to an internal or closed track before production, on real devices.
- The first build sent to external testers goes through a review of its own. Budget for
  it; teams routinely discover this the day they wanted testing to start.
- New store accounts may face extra gates before production access, such as a sustained
  closed test with a minimum tester count over a minimum number of days. Verify the
  current requirement when the account is created, not when you are ready to launch.

## STEP 6: SUBMIT

- Supply working demo credentials for anything behind a login, on an account that never
  expires. Missing credentials is the most avoidable rejection there is.
- Describe new features specifically in the review notes and make them reachable in the
  submitted build. Dormant or remotely toggled functionality is a rejection cause in its
  own right and repeat offenses risk the developer account.
- Screenshots must show the app in use, not a splash or a login screen, and the metadata
  must match what the app actually does.
- Answer any pending declarations first: data safety, privacy manifest reasons for
  sensitive APIs, the age questionnaire. An unanswered questionnaire blocks the upload
  outright. The privacy manifest requirement covers third-party SDKs, so audit them well
  before the deadline.
- Account creation obliges in-app account deletion, and on Play a publicly reachable
  deletion page as well. Reviewers check.

## STEP 7: ROLL OUT AND WATCH

- Use a staged rollout where the store offers one. It only reaches users on automatic
  updates, so it limits blast radius without hiding the release from anyone who goes
  looking.
- Confirm crash symbols uploaded for this build. A production stack trace without symbols
  is unusable, and a release where only one platform's symbols went up produces a
  dashboard that blames that platform for everything.
- Log the app version, and the bundle version if bundles ship separately from binaries,
  with every error. Without both, no crash can be attributed to a release.

## Over-the-air updates, if the project has them

- Interpreted code may be shipped this way; native code may not, and the update may not
  change what the app does beyond what was reviewed. "We can hotfix anything" is the
  belief that gets an app pulled.
- The binary declares a runtime version and only matching binaries receive an update.
  **Never reuse a runtime version across a native change**: the mismatch crashes on launch
  with no recovery except deleting the app. Derive it from a fingerprint of the native
  layer rather than by hand.
- Keep production and development channels separate at build time, and roll back by
  republishing the previous bundle forward, never by deleting the bad one.

## What NOT to do

- Do not submit a build nobody has looked at running in release configuration.
- Do not commit signing material, and do not paste it into a chat to "check" it.
- Do not reuse a build number, or plan to replace a released version.
- Do not hardcode store policy values, fee percentages, or country lists anywhere.
- Do not request a restricted permission to avoid a narrower API. The bar is that the
  app's advertised core function does not work without it.

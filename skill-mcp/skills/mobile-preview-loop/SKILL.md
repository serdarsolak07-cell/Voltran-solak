---
name: mobile-preview-loop
description: "Run a mobile app and actually look at it: check the toolchain honestly, pick the highest rung of the preview ladder that works, capture a screenshot from the CLI, read it, and fix what you see."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Bash, Read, Write, Edit, Grep, Glob
---

# Mobile Preview Loop

A mobile agent that never looks at what it built is the main failure mode of mobile work.
There is no browser tab to glance at, so unless the loop below is run deliberately, code
gets written, declared done, and is first seen by a human three screens later, with a
layout that never rendered.

This skill closes that. It is not "run the app". It is: establish what this machine can
actually drive, drive the highest rung available, take a picture, **read the picture**,
and act on what is in it.

## STEP 1: CHECK THE TOOLCHAIN BEFORE PROMISING ANYTHING

Run these and read the output rather than assuming:

```bash
node --version
npx expo --version 2>/dev/null || true      # Expo projects
xcode-select -p                              # macOS only
xcrun simctl list devices booted 2>/dev/null || true
adb devices 2>/dev/null || true
flutter doctor 2>/dev/null || true           # Flutter projects
```

Traps that decide the whole session:

- **`xcode-select -p` printing a path under `CommandLineTools` means there are no
  simulators**, even though `xcrun` exists and looks fine. Every `simctl` call will fail
  with a confusing message about a missing service. Full Xcode must be installed and
  selected. Do not spend twenty minutes debugging `simctl` before checking this one line.
- **iOS simulators exist only on macOS.** On Linux or Windows this rung is gone entirely,
  not merely inconvenient.
- **Android needs a device or an emulator that is actually running.** `adb devices` listing
  no devices means the emulator rung is unavailable until one is started, and starting one
  needs Android Studio's SDK on this machine.
- **A physical device needs the person, not the agent.** Expo Go on a real phone is a
  perfectly good rung, but it is the user who scans the code.

Say what you found in one line before continuing. "Xcode CLT only, so no iOS simulator,
using the Expo web target" is useful. Silently degrading is not.

## STEP 2: PICK THE HIGHEST RUNG THAT WORKS

The degradation ladder, best first:

1. **Expo web target.** `npx expo start --web` serves on a port. This is the only rung
   that needs no phone, no Xcode, and no Android SDK, and it is why Expo is the default
   for this starter. Native-only modules will not render here, so treat it as a layout and
   flow check, not as proof of native behaviour.
2. **Expo Go on a physical device.** `npx expo start`, the user scans the QR code. Real
   platform rendering, real touch, real safe areas. The agent cannot take the screenshot
   itself, so ask for one.
3. **Android emulator.** `adb devices` shows it, so `adb exec-out screencap -p > shot.png`
   works and the agent sees the result unaided.
4. **iOS simulator.** Requires macOS with full Xcode selected. `xcrun simctl io booted
   screenshot shot.png`.
5. **Cannot verify visually.** Say so, in those words, and say which rung failed and why.
   Never describe a screen you did not see. A confident description of unverified UI is
   worse than an admission, because it is believed.

Flutter follows the same ladder with `flutter run -d chrome` at the top and
`flutter screenshot` for a connected device.

## STEP 3: CAPTURE

```bash
# iOS simulator (macOS + full Xcode only)
xcrun simctl io booted screenshot /tmp/shot.png

# Android emulator or attached device
adb exec-out screencap -p > /tmp/shot.png

# Flutter, connected device
flutter screenshot --out=/tmp/shot.png

# Expo web: drive the port in a browser and screenshot there
```

Then **read the image file**. This is the step that gets skipped. Capturing a screenshot
and not opening it produces exactly the same outcome as not capturing one.

## STEP 4: JUDGE THE SCREENSHOT AGAINST MOBILE REALITIES

Look for the things a simulator on a fast laptop hides:

- Content under the notch, the status bar, the home indicator, or the keyboard. Safe-area
  insets are the single most common mobile layout bug and they are obvious in a picture.
- Text truncated or overlapping at the system's larger text sizes. Raise the setting and
  screenshot again if the platform allows it.
- Touch targets that are visually small **and** small in hit area.
- Loading, empty, and error states. A screen that has only ever been seen with seeded
  data is a screen whose empty state has never rendered.
- The dark appearance if the app claims to support it.

## STEP 5: ITERATE, THEN STATE WHAT WAS PROVEN

Fix, re-capture, re-read. When done, report in terms of evidence: which rung, which
platform, which states were seen. "Verified on the Expo web target only; native modules
and safe areas are unproven" is an honest and useful sentence.

## What NOT to do

- Do not claim a screen works because the bundler compiled. A green build proves the
  JavaScript parsed, nothing about what rendered.
- Do not describe UI you have not looked at.
- Do not silently fall down the ladder. Name the rung.
- Do not treat the Expo web target as proof of native behaviour, or the simulator as proof
  of performance. Startup time and jank need the slowest real device you support.
- Do not install a platform toolchain unasked. Report that the rung is unavailable and let
  the user decide.

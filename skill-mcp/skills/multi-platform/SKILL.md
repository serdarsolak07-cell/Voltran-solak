---
name: multi-platform
description: "Build multi-platform features: shared logic with platform-specific UI for web, mobile, desktop, and API."
source: community
allowed-tools: "*"
user-invocable: true
---

# Multi-Platform Development

Build features that work across multiple platforms (web, mobile, desktop, API) with shared business logic and platform-specific UI.

## STEP 1: IDENTIFY PLATFORMS

Parse $ARGUMENTS for:
- Target platforms (web, iOS, Android, desktop/Electron, CLI, API)
- Shared vs. platform-specific requirements
- Current multi-platform architecture (if any)

## STEP 2: DESIGN SHARED LAYER

Identify code that can be shared across platforms:

### Always Shareable
- Business logic and domain rules
- Data validation schemas
- API client and data transformations
- Type definitions and interfaces
- Utility functions

### Platform-Specific
- UI components and layouts
- Navigation patterns
- Native API access (camera, filesystem, notifications)
- Platform-specific styling
- Build configuration

## STEP 3: ARCHITECTURE

Design the multi-platform architecture:

```
shared/
  types/       # Shared type definitions
  schemas/     # Validation schemas (Zod)
  logic/       # Business logic
  api/         # API client

platforms/
  web/         # Web-specific UI
  mobile/      # React Native / Flutter
  desktop/     # Electron-specific
  api/         # Server/API
```

### Key Patterns
- **Dependency inversion**: Core logic depends on interfaces, platforms provide implementations
- **Adapter pattern**: Platform-specific adapters for storage, network, notifications
- **Feature detection**: Runtime capability checking instead of platform checking

## STEP 4: IMPLEMENT

For each platform:

1. Implement platform-specific adapters for shared interfaces
2. Build platform-native UI using shared business logic
3. Handle platform-specific edge cases
4. Test on each target platform

## STEP 5: VERIFY

Cross-platform checklist:
- [ ] Shared logic works identically on all platforms
- [ ] Type safety maintained across platform boundaries
- [ ] Platform-specific features degrade gracefully on unsupported platforms
- [ ] Build pipeline handles all platforms
- [ ] Tests cover platform-specific code paths

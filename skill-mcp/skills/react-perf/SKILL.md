---
name: react-perf
description: "React performance optimization: identify unnecessary renders, fix selector patterns, apply memoization correctly, virtualize lists."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Read, Grep, Glob, Edit, Bash
---

# React Performance Optimization

Systematic identification and elimination of React performance issues without premature optimization.

## STEP 1: MEASURE BEFORE CHANGING

Identify which component to optimize from $ARGUMENTS, or ask if not specified.

Describe the symptoms:
- Slow initial render?
- Laggy interactions (input, scroll)?
- Unnecessary re-renders on state changes?

Do not optimize without knowing the actual bottleneck.

## STEP 2: AUDIT RENDER CAUSES

Read the component and trace its render triggers:

**Unstable references:** Does the component receive new object/array references on every parent render?
```tsx
// BAD — new array ref on every parent render
<List items={items.filter(i => i.active)} />

// GOOD — stable reference
const activeItems = useMemo(() => items.filter(i => i.active), [items])
<List items={activeItems} />
```

**Zustand selector anti-patterns:** Does any selector return `|| []` or `|| {}`?
```tsx
// BAD — new [] reference on every store change → infinite re-renders
const items = useStore(s => s.data[key] || [])

// GOOD — stable module-level constant
const EMPTY: Item[] = []
const items = useStore(s => s.data[key] ?? EMPTY)
```

**Inline handlers:** Are event handlers recreated on every render?
```tsx
// BAD — new function reference on every render
<Button onClick={() => handleDelete(id)} />

// GOOD — stable with useCallback (only when passed to memoized children)
const handleDeleteItem = useCallback(() => handleDelete(id), [id])
```

## STEP 3: APPLY MEMOIZATION — CORRECTLY

Rules for `React.memo`:
- Only wrap components that receive stable props and render frequently
- Not effective if the component receives new object/array refs each render

Rules for `useMemo`:
- Use for expensive computations called on every render
- Do NOT use for simple values — the overhead exceeds the benefit
- Always measure that it actually improves performance

Rules for `useCallback`:
- Use when passing a callback to a memoized child component
- Do NOT use for event handlers that don't cross component boundaries

## STEP 4: VIRTUALIZE LONG LISTS

If the component renders a list with 100+ items, add virtualization:
- Use `@tanstack/react-virtual` (preferred) or `react-window`
- Only render items in the viewport
- Maintain stable item keys

## STEP 5: CODE SPLIT AND LAZY LOAD

If the component is large and not needed immediately:
```tsx
const HeavyComponent = React.lazy(() => import('./HeavyComponent'))
```

## STEP 6: VERIFY THE FIX

Confirm the optimization actually helped:
- Describe the before/after behavior
- Run the test suite to confirm no regressions

## ANTI-PATTERNS

- Adding `useMemo`/`useCallback` everywhere "just in case" — this adds overhead and cognitive load
- Wrapping non-memoized parents with `React.memo` — parent re-renders still propagate
- Using `key={Math.random()}` to force re-renders — this unmounts and remounts, losing state
- Optimizing before identifying the actual bottleneck

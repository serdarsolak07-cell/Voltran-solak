---
name: tdd
description: "Test-Driven Development workflow: write failing test, implement minimum code to pass, refactor. Enforces red-green-refactor discipline."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
---

# Test-Driven Development

A disciplined red-green-refactor workflow that ensures every feature is driven by a failing test before a single line of implementation is written.

## STEP 1: UNDERSTAND THE REQUIREMENT

Read the task or acceptance criterion provided in $ARGUMENTS or the conversation context. Identify the exact behavior to be implemented. Write it as a single, clear statement before proceeding.

## STEP 2: WRITE THE FAILING TEST (RED)

Write the smallest test that validates the requirement. Rules:
- The test must fail before any implementation exists
- Test behavior, not implementation details
- Use the project's existing test framework and patterns (check for jest.config, vitest.config, etc.)
- Place the test file co-located with the source file or in the existing test directory

Run the test. Confirm it FAILS with a meaningful error — not a syntax error, but a logical failure. If it passes, the test is wrong or the feature already exists.

## STEP 3: IMPLEMENT MINIMUM CODE (GREEN)

Write the minimum code needed to make the failing test pass. No gold-plating. No extra features. No edge-case handling beyond what the test requires.

Run the test suite. Confirm the new test passes AND no existing tests regressed.

## STEP 4: REFACTOR

Clean up the implementation while keeping all tests green:
- Remove duplication (only extract if you see 3+ genuine repetitions)
- Improve naming — use domain-specific names, not generic ones
- Apply guard clauses over nested conditionals
- Ensure code follows the project's existing patterns

Run the full test suite after each refactor step.

## STEP 5: REPEAT

Return to STEP 2 for the next acceptance criterion. Do not accumulate multiple failing tests. One cycle at a time.

## TEST PYRAMID

Maintain these ratios for a healthy test suite:

| Level | Ratio | Characteristics | Speed |
|-------|-------|----------------|-------|
| **Unit** | ~80% | Pure functions, isolated logic, no I/O | < 10ms each |
| **Integration** | ~15% | Multiple modules, real DB/API boundaries | < 1s each |
| **E2E** | ~5% | Full user flows, browser/app automation | < 30s each |

### Test Sizes

| Size | Network | Disk | External Services |
|------|---------|------|-------------------|
| **Small** (unit) | No | No | No |
| **Medium** (integration) | localhost only | Yes | Mocked |
| **Large** (e2e) | Yes | Yes | Real |

## DAMP OVER DRY

Tests should be **Descriptive And Meaningful Phrases**, not DRY. Duplication in tests is acceptable when it makes each test self-contained and readable. A reader should understand a test without scrolling to shared setup.

- Inline test data in each test (don't extract to shared fixtures unless truly shared)
- Repeat setup steps when they clarify intent
- Extract helpers only when 5+ tests share identical non-trivial setup

## THE BEYONCE RULE

"If you liked it, you should have put a test on it." Any behavior your system depends on that isn't tested is a behavior that can silently break. This includes:
- Error handling paths
- Edge cases in business logic
- Integration boundaries (API contracts, DB queries)
- Configuration parsing
- Migration scripts

## ANTI-PATTERNS

- Writing implementation before the test — this defeats TDD
- Tests that always pass (no assertion, or asserts a constant)
- Testing implementation details instead of observable behavior
- Skipping the refactor step because "it works"
- Writing multiple failing tests before making any pass
- Marking a task complete without running the full test suite

## ANTI-RATIONALIZATION TABLE

| Shortcut | Why It Fails | Do This Instead |
|----------|-------------|-----------------|
| "This is too simple to test" | Simple code breaks when requirements change | Write the test - it takes 30 seconds |
| "I'll add tests later" | Later never comes; untested code ships and breaks | Write the test first (that's the point of TDD) |
| "Mocking everything makes it fast" | Over-mocked tests pass when the real system is broken | Mock at boundaries only, test real behavior |
| "100% coverage means no bugs" | Coverage measures execution, not correctness | Focus on meaningful assertions, not line coverage |

## FRONTEND COMPONENT TESTING

React components are tested by interacting with them as users do — via rendered output and events — not by inspecting internal state. Use `@testing-library/react`.

### Core Query Priority

Always prefer queries that reflect how users find elements:

| Priority | Query | Use When |
|----------|-------|----------|
| 1st | `getByRole` | Button, heading, input, checkbox, dialog, etc. |
| 2nd | `getByLabelText` | Form fields with associated labels |
| 3rd | `getByPlaceholderText` | Inputs with placeholder (no label) |
| 4th | `getByText` | Non-interactive visible text |
| Last | `getByTestId` | Only when no semantic query is possible |

Never query by CSS class or component internals.

### Render Behavior

Test that a component renders the right output given its props:

```tsx
import { render, screen } from '@testing-library/react';

test('shows user name when authenticated', () => {
  render(<UserHeader user={{ name: 'Alice', role: 'admin' }} />);
  expect(screen.getByRole('heading', { name: /alice/i })).toBeInTheDocument();
  expect(screen.getByText('admin')).toBeInTheDocument();
});

test('shows login prompt when not authenticated', () => {
  render(<UserHeader user={null} />);
  expect(screen.getByRole('link', { name: /sign in/i })).toBeInTheDocument();
});
```

### Event Handlers

Test that interactions call the right handlers with the right arguments. Use `userEvent` (not `fireEvent`) — it simulates realistic browser events including focus, hover, and keyboard sequences:

```tsx
import userEvent from '@testing-library/user-event';

test('calls onDelete when delete button is clicked', async () => {
  const onDelete = vi.fn();
  render(<ItemCard item={mockItem} onDelete={onDelete} />);

  await userEvent.click(screen.getByRole('button', { name: /delete/i }));

  expect(onDelete).toHaveBeenCalledOnce();
  expect(onDelete).toHaveBeenCalledWith(mockItem.id);
});
```

### Async Loading States

Test the full lifecycle: loading → success (and optionally error):

```tsx
test('shows loading skeleton, then data on success', async () => {
  render(<InvoiceList />);

  // Loading state is visible immediately
  expect(screen.getByRole('status', { name: /loading/i })).toBeInTheDocument();

  // Wait for the async data to render
  await screen.findByRole('table', { name: /invoice history/i });

  // Loading state is gone
  expect(screen.queryByRole('status', { name: /loading/i })).not.toBeInTheDocument();
  expect(screen.getAllByRole('row').length).toBeGreaterThan(1);
});

test('shows error message on fetch failure', async () => {
  server.use(http.get('/api/invoices', () => HttpResponse.error()));
  render(<InvoiceList />);

  await screen.findByRole('alert');
  expect(screen.getByText(/failed to load invoices/i)).toBeInTheDocument();
});
```

Use `msw` (Mock Service Worker) to intercept network requests at the boundary — avoids mocking fetch/axios and tests the real data-fetching code.

### Accessibility Queries as Test Assertions

`getByRole` doubles as an accessibility check. If the role query fails, the component has an accessibility problem, not just a test failure:

```tsx
test('modal is accessible', async () => {
  render(<ConfirmDeleteModal isOpen={true} onConfirm={vi.fn()} onCancel={vi.fn()} />);

  // Confirms role="dialog" + aria-labelledby are correctly wired
  const dialog = screen.getByRole('dialog', { name: /confirm delete/i });
  expect(dialog).toBeInTheDocument();

  // Confirms keyboard-reachable actions exist
  expect(screen.getByRole('button', { name: /cancel/i })).toBeInTheDocument();
  expect(screen.getByRole('button', { name: /delete/i })).toBeInTheDocument();
});
```

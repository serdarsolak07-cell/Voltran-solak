---
name: feature-development
description: "End-to-end feature development workflow: design, implement, test, document, and prepare for review."
source: community
allowed-tools: "*"
user-invocable: true
---

# Feature Development Workflow

End-to-end workflow for developing a feature from requirements to review-ready code.

## STEP 1: UNDERSTAND REQUIREMENTS

Parse $ARGUMENTS for the feature to build. Clarify:

- What problem does this solve for the user?
- What are the acceptance criteria?
- What are the constraints (performance, compatibility, security)?
- What's out of scope?
- Are there design mockups or wireframes?

## STEP 2: DESIGN

Before writing code:

- Identify the components/modules that need to change
- Plan the data model changes (if any)
- Design the API (if applicable)
- Consider edge cases and error states
- Identify dependencies and blockers
- Estimate complexity and break into sub-tasks

## STEP 3: IMPLEMENT

Build the feature in layers:

1. **Data layer**: Schema changes, migrations, types
2. **Business logic**: Core functionality, validation, error handling
3. **API layer**: Endpoints, request/response handling
4. **UI layer**: Components, state management, user interaction
5. **Integration**: Wire everything together

For each layer:
- Follow existing project patterns and conventions
- Write clear, self-documenting code
- Handle error cases and edge cases
- Keep functions small and focused

## STEP 4: TEST

Write tests at appropriate levels:

- Unit tests for business logic
- Integration tests for API endpoints
- Component tests for UI
- Manual testing checklist for complex interactions

## STEP 5: DOCUMENT

Update relevant documentation:

- Code comments for non-obvious decisions
- API documentation for new endpoints
- User-facing documentation if the feature is user-visible
- Update README if setup or configuration changed

## STEP 6: PREPARE FOR REVIEW

Before submitting for review:

- Self-review the diff (look for missed TODOs, debug code, typos)
- Verify all tests pass
- Check for lint and type errors
- Write a clear PR description
- Note any areas where reviewer feedback is wanted

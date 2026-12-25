---
name: compliance-check
description: "Check codebase compliance: GDPR, SOC2, HIPAA, PCI-DSS requirements mapped to code and configuration."
source: community
allowed-tools: "*"
user-invocable: true
---

# Compliance Check

Audit a codebase for compliance with regulatory and security frameworks (GDPR, SOC2, HIPAA, PCI-DSS, etc.).

## STEP 1: DETERMINE REQUIREMENTS

Parse $ARGUMENTS for:
- Which compliance framework(s) to check (GDPR, SOC2, HIPAA, PCI-DSS, ISO 27001)
- Specific areas of concern
- Previous audit findings to verify remediation

## STEP 2: DATA HANDLING AUDIT

Check how the application handles sensitive data:

### Data Collection
- What personal data is collected?
- Is there a clear legal basis for collection?
- Is consent obtained and recorded?
- Are data minimization principles followed?

### Data Storage
- Is sensitive data encrypted at rest?
- Are encryption keys properly managed?
- Is data retention enforced (automatic deletion after period)?
- Are backups encrypted?

### Data Access
- Are access controls implemented (RBAC, ABAC)?
- Is access logged and auditable?
- Is the principle of least privilege followed?
- Are admin actions logged?

### Data Transfer
- Is data encrypted in transit (TLS)?
- Are API calls authenticated?
- Is cross-border data transfer handled properly?

## STEP 3: SECURITY CONTROLS

Verify security controls are in place:

- Authentication (MFA, session management, password policies)
- Authorization (access control at every endpoint)
- Input validation (injection prevention)
- Output encoding (XSS prevention)
- Error handling (no information leakage)
- Logging (security events, access logs)
- Dependency management (vulnerability scanning)

## STEP 4: CODE-LEVEL CHECKS

Scan the codebase for:

- Hardcoded credentials or API keys
- PII in logs or error messages
- Missing HTTPS enforcement
- Insecure deserialization
- SQL injection vectors
- CSRF protection gaps
- Missing rate limiting

## STEP 5: REPORT

Generate a compliance report:

| Requirement | Status | Finding | Remediation |
|---|---|---|---|
| Data encryption at rest | Pass/Fail | Details | Action needed |

Include:
- Overall compliance posture
- Critical gaps requiring immediate attention
- Recommendations prioritized by risk
- Evidence collected during the audit

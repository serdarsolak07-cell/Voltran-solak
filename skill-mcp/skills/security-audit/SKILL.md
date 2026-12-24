---
name: security-audit
description: "Security audit: authentication, authorization, injection vulnerabilities, data exposure, dependency CVEs, and cryptography review."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: trail-of-bits
allowed-tools: Read, Grep, Glob, Bash
---

# Security Audit

A systematic security review covering the OWASP Top 10 and common application security vulnerabilities.

## STEP 1: SCOPE

Parse $ARGUMENTS for the target: a specific file, module, or "full" for the entire codebase. If not specified, audit all recently changed files.

## STEP 2: AUTHENTICATION AND AUTHORIZATION

- Are authentication checks applied at every protected endpoint/route?
- Is authorization checked at the data layer — not just the route layer?
- Can users access other users' data by guessing IDs or manipulating parameters?
- Are session tokens invalidated on logout?
- Are JWT tokens validated (signature, expiration, audience)?

## STEP 3: INJECTION VULNERABILITIES

**SQL Injection:**
- All database queries use parameterized queries or prepared statements
- No string concatenation with user input in SQL: `"SELECT * FROM users WHERE id = " + userId` is a FAIL
- ORM raw query escape paths are reviewed

**Command Injection:**
- `child_process.exec()` with user input is a FAIL — use `execFile()` with args array
- No `eval()` or `new Function()` with user-controlled strings

**XSS:**
- `dangerouslySetInnerHTML` usage is reviewed and sanitized with DOMPurify
- URL values passed to `href` are validated (no `javascript:` protocol)
- Content Security Policy headers are present

## STEP 4: DATA EXPOSURE

- API responses don't include sensitive fields (passwords, tokens, internal IDs) not needed by the client
- Error messages don't expose stack traces, SQL errors, or internal paths to the client
- Logs don't contain PII, passwords, or tokens
- `.env` files are in `.gitignore`

## STEP 5: CRYPTOGRAPHY

- Passwords are hashed with bcrypt, scrypt, or Argon2 — not MD5/SHA1
- Tokens and secrets are generated with a cryptographically secure random source (`crypto.randomBytes`, not `Math.random`)
- HTTPS enforced everywhere — no mixed content
- Sensitive data encrypted at rest in the database

## STEP 6: DEPENDENCY VULNERABILITIES

Run `npm audit --json` and flag all critical and high severity findings with:
- CVE identifier
- Affected version range
- Available fix version

## STEP 7: REPORT

Structure findings as:

### Critical (exploitable, fix immediately)
### High (significant risk, fix before release)
### Medium (should fix in upcoming sprint)
### Informational (hardening improvements)

For each finding:
- File and line reference
- Vulnerability class (OWASP category)
- Proof of concept (how it could be exploited)
- Specific remediation

## ANTI-PATTERNS

- Security through obscurity (hidden endpoints, non-obvious parameter names)
- Client-side-only authorization checks
- Trusting user-supplied data for file paths without sanitization
- Storing secrets in code, not environment variables
- Symmetric encryption keys hardcoded in source

---

## Threat Model Template

Before auditing code, produce or verify the existence of a threat model. Use this STRIDE table format:

```markdown
# Threat Model: [Application Name]

## System Overview
- **Architecture**: [Monolith / Microservices / Serverless]
- **Data Classification**: [PII / financial / health / public]
- **Trust Boundaries**: [User -> API -> Service -> Database]

## STRIDE Analysis

| Threat               | Component       | Risk   | Mitigation                              |
|----------------------|-----------------|--------|-----------------------------------------|
| Spoofing             | Auth endpoint   | High   | MFA + token binding                     |
| Tampering            | API requests    | High   | HMAC signatures + input validation      |
| Repudiation          | User actions    | Medium | Immutable audit logging                 |
| Information Disclosure| Error messages | Medium | Generic error responses, no stack traces|
| Denial of Service    | Public API      | High   | Rate limiting + WAF                     |
| Elevation of Privilege| Admin panel    | Critical| RBAC + session isolation               |

## Attack Surface
- **External**: Public APIs, OAuth flows, file uploads
- **Internal**: Service-to-service communication, message queues
- **Data**: Database queries, cache layers, log storage
```

If no threat model exists for the target system, create one as the first deliverable before producing findings.

---

## Cloud & Infrastructure

When the audit scope includes cloud configuration, infrastructure-as-code, or deployment pipelines:

**IAM Least Privilege**
- Every service account, Lambda role, or pod identity must list its exact permissions — no wildcard `*` actions or resources in production
- Audit: `GetCallerIdentity` / `iam:SimulatePrincipalPolicy` (AWS), `gcloud iam policies lint` (GCP)
- Flag any role with `AdministratorAccess` or equivalent that is used by an application (not a human admin)

**Secrets Management**
- Secrets must live in a secrets manager (AWS Secrets Manager, GCP Secret Manager, HashiCorp Vault) — not in environment variables baked into container images or CI/CD configs
- Audit: scan IaC for `environment:` blocks containing values that look like tokens, passwords, or keys
- Rotation: every secret must have a documented rotation policy; secrets older than 90 days without rotation are a finding

**Network Segmentation**
- Database instances must not be publicly reachable — flag any security group or firewall rule allowing `0.0.0.0/0` on ports 5432, 3306, 27017, 6379
- Internal service-to-service calls should use private DNS / VPC endpoints, not public internet
- Audit: `aws ec2 describe-security-groups` or equivalent; flag any inbound rule from `0.0.0.0/0` on non-HTTP ports

**Container Image Scanning**
- Every container image in the deployment pipeline must be scanned for CVEs before it is pushed to the registry
- Use Trivy (`trivy image <image>`) or equivalent; fail the build on CRITICAL severity findings
- Base images must be pinned to a specific digest (`sha256:...`), not a mutable tag like `latest`

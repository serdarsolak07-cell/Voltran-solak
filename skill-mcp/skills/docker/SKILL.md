---
name: docker
description: "Containerize an application with Docker: write a production-grade Dockerfile, docker-compose for local dev, and multi-stage builds."
user-invocable: true
disable-model-invocation: false
model: sonnet
source: pandaos
allowed-tools: Read, Write, Bash, Glob
---

# Docker Containerization

Creates production-grade Docker configuration for an application, including multi-stage builds and docker-compose for local development.

## STEP 1: DETECT APPLICATION TYPE

Parse $ARGUMENTS for the application type, or detect from:
- `package.json` → Node.js
- `requirements.txt` or `pyproject.toml` → Python
- `go.mod` → Go
- `Cargo.toml` → Rust
- `pom.xml` or `build.gradle` → Java

## STEP 2: WRITE THE DOCKERFILE

Use a multi-stage build to minimize image size and separate build dependencies from runtime:

**Node.js example:**
```dockerfile
# Stage 1: Dependencies
FROM node:20-alpine AS deps
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production

# Stage 2: Builder
FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

# Stage 3: Runner
FROM node:20-alpine AS runner
WORKDIR /app
ENV NODE_ENV=production
RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs
COPY --from=deps /app/node_modules ./node_modules
COPY --from=builder /app/dist ./dist
USER nextjs
EXPOSE 3000
CMD ["node", "dist/index.js"]
```

Key rules:
- Use slim/alpine base images (not `node:20`, use `node:20-alpine`)
- Run as a non-root user
- Copy `package*.json` before source code (better layer caching)
- `RUN npm ci` not `npm install` (deterministic installs)
- Use `.dockerignore` to exclude `node_modules`, `.git`, `*.md`, test files

## STEP 3: CREATE .dockerignore

```
node_modules
.git
.gitignore
*.md
.env
.env.*
dist
coverage
.nyc_output
```

## STEP 4: WRITE docker-compose.yml (for local dev)

```yaml
version: '3.8'
services:
  app:
    build:
      context: .
      target: builder
    volumes:
      - .:/app
      - /app/node_modules
    ports:
      - "3000:3000"
    environment:
      - NODE_ENV=development
    command: npm run dev

  db:
    image: postgres:16-alpine
    environment:
      POSTGRES_DB: app_dev
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

## STEP 5: VERIFY

Build and test the image:
```bash
docker build -t app:test .
docker run --rm -p 3000:3000 app:test
```

Check image size: `docker images app:test`. Flag if > 500MB.

## ANTI-PATTERNS

- Using `node:20` (full image) instead of `node:20-alpine`: 3x larger
- Running as root inside the container
- Copying everything before `npm ci` (breaks layer caching)
- Storing secrets in the Dockerfile or image layers
- No `.dockerignore` (copies `node_modules` into the build context)
- Single-stage builds that include build tools in the production image

## OPTIMIZE AN EXISTING DOCKERFILE (F034)

When asked to optimize (not create) a Dockerfile:

1. **Lint first**: call the `docker_lint_dockerfile` pandactions tool (hadolint container; structured findings with rule/line/severity). Fix or explicitly waive each finding.
2. **Secrets before style**: the first thing to report is any secret baked into the image: `COPY .env`, credentials in `ENV`/`ARG` (ARGs persist in image history), key files caught by a broad `COPY . .`. Propose build args, runtime env, or BuildKit `--mount=type=secret` instead.
3. **Base image**: propose the smaller variant (`-alpine`/`-slim`/distroless) with the expected size delta (`docker_inspect_image`/`docker_image_history` give current sizes). Watch for native-deps pitfalls when suggesting alpine (glibc vs musl).
4. **Layer-cache wins**: manifests copied before source; version-pinned installs; combined `RUN` where it helps cache, split where it helps reuse; `.dockerignore` for bulky context.
5. **Multi-stage**: build tools out of the runtime stage; runtime as non-root.
6. Output a **unified diff** of the Dockerfile, apply it on approval, and offer a verification build (`docker_build_image`, confirm-gated).

## EDIT AN EXISTING COMPOSE STACK (F034)

When asked to change a running/defined stack ("add redis", "give api more memory"):

1. Locate the compose file, the stack's `com.docker.compose.project.config_files` label (via `docker_list_compose_stacks`) has the exact path; otherwise look in the project root.
2. Read it, apply the **minimal diff** for the request, don't reformat or rename unrelated services.
3. Validate with `docker_compose_config` before proposing `docker_compose_up` (confirm-gated) to apply.
4. Keep secrets in `.env` references; never inline them. For resource limits use `deploy.resources.limits` (compose v2 honours them with `docker compose`).

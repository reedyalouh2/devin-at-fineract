---
name: Fineract build - what the docs don't say yet
trigger_description: When building, compiling or testing apache/fineract, or when a Gradle command fails
status: ready
---
Facts about building Fineract that `CONTRIBUTING.md` doesn't cover yet (checked against `develop` on 2026-12-03).

- **Compiling needs Docker.** Since FINERACT-2069 (merged 2026-11-11), `:fineract-querydsl:querydslCodegen`
  starts a `postgres:17-alpine` container with Testcontainers to generate QueryDSL classes, and
  `fineract-core` depends on `fineract-querydsl`. Without a running Docker daemon almost every module fails
  with "QueryDSL SQL code generation failed". `CONTRIBUTING.md` doesn't mention it yet: its prerequisites
  list Java 25 and Gradle, and it says the unit tests need no services running (line 32).
- The task is cacheable and `org.gradle.caching=true` is set, so after one successful run the output comes
  from the Gradle build cache until a Liquibase changelog changes.
- `gradle.properties` asks for a 12 GB Gradle heap (`-Xmx12g`). If the machine has less memory, lower
  `-Xmx` in `~/.gradle/gradle.properties` but copy every `--add-exports` and `--add-opens` flag from the
  project's `org.gradle.jvmargs` line, or Error Prone fails during compilation.
- Java 25 toolchain, Gradle 9.9.0 through `./gradlew`. If you see `UnsupportedClassVersionError`, the
  default `java` is older than 25 (`CONTRIBUTING.md` > Integration tests).
- Spotless downloads the Eclipse formatter the first time it runs, so the first `spotlessCheck` needs network.
- Run the module you changed, not the whole build: `./gradlew :<module>:test --tests <TestClass>`. The
  `integration-tests`, `twofactor-tests`, `oauth2-tests` and E2E suites need a live Fineract instance; see
  `CONTRIBUTING.md` > Integration tests.
- After `build-core`, Fineract's CI (`.github/workflows/full-build-ci.yml`) runs about 18 jobs, including
  integration tests on PostgreSQL, MySQL and MariaDB, API backward compatibility, generated-client
  compatibility and Liquibase safety checks. Changing a REST response shape or an existing changeset will
  fail them.

# Devin's machine for Fineract

Devin works in a VM snapshot that you configure once and every session starts from. Getting this
right is most of the deployment: a session that spends its ACUs fighting the build never reaches the bug.

**Order matters for a fair comparison.** Run plain Devin (`run_tickets.py --arm baseline`) after steps 1
to 3 and before steps 4 to 6. Plain Devin should get a machine that can build Fineract, as any customer's
would, but none of this deployment's skills, Knowledge or pre-review check. Each side gets its own snapshot,
and each snapshot is checked before it's saved.

## 1. Repositories

Add your Fineract fork in Devin's repository setup, and give Devin access to the fork only, not to
apache/fineract: Devin pushes branches, and a person submits them. Every session branches from the fork's
`develop`, which you bring up to date with Fineract's once, just before the pilot, and then leave alone, so
both sides start from the same code. In the machine's terminal, add the upstream remote too, so Devin can
look through Fineract's latest history for fixes made since:

```bash
cd ~/repos/fineract
git remote add upstream https://github.com/apache/fineract.git
git fetch upstream develop
```

## 2. Java 25 and Docker

Fineract builds with a Java 25 toolchain. Docker is needed to **compile**, not just to run integration
tests: since FINERACT-2069 (2026-11-11), `:fineract-querydsl:querydslCodegen` starts PostgreSQL with
Testcontainers, and `fineract-core` depends on it. Install a JDK 25 (Fineract's CI uses Zulu 25) and make
sure `docker info` works for the user Devin runs as.

## 3. Warm the build

```bash
free -g          # Fineract's gradle.properties asks for a 12 GB heap
cd ~/repos/fineract
./gradlew :fineract-core:compileJava :fineract-loan:compileTestJava
./gradlew :fineract-loan:spotlessCheck
```

If the machine has less than about 16 GB, create `~/.gradle/gradle.properties` with the project's whole
`org.gradle.jvmargs` line and only a smaller `-Xmx`. Dropping the `--add-exports` flags breaks Error Prone.

The first run downloads dependencies, starts the QueryDSL container and fills the Gradle build cache. The
snapshot keeps that cache, which is the point: later sessions start warm.

Check the machine with a copy of the kit that you delete afterwards, since plain Devin mustn't find it:

```bash
git clone --depth 1 https://github.com/<you>/devin-at-fineract /tmp/kit
bash /tmp/kit/devin/machine/verify_machine.sh --build-only
rm -rf /tmp/kit
```

When every line says OK, save this snapshot for plain Devin, and run plain Devin from it.

## 4. The deployment kit

Add this repository (`devin-at-fineract`) to Devin's machine as well, cloned to `~/repos/devin-at-fineract`.
Devin finds this deployment's two skills in its `.agents/skills` folder: `fineract-bug-reproduction`
for the backlog check and `fineract-ticket-to-pr` for fixes. The fix skill calls
`checks/pre_review_check.py` from the kit. Fineract's own skills (`fineract-testing`, `fineract-database`) come
with the Fineract repository.

## 5. Knowledge

```bash
python3 pilot/sync_primitives.py            # shows what would change
python3 pilot/sync_primitives.py --apply    # uploads the ready entries in devin/knowledge
```

## 6. Check the machine

```bash
bash ~/repos/devin-at-fineract/devin/machine/verify_machine.sh
```

Take the snapshot only when every line says OK.

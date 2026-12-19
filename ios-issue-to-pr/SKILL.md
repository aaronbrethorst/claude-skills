---
name: ios-issue-to-pr
description: Fix a GitHub issue end-to-end in the OBA Pocket iOS repo (ios/OBAPocket.xcodeproj) — investigate the issue, implement and test with the XcodeBuildMCP CLI, validate with /code-review --fix, then push and open a PR that fixes the issue. Use when, working in an OBA Pocket checkout, the user says "fix issue N", "work on GitHub issue N", or asks to take an issue through implementation, simulator validation, code review, and a pull request, especially when they mention xcodebuildmcp, Xcode, Swift, Rust/UniFFI, or simulator UI tests. Not for other repos.
---

# iOS issue to PR

Take a GitHub issue from investigation through a reviewed pull request. Treat the issue's **Done when** list as the acceptance criteria.

**Never touch work that isn't yours.** Another session or the user may have uncommitted changes in the working tree. Note them in step 1, leave them alone, and never commit them: stage only the files you changed (including any that a `/code-review --fix` round in step 4 created or edited), by path (`git add <path> ...`), never `git add -A`, `git add .`, or `git commit -a`. Run `git status --short` before every commit and check that only your files are staged. If a file you need to edit already has someone else's uncommitted changes, stop and ask the user before editing it: staging that file by path would commit their changes along with yours.

More generally: **change and clean up only what you created, put shared state back the way you found it, and ask the user before any machine-wide action.** That covers simulators, background processes, ports, simulator settings (appearance, Dynamic Type, locale), and services. The cleanup steps below run once the PR is open; if you stop before that (to ask the user, or at the review's safety cap), first stop any fixture server you started and take back the intent-to-add marks step 4 made (`git reset --quiet -- <path> ...` for each new file you marked; the files stay on disk, untracked again, and step 4 marks them again before its next round): a marked file counts as tracked, so anyone's later `git commit -a` in this checkout would commit your unfinished file. Then tell the user what you're leaving in place so they can resume or delete it: the branch, the worktree path, and the UDID of the simulator you created. If you're leaving a worktree, also tell them what deleting it takes besides `git worktree remove`, since step 5's cleanup won't run: `mise trust --untrust <worktree-path>/mise.toml` (a later worktree at the same path would otherwise inherit the trust), deleting the XcodeBuildMCP build data for that worktree (give them the exact `~/Library/Developer/XcodeBuildMCP/workspaces/...` directory, computed as step 5 describes; it's several GB that nothing prunes), and, if you added `/.claude/worktrees/` to the exclude file, removing that line once no worktree is left under `.claude/worktrees/`. If you worked in place, also tell them the checkout's gitignored xcframework was built from your branch's Rust and that Xcode doesn't rebuild it, so after switching back they should run `mise run ios-xcframework` before building.

## Project facts

Use these values directly. If a command fails because one of them is wrong, discover the current value (`DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator discover-projects`, `DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator list-schemes`, `ls scripts/`) and use those instead.

| What | Value |
|---|---|
| Xcode project | `ios/OBAPocket.xcodeproj` |
| App scheme | `"OBA Pocket"` |
| Bundle id | `org.onebusaway.pocket` |
| Unit test target | `OBAPocketTests` |
| UI test target | `OBAPocketUITests` |
| String catalogs | `ios/OBAPocket/Support/Localizable.xcstrings` and `InfoPlist.xcstrings` (25 languages); `mise run ios-strings` syncs only `Localizable.xcstrings` |
| Regions fixture server | `scripts/serve-regions-fixture.py`, fixtures in `ios/OBAPocketUITests/Fixtures/regions` |
| Rust → xcframework | `mise run ios-xcframework` |

## 1. Read the issue and repo state

Every path in this skill (`ios/OBAPocket.xcodeproj`, `scripts/...`, the paths `git status --short` prints) is relative to the checkout's top level, so run every command from there, whether you work in place or in a worktree. If the session started in a subdirectory (such as `ios/`), the top level (`git rev-parse --show-toplevel`) is outside the session's working directory and a `cd` to it doesn't carry over to the next Bash call: start each command with `cd <top-level> && ` instead.

Run these in parallel before touching code:

```sh
gh issue view <number> --json title,body,labels,state,comments,assignees,closedByPullRequestsReferences
gh repo view --json defaultBranchRef -q .defaultBranchRef.name
gh api user -q .login
gh pr list --search "#<number> in:title,body" --state all --limit 100 --json number,title,body,state,headRefName,author,url
git status --short
git branch --show-current
git branch --list "*<number>*"
git ls-remote --heads origin "*<number>*"
git worktree list
git log --oneline -5
```

`gh api user` gives the user's GitHub login (the account `gh` is signed in as): compare assignees, PR authors, and branch owners against it below, not against the git author name. If the issue is closed, or assigned to someone other than the user, stop and ask the user before doing any work: it may already be fixed, or someone else may be working on it.

Read the issue's checklist, mockups, and "Where it is now" file pointers. Inspect every pointed-to file and its tests.

Record the output of `git status --short` now: these are the pre-existing changes covered by the rule at the top. If some of them look like earlier work on this same issue, they may still belong to another session working on it right now: ask the user before building on them or treating those files as yours.

The PR search matches the number as text, so check each hit's title or body actually references `#<number>` (`closedByPullRequestsReferences` lists the PRs linked to the issue). The branch globs match by substring (`*12*` also matches `issue-123`), and a branch that `ls-remote` lists but the local list doesn't exists only on the remote (pushed from another machine, perhaps with no PR): treat it as an existing branch for this issue, not a name to reuse for a new one, or the push in step 5 would be rejected, so confirm a branch's name or commits are really for this issue before using it. If an **open** PR for this issue exists, check its author (`gh pr view <pr> --json author,headRepositoryOwner,isCrossRepository`): continue on it only if it's yours or the user's and lives in this repo; otherwise ask the user how to proceed rather than pushing to someone else's branch. Likewise continue on an unmerged branch for this issue only if it's yours or the user's. A merged or closed PR is context only: read it, but don't build on its branch. Its branch may still exist locally or on the remote, often under the very name you'd pick (same issue, same slug), so give a new branch a name that neither `git branch --list` nor `git ls-remote` showed: otherwise `git switch -c` and `git worktree add -b` fail, and the push in step 5 is rejected. Likewise, if `.claude/worktrees/issue-<number>` already exists for such an old branch, put the new worktree at another path (`.claude/worktrees/issue-<number>-2`). If `git worktree list` shows this issue's branch already checked out in a linked worktree other than the current checkout (one left in place by an earlier run that stopped early; the first line of `git worktree list` is always the main checkout, which this rule doesn't cover — if the current checkout is on the issue's branch, follow the in-place rules below), don't create another: `git worktree add` would refuse the path or the branch. Enter that worktree with `EnterWorktree` and bring it up to date as described below; if you can't tell that it's yours or the user's, ask the user first. A run that stops early never commits, so that worktree may hold its uncommitted changes, which the `git status --short` above (run in the original checkout) didn't see: run `git status --short` again inside the worktree and treat what it shows like the earlier work on this issue described above. Ask the user before building on it; once they agree, those files are yours to edit, review, and commit with the rest of the fix. To continue on an existing branch, first `git fetch origin <branch>` (if the branch is on the remote), so a branch that exists only there, such as an open PR's, can be checked out. Then follow the same rule as for a new one below: with an empty `git status --short` on the default branch (or already on `<branch>`), `git switch <branch>` in place; with an empty status on any other branch, stop and ask the user, as for a new branch below; with changes that aren't yours, use a worktree instead (`git worktree add "$(git rev-parse --show-toplevel)/.claude/worktrees/issue-<number>" <branch>`, entered as described below). If `<branch>` is the branch this checkout is already on, `git worktree add` refuses it (a branch can be checked out in only one place), and the uncommitted changes on it may be another session's work on this issue: stop and ask the user. Then bring it up to date before building on it: if `origin/<branch>` exists, `git merge --ff-only origin/<branch>`. A stale local copy would miss commits pushed from elsewhere, and the push in step 5 would be rejected. If the fast-forward fails because the branches have diverged, or because uncommitted changes (such as a reused worktree's) touch files it would update, stop and ask the user, and never stash or discard those changes to get past it. Otherwise, run `git fetch origin <default-branch>` and create `issue-<number>-<short-slug>` from the remote branch, not the local one: branching from the local default branch would put any unpushed commits on it into your PR.

- If `git status --short` was empty and the current branch is the default branch, switch in place: `git switch -c issue-<number>-<short-slug> origin/<default-branch>`.
- If it showed changes that aren't yours, whatever branch this checkout is on, don't switch branches in this checkout. The checkout's branch is shared, so switching would move the other session onto your branch (its next commit would land in your PR), and `git switch` refuses outright when their changes touch files that differ on `origin/<default-branch>`. Never stash or discard their changes to get past that. Create a worktree instead: `git worktree add "$(git rev-parse --show-toplevel)/.claude/worktrees/issue-<number>" -b issue-<number>-<short-slug> origin/<default-branch>` (anchored at the checkout's top level, so a session started in a subdirectory such as `ios/` doesn't put it at `ios/.claude/worktrees/`, where the root-anchored exclude line below wouldn't cover it), then switch the session into it with the `EnterWorktree` tool (`path` set to the worktree's absolute path). This skill is the instruction to work in a worktree that `EnterWorktree` and `ExitWorktree` ask for: use them where this skill says to, without waiting for the user to say "worktree", and call `ExitWorktree` only with `action: "keep"` at the points this skill names. Run every later command from the worktree's top level, not a subdirectory: XcodeBuildMCP keys its build data by the directory its commands run in, and step 5's cleanup deletes only the top level's. Keep it under `.claude/worktrees/`: `EnterWorktree` accepts only paths listed in `git worktree list`, and only paths there if the session is already in a worktree. Before entering it, run `git status --short` in the original checkout: if it now shows `?? .claude/` or `?? .claude/worktrees/` (the worktree, which the other session could otherwise commit with a `git add -A`), append `/.claude/worktrees/` to the file `git rev-parse --git-path info/exclude` prints (not `.gitignore`; inside a worktree `.git` is a file, so don't write `.git/info/exclude` by hand), and remember that you added it, so step 5's cleanup can take the line out again. A `cd` into a directory outside the session's working directory doesn't carry over to the next Bash call, and `/code-review` in step 4 reviews the session's working directory, so without `EnterWorktree` it would review and "fix" the original checkout, the other session's changes included. Use the worktree's absolute paths for every Read and Edit. mise trusts config files by path, so a new worktree's `mise.toml` is untrusted and every `mise run` there fails until you run `mise trust <worktree-path>/mise.toml` once (it's the same repo config the user already trusts in the original checkout). Build the Rust xcframework there before the first Swift build or `ios-strings` run (see step 3): it's gitignored, so a new worktree doesn't have it. Once the PR is open, leave it with `ExitWorktree` (`action: "keep"`) and then remove it (`git worktree remove <path>`).

If `git status --short` was empty but you're on some other branch that isn't for this issue, stop and ask the user which branch to use rather than switching away from it or committing to it.

If `git status --short` showed only earlier work on this issue that the user told you to build on (see above), those files are now yours: if you're already on this issue's branch, stay on it; if you're on the default branch and step 1 found an existing branch for this issue that you're continuing on (see above), bring the branch up to date before switching, since `git merge --ff-only` refuses to run over uncommitted changes to the files it would update: if `origin/<branch>` exists, `git fetch origin <branch>:<branch>` fast-forwards the local branch (or creates it) without checking it out, and refuses if the branches have diverged (then stop and ask the user). Then `git switch <branch>` carries them onto it, rather than creating a second branch for the same issue; if you're on the default branch and there's no such branch, `git switch -c issue-<number>-<short-slug> origin/<default-branch>` carries them onto the new branch (if either `git switch` refuses because they touch files that differ on `origin/<default-branch>`, stop and ask the user, and never stash or discard them); on any other branch, stop and ask the user. Don't use a worktree for them: a new worktree starts from a clean checkout and wouldn't contain them. If `git status --short` showed both (earlier work the user told you to build on and changes that aren't yours), neither rule works: a worktree would leave the earlier work behind, and working in place would put the other changes on your branch. Stop and ask the user how to proceed.

## 2. Implement in the project's existing style

Follow the surrounding code's naming, comments, localization, and test patterns.

Localize every user-visible or VoiceOver string in `Localizable.xcstrings` (the app's name and location prompt are in `InfoPlist.xcstrings`), except text that exists only inside `#if DEBUG`: show that with `Text(verbatim:)` and keep it out of the catalog, since Release builds and archives mark such strings stale and `LocalizationTests` then fails (see `ios/README.md`). Reuse an existing catalog key when one already says what you need. After adding or changing a string in code, run `TMPDIR=<new-empty-dir> DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run ios-strings` (see `ios/README.md`; it builds the app, so first build the Rust xcframework as step 3's "Build and unit tests" describes) to put it in the catalog in Xcode's order and format, rather than adding the entry by hand, then translate it into every language. The task builds into `$TMPDIR/oba-pocket-strings` and syncs every `.stringsdata` file it finds there, so with the default `TMPDIR` it shares that directory with runs from other checkouts (another session's, run earlier or at the same time) and can add their strings to your catalog: give it a new empty directory of your own each time (in your scratch space), and delete it afterward. It also builds whatever is in the working tree, so if you're working in place, run `git status --short` right before it: if a file that isn't yours (not in step 1's record, or changed since) has appeared, another session has started working in this checkout, and the sync would add its strings to the catalog you commit. Stop and ask the user rather than running it. After every run, check `git diff` on `Localizable.xcstrings` adds only the keys your change uses. `LocalizationTests` checks only the entries already in the catalog, so a string the sync never added passes the tests but stays English everywhere; and a catalog not written exactly as Xcode writes it gets rewritten whole on the next Xcode build. `ios-strings` never touches `InfoPlist.xcstrings`: for a new or changed Info.plist string (a new usage description, say), edit that catalog yourself, keeping the existing entries' order and Xcode's formatting, add every language, and check that `LocalizationTests` covers the new key.

When the issue asks for visual behavior, put the layout/model logic somewhere unit-testable, then make the view use it. Don't only check the screenshot: also cover the state model, hit testing, accessibility labels and values, every appearance the screen supports (light, dark, and any map styles), and large Dynamic Type.

## 3. Build and test with XcodeBuildMCP

Load the `xcodebuildmcp-cli` skill first.

### Developer directory

List the installed Xcodes with `ls -d /Applications/Xcode*.app`: the glob also matches the `Xcodes.app` version manager, which has no `Contents/Developer`, so skip it and check that `<app>/Contents/Developer` exists. Read each one's version (`/usr/libexec/PlistBuddy -c 'Print CFBundleShortVersionString' <app>/Contents/Info.plist`) and use the one matching the Xcode CI builds with (`DEVELOPER_DIR` in the `ios` job of `.github/workflows/ci.yml`), matching by version, not by path: CI's runner names its apps `Xcode_<version>.app`, while a local install may be `Xcode.app` or `Xcode-<version>.app`. If none matches, use what `xcode-select -p` points to when it's inside an Xcode app, otherwise the newest non-beta Xcode. That app's `Contents/Developer` is `<xcode-dev-dir>`. Every Bash call is a fresh shell, so exported variables don't carry over: start **every** `xcodebuildmcp`, `xcrun`, and `mise` command with `DEVELOPER_DIR=<xcode-dev-dir>`, writing out the real path (`/Applications/<Xcode>.app/Contents/Developer`) each time. Without it, XcodeBuildMCP fails with `unable to find utility "simctl"`.

CI builds all its Rust with `RUSTFLAGS: -D warnings` (the workflow's top-level `env` in `.github/workflows/ci.yml`), so a compiler warning that only `cargo build` sees (in the `nostd` builds, the xcframework's iOS targets, or the Android core, none of which `lint`'s Clippy run covers) passes locally but fails there. Put `RUSTFLAGS='-D warnings'` right after the `DEVELOPER_DIR=...` prefix on **every** `mise run` (and on the `cargo build` for the fixture bundles below), always with that same value: a run with different `RUSTFLAGS` rebuilds all the Rust from scratch.

### Build and unit tests

Before the first Swift build or `ios-strings` run (step 2's `ios-strings` builds the app too, so this comes before it), wherever you work (in place or in a worktree), run `DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run ios-xcframework` once. The xcframework and its generated Swift bindings are gitignored, so a checkout may have none, or ones built from another revision's Rust (before you switched branches, or before the default branch moved): the app would then fail to build, or build and test against the wrong core.

Create your own simulator for this run and use it for every test run and every screenshot, never an existing one. An existing simulator may be in use by the user or another session, and every run changes the app on it: `simulator test` and `build-and-run` install your build over whatever app is there (the app's unit tests run inside the app, so even a unit-test run does this), UI tests leave their data behind (a fixture test saves the fixture region, pointing the app at a server that will soon stop) and change the simulator's appearance (`WalkthroughUITests` switches it to dark and then to light), and the full UI test run below needs first-launch state, as CI's clean simulator gives it. Use the device type CI tests on (`IOS_SIMULATOR` in `.github/workflows/ci.yml`, `iPhone 18 Pro` at the time of writing; the layout and UI tests are written against it) and the newest iOS runtime of your Xcode, from the lists below, then create and boot it:

```sh
DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl list devicetypes
DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl list runtimes
DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl create "OBA Pocket issue-<number>" <device-type-id> <runtime-id>
DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl bootstatus <UDID> -b
```

`simctl create` prints the new simulator's UDID. Keep it until the PR is open, since step 4 re-runs tests on it, then delete it.

`simulator test` builds before it tests, so you don't need a separate `simulator build`; use one only when you want compile errors without running tests:

```sh
DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator test --project-path ios/OBAPocket.xcodeproj --scheme "OBA Pocket" --simulator-id <UDID> \
  --extra-args=-only-testing:OBAPocketTests/<Suite>
```

Pass one `--extra-args=-only-testing:...` per suite. Check the result's `onlyTesting` list (with `--output json`) names the suites you meant: an empty list means the whole plan ran.

If Rust/FFI changed, before Swift builds/tests:

```sh
DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run ci
DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run ios-xcframework
DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run --skip-deps ios-test
```

`mise run ci` is the workspace-wide set of Rust checks (`fmt`, `lint`, `test`, `nostd`, `deny`, `deny-firmware`): run it whole rather than testing only the crates you changed, since a change to one crate can break the crates that depend on it. Locally, `test` skips the Postgres backend's tests (with a `WARNING: SKIPPED` note) unless `POCKET_TEST_DATABASE_URL` names a test database (see `docs/server-state.md`): if the change touches server storage or the compile pipeline, set it to a database the user gave you, or say in the PR body that the Postgres tests were skipped. `ios-test` runs the `OBAPocketCore` Swift package's tests against the new bindings, which the app's test targets don't cover; also run it (after `ios-xcframework`) whenever you change Swift code under `ios/OBAPocketCore`, even with no Rust change. A Rust core change can also break the Android app's Kotlin side: CI's `android` job runs `android-check`, then `android-release-build` (R8 shrinking can strip the bindings' classes, which only a release build catches), then `android-test` on an emulator. If the Android toolchain is installed, run `DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run android-check`, then `DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run --skip-deps android-release-build`. Run `mise run --skip-deps android-test` (same prefixes) only if an emulator or phone is already running and the user says you may use it, since its instrumented tests install the app on that device. Say in the PR body which of the three weren't run. If the change touches the region bundle format, rebuild the fixture bundles the fixture UI tests serve (`RUSTFLAGS='-D warnings' cargo build --release --locked -p oba-pocket-compile --bin pocket-compile`, then `python3 scripts/build-regions-fixture.py`; see `ios/README.md`) and commit them with the fix, or those tests run against stale bundles.

Don't count on GitHub CI to catch what you skip: the repo's CI workflow may be set to run only when started by hand (check `on:` in `.github/workflows/ci.yml`), so these local runs may be the only checks the change gets. Read that workflow's jobs and run the local equivalent of every one the change could affect, not only the ones named here: for example, a change to `db/queries` or the migrations needs `mise run db-queries` (then check `crates/oba-pocket-pg` has no drift) against a scratch database the user gave you, and a change to the server or its container needs `mise run image-check` (Docker). For any you can't run, say in the PR body which ones and why. The `ios` job's tasks are the exception: the test pass below stands in for them, so don't run `mise run ios-app-test` or `mise run ios-regions-test` yourself. They target the simulator named by `IOS_SIMULATOR` (`iPhone 18 Pro` by default), a shared one, and `ios-regions-test` uninstalls the app on it.

**The test pass:** iterate on the touched suites, then finish with one full run of all app unit tests and all UI tests that don't need the fixture server (one call with no `-only-testing` args, the same tests CI's `ios-app-test` runs; the fixture suites skip themselves without `REGIONS_URL`), plus every fixture UI test below and `DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run --skip-deps ios-test` (after `ios-xcframework`), whatever the change touched: CI's `ios` job runs `ios-test`, `ios-app-test`, and `ios-regions-test` on every change, and with CI off this pass stands in for it. CI runs the full set on a clean simulator, so if any tests or screenshots already ran on it, uninstall the app before the full run: the app keeps the fixture region from that run, pointed at a fixture server that may no longer be running, and the non-fixture UI tests would start from that state instead of a clean one.

### Fixture UI tests

1. Check the port first with `lsof -i :8775`. If something is already listening and it isn't a fixture server you started, pick another free port and use it below. Then start the fixture server with the Bash tool's `run_in_background` (not a trailing `&`), and note its task id:

   ```sh
   python3 scripts/serve-regions-fixture.py --port 8775 --dir ios/OBAPocketUITests/Fixtures/regions
   ```

   Before running any test against it, check that it's up: `curl -sf http://127.0.0.1:8775/manifest.json` must succeed (retry for a few seconds), and the background task must still be running (it exits if it can't bind the port, and the `curl` could then be answered by someone else's server). Otherwise the fixture tests fail for reasons that have nothing to do with the change.

2. Run the UI tests with the fixture URL passed through XcodeBuildMCP's `testRunnerEnv` (it adds the `TEST_RUNNER_` prefix itself). Batch tests that don't need first-launch state into one call with several `-only-testing` args. Run each test that does need first-launch state in its own call, uninstalling the app right before it: the first such test leaves data behind, so a second one in the same call would no longer see first launch. The `ios-regions-test` task in `mise.toml` shows which existing tests need a fresh install and which can share one (each `fresh` line starts a new group): follow its grouping, and add any new fixture test to it the same way. Uninstalling wipes the app's data, and even a test that shares an install saves the fixture region in it, which is one more reason these run only on the simulator you created (see above):

   ```sh
   DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl bootstatus <UDID> -b
   DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl uninstall <UDID> org.onebusaway.pocket
   DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator test --project-path ios/OBAPocket.xcodeproj --scheme "OBA Pocket" --simulator-id <UDID> \
     --extra-args=-only-testing:OBAPocketUITests/<Suite>/<test> \
     --json '{"testRunnerEnv":{"REGIONS_URL":"http://127.0.0.1:8775/"}}'
   ```

   The fixture suites call `XCTSkip` when `REGIONS_URL` doesn't reach them, and a skipped test doesn't fail the run. Name the fixture tests one by one (`<Suite>/<test>`), never by whole suite: some tests in these suites are steps for checking by hand and skip by design without other variables (`MultiRegionUITests` steps need `STEP`, `RegionMoveUITests` needs `FEED_URL`), so a whole-suite run reports skips that aren't failures. Check the results list every test you named as passed, not skipped; treat a skip of a named test as a failure and fix how the URL is passed.

3. When the UI tests and any screenshots that need fixture data are done, stop the fixture server by its task id. If step 4 later re-runs UI tests, start it again the same way (checking the port first) and stop it afterward.

### Screenshots

A screenshot only proves something if the app is showing the state in question, and a test run leaves the app closed. For each of the issue's visual states, launch the app (`DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator build-and-run --project-path ios/OBAPocket.xcodeproj --scheme "OBA Pocket" --simulator-id <UDID>`), drive it into that state with the `ui-automation` workflow (`snapshot-ui`, then tap, each with `--simulator-id <UDID>`: without it they use XcodeBuildMCP's session-default simulator, which may be the user's), and only then capture with `DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator screenshot --simulator-id <UDID>` and actually look at the image.

The `ui-automation` commands don't run in the CLI process: they go to a background XcodeBuildMCP daemon, one per workspace, which keeps the environment of the command that started it, so the `DEVELOPER_DIR` prefix on a later command doesn't reach it. Before the first one, run `DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp daemon status`. If no daemon is running, the first `ui-automation` command starts one with your `DEVELOPER_DIR`. If one is already running and you didn't start it (another session in this checkout, or one started without `DEVELOPER_DIR` or with another Xcode), it may be in use: ask the user before `DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp daemon restart`. A daemon you started exits after 10 idle minutes; stop it with `xcodebuildmcp daemon stop` in step 5's cleanup.

For states that need region data, keep the fixture server running and point the app at it the way the UI tests do: the app takes the server from the launch argument `-developerRegionsURL <url>` (see `RegionsUITests.swift`), not from an environment variable. Pass it to `build-and-run` through `--json` (a flag value starting with `-` can be misread as an option):

```sh
DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator build-and-run --project-path ios/OBAPocket.xcodeproj --scheme "OBA Pocket" --simulator-id <UDID> \
  --json '{"launchArgs":["-developerRegionsURL","http://127.0.0.1:8775/"]}'
```

It relaunches the app if it's already running, so the argument takes effect. Without the argument, the app talks to the real regions server and the screenshot shows the wrong data. The app saves the fixture region in its data, so a later test run on this simulator must start from a fresh install (see the test pass above). The same goes for screenshots that shouldn't show fixture data: if any fixture test or fixture screenshot already ran on this simulator, the app still holds the fixture region (pointed at a server that may have stopped), so before those screenshots uninstall the app (`DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl bootstatus <UDID> -b`, then `DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl uninstall <UDID> org.onebusaway.pocket`) and let `build-and-run` install it fresh.

Before changing appearance or Dynamic Type, record the current values (`DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl ui <UDID> appearance` and `... content_size`). Take all the screenshots in one appearance first, then switch once with `DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp simulator-management set-appearance --simulator-id <UDID> --mode <light|dark>`, take the others, and set both settings back to the values you recorded (`DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl ui <UDID> content_size <value>` for Dynamic Type) so later test runs see the defaults.

### When the simulator misbehaves

If a simulator or test runner hangs, or installs fail with missing `installcoordinationd` directories, first try a fresh simulator: `DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl create ...`, boot it, and use its UDID from then on (for every later test run, screenshot, and the cleanup in step 5). Shut down and delete the simulator you created before it (`xcrun simctl shutdown`, then `delete`, each with `DEVELOPER_DIR`) so it isn't left behind, and if you stop early, give the user the UDID of every simulator you created that still exists. The new simulator has never run anything, so the test pass's first full run on it needs no uninstall. Restarting the CoreSimulator service kills **every** simulator on the machine, so it needs the user's yes first.

### When a test disagrees with the UI

If a test reveals a layout or geometry mismatch, log the actual runtime values temporarily (remove the logging before committing) and fix the underlying model rather than loosening the test.

## 4. Validate with /code-review

Always run this step. Review before committing, so the review sees the whole change. The review reads the change through `git diff`, which leaves out untracked files, so before each round mark every new file in the change with `git add -N <path> ...`, including any an earlier round's fixes created (check `git status --short` for new `??` entries after each round) (intent-to-add, by path, so it shows in `git diff HEAD` without staging its contents). `/code-review` reviews the whole working tree, so if step 1 recorded pre-existing changes that aren't yours, it will see and may "fix" them too. Before each round, run `git status --short` again: a changed file that isn't yours and wasn't in step 1's record (another session may have started working in this checkout since) counts as a pre-existing change too. Then copy all of those files to a scratch directory (copy the files themselves, not `git diff`: untracked `??` files don't show up in `git diff`), compare after it, and ignore findings that are only about them. If a file differs from your copy, check the round's reported fixes: restore the file from your copy only when the round's own edits account for every difference. If it also changed in ways the round didn't report, its owner may have edited it meanwhile, so ask the user instead of overwriting it.

1. Run the review loop from the `go` skill's Step 3: invoke `/code-review high --fix` through the Skill tool (never a nested `claude` process), naming the level so the gate doesn't depend on whichever level was typed last; use another level only if the user asks for it, and repeat until a round fixes zero merge blockers. Use that step's definition of a merge blocker and its 5-round safety cap.
2. Read every finding and every fix it applied. After any edit, re-run step 3's checks for what the edit touched: if it changed Rust or FFI code, the Rust commands (`mise run ci`, `mise run ios-xcframework`, `mise run --skip-deps ios-test`) first, so the Swift tests don't run against a stale core; `ios-test` for a change under `ios/OBAPocketCore`; `ios-strings` and the translations for a changed user-visible string (step 2); then the test pass.
3. If the review declines a substantive finding as a design decision, decide it yourself when one option clearly preserves existing behavior: take that option, add a regression test for it, and note it in the PR body. If neither option clearly preserves behavior, leave it and list it in the PR body for the reviewer, unless it looks like a merge blocker: then stop and ask the user before pushing, as the `go` skill's Step 3 requires.

## 5. Open the pull request

Commit your changes, following the staging rule at the top. Pass the message through a quoted heredoc (`git commit -F - <<'EOF'` ... `EOF`) or a single-quoted string, never a plain double-quoted one, for the same reason as the PR body below.

Push (never force-push unless asked). `gh pr list --head <branch> --json number,author,headRepositoryOwner,isCrossRepository` matches by branch name alone, so it also lists PRs from forks whose branch has the same name: only a PR whose head lives in this repo (`isCrossRepository` false) and that's yours or the user's is your branch's PR. If there is one, update its body with `gh pr edit`: `--body` replaces the whole description, so first read the current one (`gh pr view <pr> --json body -q .body`) and keep what's there, adding or updating your sections rather than discarding it. Otherwise create one:

```sh
git push -u origin <branch>
gh pr create --base <default-branch> --head <branch> --title '<under 70 chars>' --body "$(cat <<'EOF'
<summary, tests run, review notes>
EOF
)"
```

Pass the body through a quoted heredoc (as above, or `--body-file`), never as a plain double-quoted string: the body contains commands in backticks, and inside double quotes the shell would run them. Do the same for `gh pr edit --body`. Single-quote the title for the same reason, since titles often name a type in backticks (write an apostrophe in it as `'\''`).

The body must include `Fixes #<number>` and the exact validation performed: commands, suites, simulator, and the screenshots you checked.

Assign the issue: to the user the request names, or to yourself if it names nobody. Then verify:

```sh
gh issue edit <number> --add-assignee <login-or-@me>
gh issue view <number> --json assignees,state,url
```

Now clean up what you created or changed, as steps 1 and 3 describe: stop any fixture server still running (by its task id); stop the XcodeBuildMCP daemon if you started it (`DEVELOPER_DIR=<xcode-dev-dir> xcodebuildmcp daemon stop`, run in the same directory as the `ui-automation` commands, before leaving a worktree); shut down and delete the simulator you created (`DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl shutdown <UDID>`, then `DEVELOPER_DIR=<xcode-dev-dir> xcrun simctl delete <UDID>`); delete the `ios-strings` `TMPDIR` directories; and if you worked in a worktree you created, or one an earlier run of this skill left in place and step 1 reused, delete the XcodeBuildMCP build data it made for that worktree: XcodeBuildMCP keys its DerivedData, logs, and result bundles by the directory its commands ran in, at `~/Library/Developer/XcodeBuildMCP/workspaces/<basename>-<first 12 hex digits of the SHA-256 of the worktree's real path>` (`printf %s "$(realpath <worktree-path>)" | shasum -a 256 | cut -c1-12`), several GB that nothing prunes once the worktree is gone. Check that the directory exists and its name starts with the worktree's basename before you `rm -rf` it, and never delete the original checkout's, which the user's own runs share. Then leave the worktree with `ExitWorktree` (`action: "keep"`), revoke the trust you gave its config (`mise trust --untrust <worktree-path>/mise.toml`, since mise trusts by path and a later worktree at the same path would inherit it), and remove it (`git worktree remove <path>`). If you added `/.claude/worktrees/` to the repo's exclude file in step 1, remove that line once no worktree is left under `.claude/worktrees/`. If you worked in place and switched this checkout's branch in step 1, switch it back to the branch `git branch --show-current` showed then (`git switch <original-branch>`), so the next session doesn't find the checkout on a PR branch; do this only if `git status --short` is empty, and otherwise leave the branch as it is and tell the user. Once you've switched back, rebuild the xcframework on the original branch (`DEVELOPER_DIR=<xcode-dev-dir> RUSTFLAGS='-D warnings' mise run ios-xcframework`): it's gitignored, so switching back left the one you built from your branch's Rust, and the Xcode project has no build phase that rebuilds it, so the user's next Xcode build would use your branch's core. If you can't rebuild it, tell the user to run that before building.

Report the PR URL, the test results, and any review notes left for the reviewer.

---
name: ios-issue-to-pr
description: Fix a GitHub issue end-to-end in the OBA Pocket iOS repo (ios/OBAPocket.xcodeproj) — investigate the issue, implement and test with the XcodeBuildMCP CLI, validate with /code-review --fix, then push and open a PR that fixes the issue. Use when, working in an OBA Pocket checkout, the user says "fix issue N", "work on GitHub issue N", or asks to take an issue through implementation, simulator validation, code review, and a pull request, especially when they mention xcodebuildmcp, Xcode, Swift, Rust/UniFFI, or simulator UI tests. Not for other repos.
---

# iOS issue to PR

Take a GitHub issue from investigation through a reviewed pull request. Treat the issue's **Done when** list as the acceptance criteria.

**Never touch work that isn't yours.** Another session or the user may have uncommitted changes in the working tree. Note them in step 1, leave them alone, and never commit them: stage only the files you changed, by path (`git add <path> ...`), never `git add -A`, `git add .`, or `git commit -a`. Run `git status --short` before every commit and check that only your files are staged.

## Project facts

This skill is written for OBA Pocket. Confirm these before relying on them; if the repo has diverged, discover the current values (`xcodebuildmcp simulator discover-projects`, `xcodebuildmcp simulator list-schemes`, `ls scripts/`) and use those instead.

| What | Value |
|---|---|
| Xcode project | `ios/OBAPocket.xcodeproj` |
| App scheme | `"OBA Pocket"` |
| Bundle id | `org.onebusaway.pocket` |
| Unit test target | `OBAPocketTests` |
| UI test target | `OBAPocketUITests` |
| String catalog | `Localizable.xcstrings` (25 languages) |
| Regions fixture server | `scripts/serve-regions-fixture.py`, fixtures in `ios/OBAPocketUITests/Fixtures/regions` |
| Rust → xcframework | `mise run ios-xcframework` |

## 1. Read the issue and repo state

Run these in parallel before touching code:

```sh
gh issue view <number> --json title,body,labels,state,comments,assignees
gh repo view --json defaultBranchRef -q .defaultBranchRef.name
gh pr list --search "<number> in:title,body" --state all --json number,title,state,headRefName,url
git status --short
git branch --show-current
git branch --list "*<number>*"
git log --oneline -5
```

Read the issue's checklist, mockups, and "Where it is now" file pointers. Inspect every pointed-to file and its tests.

Record the output of `git status --short` now: these are the pre-existing changes you must not commit. If some of them are clearly earlier work on this same issue, build on them rather than overwriting them, and treat those files as yours.

If a branch or PR for this issue already exists, check it out and continue there instead of starting a new one. Otherwise, if the current branch is the default branch, create `issue-<number>-<short-slug>` (`git switch -c` carries uncommitted changes along untouched).

## 2. Implement in the project's existing style

Follow the surrounding code's naming, comments, localization, and test patterns.

Localize every user-visible or VoiceOver string in `Localizable.xcstrings`. Reuse an existing catalog key when one already says what you need; when you must add a key, translate it into all 25 languages and keep Xcode's key order so the diff stays small.

When the issue asks for visual behavior, put the layout/model logic somewhere unit-testable, then make the view use it. Don't only check the screenshot: also cover the state model, hit testing, accessibility labels and values, every appearance the screen supports (light, dark, and any map styles), and large Dynamic Type.

## 3. Build and test with XcodeBuildMCP

Load the `xcodebuildmcp-cli` skill first.

**Every Bash call is a fresh shell:** environment variables exported in one call are gone in the next. Put any variable the command needs on the same command line.

### Developer directory

Check `xcode-select -p`. If it points at `/Library/Developer/CommandLineTools`, find Xcode with `ls -d /Applications/Xcode*.app` (pick the newest) and prefix **every** `xcodebuildmcp`, `xcrun`, and `mise` command with it:

```sh
DEVELOPER_DIR=/Applications/<Xcode>.app/Contents/Developer xcodebuildmcp ...
```

Without it, XcodeBuildMCP fails with `unable to find utility "simctl"`. The examples below write this prefix as `$DEV`; spell it out in the real command.

### Build and unit tests

Discover commands from the CLI itself:

```sh
xcodebuildmcp --help
$DEV xcodebuildmcp simulator list
```

Build:

```sh
$DEV xcodebuildmcp simulator build --project-path ios/OBAPocket.xcodeproj --scheme "OBA Pocket" --simulator-id <UDID>
```

Test with `xcodebuildmcp simulator test` and one `--extra-args "-only-testing:<Target>/<Suite>"` per suite. XcodeBuildMCP already keeps a stable derived-data folder per workspace, so builds are reused between calls.

If Rust/FFI changed, before Swift builds/tests:

```sh
cargo fmt --all -- --check
cargo test -p <changed-crates> --locked
cargo clippy -p <changed-crates> --all-targets --locked -- -D warnings
$DEV mise run ios-xcframework
```

Run the touched suites first, then all app unit tests (`--extra-args "-only-testing:OBAPocketTests"`), not just the touched suite.

### Fixture UI tests

1. Start the fixture server with the Bash tool's `run_in_background` (not a trailing `&`), and note its task id:

   ```sh
   python3 scripts/serve-regions-fixture.py --port 8775 --dir ios/OBAPocketUITests/Fixtures/regions
   ```

   If port 8775 is taken (`lsof -i :8775`), and the listener isn't a fixture server you started, pick another port and use it below.

2. For each test that needs a fresh state, uninstall the app first, then run the test with the fixture URL passed through XcodeBuildMCP's `testRunnerEnv` (it adds the `TEST_RUNNER_` prefix itself):

   ```sh
   $DEV xcrun simctl uninstall <UDID> org.onebusaway.pocket || true
   $DEV xcodebuildmcp simulator test --project-path ios/OBAPocket.xcodeproj --scheme "OBA Pocket" --simulator-id <UDID> \
     --extra-args "-only-testing:OBAPocketUITests/<Suite>/<test>" \
     --json '{"testRunnerEnv":{"REGIONS_URL":"http://127.0.0.1:8775/"}}'
   ```

3. When the UI tests are done, stop the fixture server by its task id.

### Screenshots

Capture screenshots with `xcodebuildmcp simulator screenshot --simulator-id <UDID>` and actually look at them for each of the issue's visual states. Check dark mode with `xcodebuildmcp simulator-management set-appearance --simulator-id <UDID> --mode dark`, and set `--mode light` again afterwards.

### When the simulator misbehaves

If a simulator or test runner hangs, or installs fail with missing `installcoordinationd` directories, first try a fresh simulator: `xcrun simctl create ...`, boot it, and use its UDID. Shut down and delete only simulators you created.

Restarting the CoreSimulator service kills **every** simulator on the machine, including ones other sessions are using. Do it only after asking the user and getting a yes.

### When a test disagrees with the UI

If a test reveals a layout or geometry mismatch, log the actual runtime values temporarily (remove the logging before committing) and fix the underlying model rather than loosening the test.

## 4. Validate with /code-review

Always run this step. Review before committing, so the review sees the whole change:

1. Invoke `/code-review --fix` through the Skill tool, from the repo root. Do not start a nested `claude` process.
2. Read every finding and every fix it applied. Re-run the touched suites and all unit tests after any edit.
3. Count the merge blockers it found and fixed. If that count is above zero, run another round. Stop when a round fixes zero blockers.
4. If the review declines a substantive finding as a design decision, decide it yourself when one option clearly preserves existing behavior: take that option, add a regression test for it, and note it in the PR body. If neither option clearly preserves behavior, leave it and list it in the PR body for the reviewer.

## 5. Open the pull request

Commit your changes, staging only your files by path (see the rule at the top). Check `git status --short` before each commit: anything from the step 1 snapshot must still be uncommitted.

Check again whether a PR already exists for the branch:

```sh
gh pr list --head <branch> --json number,title,state,url,body
```

Push (never force-push unless asked) and create the PR if absent:

```sh
git push -u origin <branch>
gh pr create --base <default-branch> --head <branch> --title "<under 70 chars>" --body "<summary, tests run, review notes>"
```

If the PR already exists, update its body with `gh pr edit` instead. The body must include `Fixes #<number>` and the exact validation performed: commands, suites, simulator, and the screenshots you checked.

Assign the issue: to the user the request names, or to yourself if it names nobody. Then verify:

```sh
gh issue edit <number> --add-assignee <login-or-@me>
gh issue view <number> --json assignees,state,url
```

Report the PR URL, the test results, and any review notes left for the reviewer.

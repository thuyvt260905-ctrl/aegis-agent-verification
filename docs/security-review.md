# P5 security review (local)
Scope: protocol, local execution, evidence replay, installer and release preparation. No claim of independent security audit.

## Findings and changes
- Bounded JSON reads and receipt count mitigate oversized inputs. Deep nesting is rejected.
- Executable discovery uses explicit absolute PATH entries rather than implicit current-directory lookup. PATH and its contents remain trusted; the target process retains user permissions.
- Receipt fields are validated; no receipt-supplied commands run. Output is hashed rather than interpreted by the engine.
- A synthetic forged local PASS can still pass receipt verification. Replay against a known failing command detects the false claim; a separately trusted digest detects resealing relative to the original digest.
- Windows process cleanup remains best effort; no sandbox or network isolation. Scope excludes ignored files and untracked files outside scope. Non-atomic snapshots, Git configuration, dependencies and execution environment are remaining trust assumptions.
- Installer uses an explicit file allowlist and refuses conflicting installations. Concurrent filesystem manipulation is outside its protection model.

## Release gates
Require independent reviewer, external skills-ref validation, Gitleaks and SkillSpector scanning, license/attribution review, pinned CI actions, Linux/macOS tests and actual agent invocation before claiming compatibility. Do not describe local digest checks as signatures or prompt-injection immunity.

## R01 stabilization
JSON input is limited to 64 structural levels independently of interpreter recursion limits. Environment construction reads only named allowlisted variables. The runner remains a trusted local executable, not a sandbox. The portable skill documentation and the separately distributed CLI have different audit surfaces. Do not install a bundled executable skill in production until the bundle has completed its own security review.

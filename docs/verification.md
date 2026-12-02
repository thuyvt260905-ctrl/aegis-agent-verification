# P3 verification and distribution

A sealed evidence envelope includes the original bundle plus its canonical SHA-256. A separately retained expected digest can detect accidental or unauthorized changes relative to that value. If the adversary controls both envelope and trusted digest, this provides no authentication.

Replay re-executes explicitly approved checks against a current PASS and compares fresh source identity and check results. Output digest equality is optional because legitimate output can contain timestamps or randomness. Strict mode blocks on any digest difference. Replay is local re-execution, not an independent security principal; CI-controlled execution remains a separate trust boundary.

Runner uses an environment allowlist (including PATH and home directories), bounded streaming output, POSIX process groups and Windows kill-on-close Job Objects. Windows assignment happens after process launch; a child may escape before assignment. POSIX processes can create new sessions. Neither mechanism is a sandbox. Executables and their dependencies can access files and network under caller privileges. Run only trusted, approved commands in external isolation where needed. Git and executable paths remain trust assumptions.

The CI matrix is prepared for Windows, Linux and macOS on Python 3.11-3.14; hosted execution remains pending. Workflow actions are pinned to immutable commit SHAs; review remains required before public release. No third-party runtime dependencies. The local CLI archive uses the standard Python ZIP application format and a deterministic builder; it requires Python 3.11+ and Git on the target host. No wheel or PyPI release is claimed.

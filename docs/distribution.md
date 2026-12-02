# Distribution (experimental alpha)

The distribution name is aegis-agent-verification. The candidate version is 0.1.0a2 (PEP 440), displayed by the CLI as 0.1.0-alpha.2. The PyPI publication is pending: do not install an unverified project with a similar name.

## From a reviewed source revision

Python 3.11+ and Git are required. Build tools are development-only dependencies. Install them in an isolated environment and build into a new output directory:

    python -m pip install setuptools==80.9.0 wheel==0.45.1 build==1.3.0
    python tools/build_distribution.py --output dist/packages
    python tools/smoke_distribution.py dist/packages/aegis_agent_verification-0.1.0a2-py3-none-any.whl

Verify the expected digest and provenance before installing an artifact. The wheel has no third-party runtime dependencies.

    python -m pip install --no-index --no-deps PATH_TO_REVIEWED_WHEEL
    aegis-verify --version
    aegis-verify --help

The wheel provides aegis and aegis-verify commands. Prefer the latter if another application already owns the aegis command in your environment. The existing source CLI and portable ZipApp remain available. Python package internals are not a stable import API.

## Agent Skills

The six skills remain documentation-only and are separate from the Python distribution. The external skills CLI requires a compatible Node.js version. Review a source revision before installation. Replace REVIEWED_SHA with the full reviewed commit on GitHub.

    npx skills@1.10.0 add thuyvt260905-ctrl/aegis-agent-verification@REVIEWED_SHA --list
    npx skills@1.10.0 add thuyvt260905-ctrl/aegis-agent-verification@REVIEWED_SHA --skill aegis-verification

Use the project-scoped installer for a local, dependency-free alternative. It supports dry runs and does not change global settings. Actual model behavior and automatic skill discovery remain separate evaluation tasks. A skills.sh listing or install count is not an assurance of safety.

## Publication policy

The packaging workflow stages only explicitly selected runtime modules, schema data, metadata and license. It builds the wheel from the source distribution, inspects both archives, smoke-tests a clean offline wheel installation and attests the resulting distributions in a separate hosted job. It does not publish to PyPI.

Before enabling PyPI publication, a maintainer must configure a project or pending Trusted Publisher and a restricted GitHub environment, review the exact package name and artifacts, and explicitly approve publication. Use PyPA Trusted Publishing with OIDC and job-scoped permissions; do not store upload credentials in source. Public availability on PyPI, TestPyPI or skills.sh is not claimed by this candidate.

References: https://docs.pypi.org/trusted-publishers/using-a-publisher/ and https://github.com/vercel-labs/skills/blob/main/docs/commands.md

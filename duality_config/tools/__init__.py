"""The tools of the repository: validation, the generators, the package checks.

    python -m duality_config.tools.validate --all
    python -m duality_config.tools.generate --check

Not imported by `duality_config`: the runtime package keeps zero dependencies, and a
tool imports what it needs beyond the standard library (jsonschema) when it runs.
"""

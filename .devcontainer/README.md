# Codespaces

After the container starts (`postCreateCommand` installs the package):

```bash
pytest -q
laudo-qa run --fixture tests/fixtures/reports/synthetic_ok.json --mock-jev
```

No API keys required for the mocked MVP path. Do not put real PHI or secrets in the Codespace.

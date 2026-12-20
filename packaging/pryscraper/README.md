# pryscraper (PyPI alias)

`pryscraper` is an **alias distribution** for
[`pryscraper-mcp`](https://pypi.org/project/pryscraper-mcp/) — Pry, the
self-hosted web scraping, browser-automation and x402-paid data API MCP server.

```bash
pip install pryscraper        # installs pryscraper-mcp==3.0.1
# or directly:
pip install pryscraper-mcp
uvx pryscraper-mcp
```

This package contains **no code**: it exists because the PyPI project name
`pry` is already taken by an unrelated package, so the distribution is
published as `pryscraper-mcp` (registry identifier
`io.rugmunch/pry`, see `server.json`). Installing `pryscraper` pulls in
`pryscraper-mcp` and nothing else.

- Website: https://pryscraper.com
- Source: https://github.com/Rug-Munch-Media-LLC/pryscraper
- Licence: MIT AND LicenseRef-BSL-1.1 (see the main distribution)

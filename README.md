# PV Manager MCP

[![Tests](https://github.com/SparkMasterPL/pvmanager-mcp/actions/workflows/test.yml/badge.svg)](https://github.com/SparkMasterPL/pvmanager-mcp/actions/workflows/test.yml)

**Did the revised export actually change?** A PV designer can compare saved IBC SOLAR PV Manager exports, identify duplicate files and verify a handover checksum without uploading the project to a chat. An optional Windows adapter summarizes visible controls and standalone quantities in the open application.

This is an independent community project, unaffiliated with IBC SOLAR. No vendor application or customer files are distributed. The server runs over local stdio. It has no editing, click, capture, upload or save tool.

## Try it in a clean directory

Use Python 3.12 in a virtual environment. From a shell with that environment active:

```sh
git clone https://github.com/SparkMasterPL/pvmanager-mcp.git
cd pvmanager-mcp
python -m pip install .
python examples/make_demo.py
python -m unittest discover -s tests -v
```

The example creates three artificial files in a **new** directory named `synthetic-demo`. They are test bytes and cannot be opened as designs. Running the generator twice in the same location refuses to overwrite the directory.

### Connect a client

Replace the executable and file paths with absolute paths on your machine. Use forward slashes in Windows JSON paths, e.g. `C:/work/venv/Scripts/python.exe`. The client starts the process. Running it in a terminal alone waits for an MCP client.

```json
{
  "mcpServers": {
    "pvmanager": {
      "command": "/absolute/venv/bin/python",
      "args": ["-m", "pvmanager_mcp.server",
        "--export", "base=/absolute/synthetic-demo/base.sav",
        "--export", "copy=/absolute/synthetic-demo/copy.sav",
        "--export", "change=/absolute/synthetic-demo/change.sav"]
    }
  }
}
```

For Codex, an equivalent two-file configuration is:

```toml
[mcp_servers.pvmanager]
command = "/absolute/venv/bin/python"
args = ["-m", "pvmanager_mcp.server", "--export", "base=/absolute/synthetic-demo/base.sav", "--export", "change=/absolute/synthetic-demo/change.sav"]
```

Ask the client: *Which exports have equal hashes? Compare base and change. Could checking file size alone distinguish these revisions?*

With all three demo aliases, `base` and `copy` form one duplicate group. Comparing `base` against `change` returns:

```json
{"same_sha256":false,"size_delta_bytes":0,"before_exch_marker":true,"after_exch_marker":true}
```

## Tools

| Tool | Inputs | Result |
| --- | --- | --- |
| `pvmanager_inventory` | None | Aliases, distinct hash count, duplicate groups, missing markers |
| `pvmanager_inspect_export` | `export` | Byte count, SHA-256, EXCH flag |
| `pvmanager_compare_exports` | `before`, `after` | Hash equality, signed change in bytes, marker flags |
| `pvmanager_verify_export` | `export`, `expected_sha256` | Match against a digest from a trusted source |
| `pvmanager_state` | None | Desktop disabled or a single UI snapshot grouped by control type and unit |

The operator supplies up to 32 aliases at startup. Use lowercase letters, digits, hyphens and underscores, beginning with a letter, at most 32 characters. Tools use those aliases only. **Restart the server after changing an export or switching views.** No operation rereads a file after startup.

## Optional Windows snapshot

Add `--desktop` to the launch arguments. You can also use this flag without exports. Start exactly one normally installed Windows PV Manager INT instance first. The adapter checks the executable path under the current user's local application data and uses Windows PowerShell with UI Automation. Script restrictions are respected. If startup fails, omit the flag to use file checks alone.

The snapshot counts visible controls and groups standalone numeric text such as `12,5 kWp` by unit. It preserves the displayed decimal separator. It omits free text, field contents, titles, project numbers and password controls. Values have no field labels. A screen can contain repeated or unrelated values and the UI tree may omit canvas content. Never infer design totals by adding these numbers. The packaged adapter has parser and synthetic tests. A full live session with a vendor installation is outside public CI.

## Scope and compatibility

File checks use SHA-256 and compare bytes 32 through 35 with the observed ASCII marker `EXCH`. This heuristic was checked on 17 local exports. A matching marker alone does not establish a valid file. Different digests can reflect metadata changes. The connector does not deserialize the format or certify electrical calculations, geometry or simulation results.

See [security boundaries](SECURITY.md) and [contribution guidelines](CONTRIBUTING.md). For saved PV*SOL projects, use the separate [PVPRJ MCP](https://github.com/SparkMasterPL/pvprj-mcp) reader.

MIT licensed. All trademarks belong to their respective owners.

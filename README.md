# Oracle ERP MCP for Claude Code

This project lets Claude Code list approved Oracle reporting views and request small, read-only previews. Claude launches the local Python server over stdio. The server connects directly to your Oracle listener.

## 1. Gather the prerequisites

- Ubuntu with Python 3. This setup was tested with Python 3.12 and 3.14. Node.js and npm are needed for the optional MCP Inspector check.
- Claude Code and access to a Claude account. If the `claude` command is missing, follow the Linux installation steps, then run `claude --version`. [Claude Code installation](https://code.claude.com/docs/en/setup#install-claude-code)
- From your DBA, get the Oracle version, listener host and port, service name, and credentials for a dedicated read-only user. Confirm the reporting view owner, at least one populated test view, and its column definitions. Ask the DBA to confirm network or VPN access from your Ubuntu machine and grant `SELECT` only on the reporting views this account needs.

The current connection uses python-oracledb Thin mode and a TCP service-name connection. Confirm that your database supports this configuration before use. Thin mode supports Oracle Database 12.1 and later. Oracle 11g or required Oracle native network encryption calls for a compatible client and Thick mode configuration. A listener that requires TCPS needs a separate TLS configuration. [Oracle driver initialization](https://python-oracledb.readthedocs.io/en/latest/user_guide/initialization.html) · [Oracle driver troubleshooting](https://python-oracledb.readthedocs.io/en/latest/user_guide/troubleshooting.html)

## 2. Install the Python dependencies

Open a terminal in the project directory, where `server.py` and `requirements.txt` are located. Reuse `venv` if it already works.

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
python3 -m venv venv
venv/bin/python -m pip install -r requirements.txt
venv/bin/python -m pip check
```

If Python reports that `ensurepip` is unavailable and you already have `uv`, use it to create or finish creating `venv` in place of `python3 -m venv venv`, then run the same `pip` commands.

```bash
uv venv --allow-existing --python "$(command -v python3)" --seed venv
```

## 3. Configure Oracle locally

Create `.env` from the template if the file is missing, then open it in an editor.

```bash
test -e .env || install -m 600 .env.example .env
chmod 600 .env
nano .env
```

Replace the example values with the DBA-provided settings. `ORACLE_SERVICE` is the service name, and `ORACLE_SCHEMA` is the owner of the reporting views. Quote a password containing spaces or dotenv syntax. Keep `.env` local and out of version control. Exported environment variables take precedence over `.env`.

```dotenv
ORACLE_HOST=oracle.example.com
ORACLE_PORT=1521
ORACLE_SERVICE=ERP_SERVICE
ORACLE_USER=ERP_REPORTER
ORACLE_PASSWORD=
ORACLE_SCHEMA=ERP
ORACLE_ALLOWED_VIEWS=
```

## 4. Verify Oracle before enabling any views in Claude

```bash
venv/bin/python test_connection.py
venv/bin/python test_connection.py --view V_APPROVED_REPORT --limit 5
```

The first command prints the database version and views visible in the configured schema. Replace `V_APPROVED_REPORT` in the second command with the actual test view name. Expect column headers and up to five rows in your terminal. Use a populated view so the check proves row retrieval. This diagnostic uses the Oracle account's grants and runs outside Claude.

Once the local preview works, set `ORACLE_ALLOWED_VIEWS` to a comma-separated list of view names that your organization has approved for use with Claude. Use standard unquoted names from `ORACLE_SCHEMA`, without the schema prefix. An empty allowlist disables every preview.

```dotenv
ORACLE_ALLOWED_VIEWS=V_APPROVED_REPORT,V_APPROVED_INVENTORY
```

`read_view` returns every column in the selected view. Use dedicated views that contain only approved columns and rows. Claude may process tool results remotely.

## 5. Register and run Claude Code

From the project directory, check the existing registration.

```bash
claude mcp get oracle-erp
```

If Claude Code reports `oracle-erp` is missing, add it once with local scope, then run the check again. Local scope is private to your Claude Code account in this workspace. [Claude Code MCP configuration](https://code.claude.com/docs/en/mcp#local-scope)

```bash
claude mcp add --scope local --transport stdio oracle-erp -- \
  "$PWD/venv/bin/python" "$PWD/server.py"
claude mcp get oracle-erp
```

When the status is `Connected`, run `claude` from the project directory and open `/mcp`. Ask Claude to list the approved Oracle reporting views, then ask for five rows from your approved test view. Restart Claude Code after editing `.env`. If you move the project, register the server from the new location so Claude uses the new absolute paths.

| Tool | Behavior |
| --- | --- |
| `list_views` | Lists names from `ORACLE_ALLOWED_VIEWS` without opening an Oracle connection. |
| `read_view` | Checks the allowlist and Oracle view visibility, then returns column names and sample rows. Defaults to 20 rows and caps the request at 100. Sample order is unspecified. |

For a standalone MCP check, use Inspector with the same Python interpreter as Claude Code. This command lists the tool schemas without reading Oracle data.

```bash
npx --yes @modelcontextprotocol/inspector --cli \
  "$PWD/venv/bin/python" "$PWD/server.py" --method tools/list
```

## Troubleshooting

| Symptom | Check |
| --- | --- |
| Claude shows `Connected`, but the tool list of views is empty | Set `ORACLE_ALLOWED_VIEWS` and restart Claude from this directory. The connected status confirms the MCP handshake. |
| The diagnostic cannot connect | Check the VPN, listener host and port, service name, and account credentials. Use the Oracle error printed by `test_connection.py` when contacting your DBA. |
| A view is missing or denied | Check the view name, owner, `SELECT` grant, and allowlist. Run the local diagnostic against that exact view first. |
| Oracle reports a Thin mode or network security error | Confirm the database version and listener security configuration with the DBA. |
| `server.py` waits silently when run directly | It is waiting for an MCP client on stdin. Use Claude Code or the Inspector command above. |

## What remains

- [ ] Confirm the DBA connection details, network access, account grants, and TCP or encryption requirements.
- [ ] Fetch rows from an approved test view using the local diagnostic.
- [ ] Enable the approved view and repeat the preview from an interactive Claude Code session.
[![M8ven Score](https://m8ven.ai/badge/mcp/leadermalang-claude-mcp-oracle-server-ddmjs8?v=4c8ea0c78be0a28965179f8601f1fd0f)](https://m8ven.ai/mcp/leadermalang-claude-mcp-oracle-server-ddmjs8?s=readme)
The current MVP covers view discovery and previews. Dynamic filters and aggregations, business reports, charts, and role-based access are later roadmap items. Before exposing views with wide text or LOB columns, review payload size and formatting. The server limits rows and converts values to strings, with no total response-size cap or explicit LOB content handling.

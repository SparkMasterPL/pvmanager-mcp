"""Stdio MCP server. All filesystem and desktop reads finish before serving."""
import argparse
from importlib.metadata import version
import json
import re

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp_types import ToolAnnotations

from . import desktop
from .exports import compare, inventory, load_exports

READ = ToolAnnotations(read_only_hint=True, destructive_hint=False,
                       idempotent_hint=True, open_world_hint=False)


def create_server(exports, ui=None):
    server = MCPServer(name="pvmanager-mcp", version=version("pvmanager-mcp"),
                       instructions="Read-only startup snapshot. Restart after changes. "
                       "Checksums and observed UI values cannot validate designs or simulations.")

    def get(alias):
        if alias not in exports:
            raise ToolError("Unknown export alias.")
        return exports[alias]

    @server.tool(annotations=READ, structured_output=False)
    def pvmanager_inventory() -> str:
        """List selected aliases, equal SHA-256 groups and files missing the observed EXCH marker."""
        return json.dumps(inventory(exports))

    @server.tool(annotations=READ, structured_output=False)
    def pvmanager_inspect_export(export: str) -> str:
        """Get size, SHA-256 and marker presence for an alias, never a path."""
        return json.dumps(get(export).summary())

    @server.tool(annotations=READ, structured_output=False)
    def pvmanager_compare_exports(before: str, after: str) -> str:
        """Compare two aliases, reporting checksum agreement, size delta and marker flags."""
        return json.dumps(compare(get(before), get(after)))

    @server.tool(annotations=READ, structured_output=False)
    def pvmanager_verify_export(export: str, expected_sha256: str) -> str:
        """Check an alias against a trusted 64-character hexadecimal SHA-256 digest."""
        if not re.fullmatch("[a-fA-F0-9]{64}", expected_sha256):
            raise ToolError("Expected 64 hexadecimal characters.")
        return json.dumps({"matches": get(export).sha256 == expected_sha256.lower()})

    @server.tool(annotations=READ, structured_output=False)
    def pvmanager_state() -> str:
        """Get startup control counts and standalone displayed values by unit if desktop was enabled."""
        if ui is None:
            return json.dumps({"desktop": "disabled"})
        return json.dumps({"desktop": "captured", **ui})

    return server


def main():
    parser = argparse.ArgumentParser(description="Read trusted PV Manager exports and optional Windows state.")
    parser.add_argument("--export", action="append", default=[], metavar="ALIAS=PATH")
    parser.add_argument("--desktop", action="store_true", help="Snapshot the one installed PV Manager window.")
    args = parser.parse_args()
    if not args.export and not args.desktop:
        parser.error("Choose at least one --export or --desktop.")
    try:
        exports = load_exports(args.export)
    except Exception:
        parser.exit(2, "Cannot read exports. Check aliases, file type, permissions and size.\n")
    try:
        ui = desktop.snapshot() if args.desktop else None
    except Exception:
        parser.exit(2, "Cannot snapshot PV Manager. Check the Windows installation, window and script policy.\n")
    create_server(exports, ui).run("stdio")


if __name__ == "__main__":
    main()

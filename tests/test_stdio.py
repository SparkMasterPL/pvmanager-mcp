import asyncio
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from examples.make_demo import generate


class MCPTests(unittest.TestCase):
    def test_bad_path_redacted(self):
        proc = subprocess.run([sys.executable, "-m", "pvmanager_mcp.server", "--export",
                               "x=PRIVATE_MISSING.sav"], capture_output=True, timeout=30)
        self.assertEqual(proc.returncode, 2)
        self.assertEqual(proc.stdout, b"")
        self.assertNotIn(b"PRIVATE", proc.stderr)

    def test_client(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "PRIVATE_INPUT"
            generate(path)
            asyncio.run(asyncio.wait_for(self.client(path), 45))

    async def client(self, path):
        original = path / "base.sav"
        digest = sha256(original.read_bytes()).hexdigest()
        params = StdioServerParameters(command=sys.executable, args=[
            "-m", "pvmanager_mcp.server", "--export", f"a={original}",
            "--export", f"b={path / 'change.sav'}",
        ])
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                tools = (await session.list_tools()).tools
                self.assertEqual(len(tools), 5)
                for tool in tools:
                    self.assertTrue(tool.annotations.read_only_hint)
                    self.assertFalse(tool.annotations.destructive_hint)
                original.write_bytes(b"x" * 36)

                async def call(name, error=False, **args):
                    reply = await session.call_tool("pvmanager_" + name, args)
                    self.assertEqual(reply.is_error, error)
                    text = reply.content[0].text
                    self.assertNotIn("PRIVATE", text)
                    return None if error else json.loads(text)

                self.assertEqual((await call("state"))["desktop"], "disabled")
                self.assertEqual((await call("inventory"))["distinct_hashes"], 2)
                self.assertEqual((await call("inspect_export", export="a"))["sha256"], digest)
                self.assertFalse((await call("compare_exports", before="a", after="b"))["same_sha256"])
                self.assertTrue((await call("verify_export", export="a", expected_sha256=digest.upper()))["matches"])
                self.assertFalse((await call("verify_export", export="b", expected_sha256=digest))["matches"])
                await call("inspect_export", error=True, export=str(original))
                await call("verify_export", error=True, export="a", expected_sha256="PRIVATE")

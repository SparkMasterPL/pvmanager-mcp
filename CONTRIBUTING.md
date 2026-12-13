# Contributing

Describe the workflow and expected result, including OS and Python version. For UI behavior include the application version and a synthetic example of a control type and unit. Never attach a real project, screenshot, export, client configuration or customer information.

Install in a clean virtual environment with Python 3.12 using `python -m pip install .`. Run `python -m unittest discover -s tests -v`. Reinstall after source changes. Changes to tool output should include tests for the successful case and redaction on failure. Keep the file-only path independent of Windows.

For a Windows smoke test, open a disposable project and start the client with `--desktop`. Verify that only counts and allowed unit values reach the tool, then switch the page. Confirm the snapshot is stable until restart. Check that the connector leaves focus, fields and files untouched.

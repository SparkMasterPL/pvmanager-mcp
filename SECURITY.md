# Security and privacy

Use trusted local files in directories you control. Keep the executable, PowerShell script, environment and client configuration under your control. This is a local stdio adapter for one operator. Do not expose it as a service for untrusted users or use it for anonymous uploads.

Input files must be regular .sav files from 36 bytes to 256 MiB. The reader rejects explicit UNC paths, symlinks and Windows reparse points. It checks metadata before and after each read. These checks cannot reliably identify mapped drives or prevent all races. Work on stable local copies. Use a digest delivered independently by a trusted source when verifying a transfer.

Aliases, sizes, digests and displayed quantities may disclose information or identify a document. Use neutral aliases. Your client can transmit tool outputs or log arguments. Keep real paths and private configuration out of the repository. Desktop access is opt-in. The adapter filters password controls, offscreen elements and other processes before reading visible text labels. Use only a trusted local installation.

Report vulnerabilities privately through GitHub's Report a vulnerability feature. If unavailable, request a private channel in an issue without disclosing details. Use generated test inputs only.

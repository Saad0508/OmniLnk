# OmniLnk security

Download installers only from this repository's GitHub Releases or successful GitHub Actions runs. Builds are unsigned; SmartScreen may warn. Do not bypass warnings blindly.

## Verify the installer

Download OmniLnk_Setup.exe and SHA256SUMS.txt from the same build. In PowerShell, run:

    Get-FileHash .\OmniLnk_Setup.exe -Algorithm SHA256

Compare the hash with SHA256SUMS.txt. A checksum alone is not proof of publisher identity. For public repository builds with provenance, use GitHub CLI:

    gh attestation verify OmniLnk_Setup.exe --repo Saad0508/OmniLnk

Scan with Microsoft Defender and test in an isolated Windows environment before release. Dependency auditing and CodeQL are not malware scans or guarantees of safety.

## Report vulnerabilities

Use GitHub private vulnerability reporting if enabled. Otherwise request a private contact channel without posting exploit details or secrets publicly.

## Release policy

Version tags trigger audited builds and draft releases. Review CodeQL findings, test the installer and verify the checksum and provenance before publishing. Never publish signing keys or credentials.

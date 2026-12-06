# OmniLnk v2 engine

Experimental clean-room rebuild, separate from the existing application.
Performance first, bounded by available resources and measured benefit.
Release gates: verified HTTP ranges, file integrity, independent physical
adapter traffic, recovery, and repeatable single/combined throughput tests.
No GUI integration or installer publication until these gates pass.

Initial baseline: standard-library streaming HTTP downloader, atomic output,
optional SHA-256 verification. Next: range validation, parallel workers,
source-bound transport and adaptive scheduling. Benchmark buffer sizes and
worker counts before choosing defaults. Do not equate link speed with internet
throughput or assume source binding proves physical routing.

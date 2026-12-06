# Windows v2 experimental alpha

Do not merge into main or treat this as a stable release. Physical simultaneous bandwidth aggregation remains unverified. ONRE is postponed. Previous hardware tests encountered adapter timeouts and transient HTTP failures. The engine still probes the first selected interface and retries on the assigned interface; cross-adapter recovery is not guaranteed.

Only validated HTTP ranges with a strong ETag or expected SHA-256 are supported. Bound redirects are not supported. Pause/cancel are cooperative and can wait for blocking network I/O. Pause does not persist across restarts. Adapter byte counters include retransfers; they are not proof of unique physical traffic. CPU/RAM are system-wide and disk display is free capacity, not utilization. Legacy speed testing is disabled. The alpha installer is unsigned and separate from stable. Validate on multiple Windows PCs before claiming aggregation or publishing a stable release.

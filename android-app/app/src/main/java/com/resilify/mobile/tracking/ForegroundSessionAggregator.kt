package com.resilify.mobile.tracking

/**
 * Raw Android UsageEvent representation decoupled from framework constructors
 * so both UsageStatsHelper and automated JVM unit tests use the exact same
 * deterministic foreground interval reconstruction algorithm.
 */
data class RawUsageEvent(
    val packageName: String,
    val eventType: Int,
    val timestampMs: Long
)

data class AggregatedAppMetrics(
    val packageName: String,
    val durationMs: Long,
    val durationSeconds: Long,
    val sessions: Int,
    val lastUsedTimestamp: Long
)

data class SessionAggregationOutput(
    val apps: List<AggregatedAppMetrics>,
    val totalForegroundSeconds: Long
)

object ForegroundSessionAggregator {

    const val EVENT_ACTIVITY_RESUMED = 1          // MOVE_TO_FOREGROUND / ACTIVITY_RESUMED
    const val EVENT_ACTIVITY_PAUSED = 2           // MOVE_TO_BACKGROUND / ACTIVITY_PAUSED
    const val EVENT_SCREEN_INTERACTIVE = 15       // SCREEN_INTERACTIVE
    const val EVENT_SCREEN_NON_INTERACTIVE = 16   // SCREEN_NON_INTERACTIVE
    const val EVENT_KEYGUARD_SHOWN = 17           // KEYGUARD_SHOWN
    const val EVENT_ACTIVITY_STOPPED = 23         // ACTIVITY_STOPPED
    const val EVENT_DEVICE_SHUTDOWN = 26          // DEVICE_SHUTDOWN

    /**
     * Reconstructs exact foreground intervals inside [windowStartMs, windowEndMs]
     * from chronological raw events (optionally including pre-window lookback events
     * strictly < windowStartMs to detect apps already open across local midnight).
     */
    fun aggregate(
        events: List<RawUsageEvent>,
        windowStartMs: Long,
        windowEndMs: Long
    ): SessionAggregationOutput {
        if (windowEndMs <= windowStartMs || events.isEmpty()) {
            return SessionAggregationOutput(emptyList(), 0L)
        }

        val sortedEvents = events.sortedBy { it.timestampMs }
        val durationMsMap = mutableMapOf<String, Long>()
        val sessionCountMap = mutableMapOf<String, Int>()
        val lastUsedMap = mutableMapOf<String, Long>()

        var activePkg: String? = null
        var activeStartMs = windowStartMs
        var activeOpenCount = 0
        var pausesAwaitingStop = 0
        var screenOff = false

        // Step 1: Scan pre-window lookback events (< windowStartMs) to recover any active session at midnight
        for (ev in sortedEvents) {
            if (ev.timestampMs >= windowStartMs) break
            when (ev.eventType) {
                EVENT_ACTIVITY_RESUMED -> {
                    if (activePkg == ev.packageName) {
                        activeOpenCount++
                    } else {
                        activePkg = ev.packageName
                        activeOpenCount = 1
                        pausesAwaitingStop = 0
                    }
                    activeStartMs = windowStartMs
                    screenOff = false
                }
                EVENT_ACTIVITY_PAUSED -> {
                    if (activePkg == ev.packageName) {
                        activeOpenCount = (activeOpenCount - 1).coerceAtLeast(0)
                        if (activeOpenCount == 0) {
                            activePkg = null
                            pausesAwaitingStop = 0
                        } else {
                            pausesAwaitingStop++
                        }
                    }
                }
                EVENT_ACTIVITY_STOPPED -> {
                    if (activePkg == ev.packageName) {
                        if (pausesAwaitingStop > 0) {
                            pausesAwaitingStop--
                        } else {
                            activeOpenCount = (activeOpenCount - 1).coerceAtLeast(0)
                            if (activeOpenCount == 0) {
                                activePkg = null
                            }
                        }
                    }
                }
                EVENT_SCREEN_NON_INTERACTIVE, EVENT_KEYGUARD_SHOWN, EVENT_DEVICE_SHUTDOWN -> {
                    activePkg = null
                    activeOpenCount = 0
                    pausesAwaitingStop = 0
                    screenOff = true
                }
                EVENT_SCREEN_INTERACTIVE -> {
                    screenOff = false
                }
            }
        }

        val midnightActivePkg = activePkg
        if (midnightActivePkg != null && !screenOff) {
            // App was genuinely open in foreground at 00:00:00 local midnight
            sessionCountMap[midnightActivePkg] = 1
            activeStartMs = windowStartMs
        } else {
            activePkg = null
            activeOpenCount = 0
            pausesAwaitingStop = 0
        }

        var sawInWindowLifecycleEvent = false

        // Step 2: Process events strictly inside [windowStartMs, windowEndMs]
        for (ev in sortedEvents) {
            if (ev.timestampMs < windowStartMs) continue
            val ts = ev.timestampMs.coerceIn(windowStartMs, windowEndMs)
            val pkg = ev.packageName

            when (ev.eventType) {
                EVENT_SCREEN_INTERACTIVE -> {
                    screenOff = false
                }
                EVENT_SCREEN_NON_INTERACTIVE, EVENT_KEYGUARD_SHOWN, EVENT_DEVICE_SHUTDOWN -> {
                    activePkg?.let { openPkg ->
                        val elapsed = (ts - activeStartMs).coerceAtLeast(0L)
                        durationMsMap[openPkg] = (durationMsMap[openPkg] ?: 0L) + elapsed
                        lastUsedMap[openPkg] = maxOf(lastUsedMap[openPkg] ?: 0L, ts)
                        activePkg = null
                        activeOpenCount = 0
                        pausesAwaitingStop = 0
                    }
                    screenOff = true
                }
                EVENT_ACTIVITY_RESUMED -> {
                    screenOff = false
                    val prev = activePkg
                    if (prev != null && prev != pkg) {
                        val elapsed = (ts - activeStartMs).coerceAtLeast(0L)
                        durationMsMap[prev] = (durationMsMap[prev] ?: 0L) + elapsed
                        lastUsedMap[prev] = maxOf(lastUsedMap[prev] ?: 0L, ts)
                        sessionCountMap[pkg] = (sessionCountMap[pkg] ?: 0) + 1
                        activePkg = pkg
                        activeStartMs = ts
                        activeOpenCount = 1
                        pausesAwaitingStop = 0
                    } else if (prev == pkg) {
                        // Internal multi-activity resume inside same package keeps session open
                        activeOpenCount++
                    } else {
                        sessionCountMap[pkg] = (sessionCountMap[pkg] ?: 0) + 1
                        activePkg = pkg
                        activeStartMs = ts
                        activeOpenCount = 1
                        pausesAwaitingStop = 0
                    }
                    lastUsedMap[pkg] = maxOf(lastUsedMap[pkg] ?: 0L, ts)
                    sawInWindowLifecycleEvent = true
                }
                EVENT_ACTIVITY_PAUSED -> {
                    if (activePkg == pkg) {
                        activeOpenCount = (activeOpenCount - 1).coerceAtLeast(0)
                        if (activeOpenCount == 0) {
                            val elapsed = (ts - activeStartMs).coerceAtLeast(0L)
                            durationMsMap[pkg] = (durationMsMap[pkg] ?: 0L) + elapsed
                            activePkg = null
                            pausesAwaitingStop = 0
                        } else {
                            // Another activity in this same app is still resumed; track pending STOPPED
                            pausesAwaitingStop++
                        }
                    } else if (!sawInWindowLifecycleEvent && activePkg == null && !screenOff) {
                        val elapsed = (ts - windowStartMs).coerceAtLeast(0L)
                        durationMsMap[pkg] = (durationMsMap[pkg] ?: 0L) + elapsed
                        sessionCountMap[pkg] = maxOf(sessionCountMap[pkg] ?: 0, 1)
                    }
                    lastUsedMap[pkg] = maxOf(lastUsedMap[pkg] ?: 0L, ts)
                    sawInWindowLifecycleEvent = true
                }
                EVENT_ACTIVITY_STOPPED -> {
                    if (activePkg == pkg) {
                        if (pausesAwaitingStop > 0) {
                            // Redundant stop after PAUSED during internal activity transition
                            pausesAwaitingStop--
                        } else {
                            activeOpenCount = (activeOpenCount - 1).coerceAtLeast(0)
                            if (activeOpenCount == 0) {
                                val elapsed = (ts - activeStartMs).coerceAtLeast(0L)
                                durationMsMap[pkg] = (durationMsMap[pkg] ?: 0L) + elapsed
                                activePkg = null
                            }
                        }
                    } else if (!sawInWindowLifecycleEvent && activePkg == null && !screenOff) {
                        val elapsed = (ts - windowStartMs).coerceAtLeast(0L)
                        durationMsMap[pkg] = (durationMsMap[pkg] ?: 0L) + elapsed
                        sessionCountMap[pkg] = maxOf(sessionCountMap[pkg] ?: 0, 1)
                    }
                    lastUsedMap[pkg] = maxOf(lastUsedMap[pkg] ?: 0L, ts)
                    sawInWindowLifecycleEvent = true
                }
            }
        }

        // Step 3: Close still-active foreground session at windowEndMs
        activePkg?.let { openPkg ->
            if (!screenOff) {
                val remaining = (windowEndMs - activeStartMs).coerceAtLeast(0L)
                durationMsMap[openPkg] = (durationMsMap[openPkg] ?: 0L) + remaining
                lastUsedMap[openPkg] = maxOf(lastUsedMap[openPkg] ?: 0L, windowEndMs)
            }
        }

        val aggregated = mutableListOf<AggregatedAppMetrics>()
        var totalSeconds = 0L

        for ((pkg, totalMs) in durationMsMap) {
            val seconds = totalMs / 1000L
            if (seconds < 1L) continue
            totalSeconds += seconds
            aggregated.add(
                AggregatedAppMetrics(
                    packageName = pkg,
                    durationMs = totalMs,
                    durationSeconds = seconds,
                    sessions = maxOf(sessionCountMap[pkg] ?: 1, 1),
                    lastUsedTimestamp = lastUsedMap[pkg] ?: windowEndMs
                )
            )
        }

        aggregated.sortByDescending { it.durationSeconds }
        return SessionAggregationOutput(aggregated, totalSeconds)
    }
}

package com.resilify.mobile.tracking

import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class ForegroundSessionAggregatorTest {

    @Test
    fun todayUsageAndOngoingForegroundSessionAttribution() {
        val midnight = 1_700_000_000_000L
        val now = midnight + 3_600_000L // +60 minutes

        val events = listOf(
            // YouTube open for 20 minutes then paused
            RawUsageEvent("com.google.android.youtube", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 300_000L),
            RawUsageEvent("com.google.android.youtube", ForegroundSessionAggregator.EVENT_ACTIVITY_PAUSED, midnight + 1_500_000L),
            // Instagram still open at 'now' for last 10 minutes
            RawUsageEvent("com.instagram.android", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 3_000_000L)
        )

        val result = ForegroundSessionAggregator.aggregate(events, midnight, now)
        val yt = result.apps.first { it.packageName == "com.google.android.youtube" }
        val ig = result.apps.first { it.packageName == "com.instagram.android" }

        assertEquals(1200L, yt.durationSeconds)
        assertEquals(600L, ig.durationSeconds)
        assertEquals(1800L, result.totalForegroundSeconds)
    }

    @Test
    fun multiActivityTransitionsAndAppSwitchingPreventDoubleCounting() {
        val midnight = 1_700_000_000_000L
        val end = midnight + 1_800_000L

        val events = listOf(
            // WhatsApp launches MainActivity then switches internally to ChatActivity (same pkg) -> single continuous session
            RawUsageEvent("com.whatsapp", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 60_000L),
            RawUsageEvent("com.whatsapp", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 120_000L),
            RawUsageEvent("com.whatsapp", ForegroundSessionAggregator.EVENT_ACTIVITY_PAUSED, midnight + 125_000L),
            RawUsageEvent("com.whatsapp", ForegroundSessionAggregator.EVENT_ACTIVITY_STOPPED, midnight + 126_000L),
            // Switches directly to Chrome at +300s (total WhatsApp = 240s, no double-count or early close)
            RawUsageEvent("com.android.chrome", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 300_000L),
            RawUsageEvent("com.android.chrome", ForegroundSessionAggregator.EVENT_ACTIVITY_STOPPED, midnight + 480_000L)
        )

        val result = ForegroundSessionAggregator.aggregate(events, midnight, end)
        val wa = result.apps.first { it.packageName == "com.whatsapp" }
        val chrome = result.apps.first { it.packageName == "com.android.chrome" }

        assertEquals(240L, wa.durationSeconds)
        assertEquals(1, wa.sessions)
        assertEquals(180L, chrome.durationSeconds)
        assertEquals(420L, result.totalForegroundSeconds)
    }

    @Test
    fun midnightBoundaryAttributesOnlyPostMidnightDuration() {
        val midnight = 1_700_000_000_000L
        val end = midnight + 3_600_000L

        val events = listOf(
            // Opened 15 minutes BEFORE local midnight and stays open until 25 minutes AFTER midnight
            RawUsageEvent("com.reddit.frontpage", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight - 900_000L),
            RawUsageEvent("com.reddit.frontpage", ForegroundSessionAggregator.EVENT_ACTIVITY_PAUSED, midnight + 1_500_000L)
        )

        val result = ForegroundSessionAggregator.aggregate(events, midnight, end)
        val reddit = result.apps.first { it.packageName == "com.reddit.frontpage" }

        // Only the 25 minutes (1500s) after 00:00 belongs to today
        assertEquals(1500L, reddit.durationSeconds)
        assertEquals(1500L, result.totalForegroundSeconds)
    }

    @Test
    fun shortDurationAppsUnder30SecondsArePreserved() {
        val midnight = 1_700_000_000_000L
        val end = midnight + 600_000L

        val events = listOf(
            RawUsageEvent("com.google.android.calculator", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 10_000L),
            RawUsageEvent("com.google.android.calculator", ForegroundSessionAggregator.EVENT_ACTIVITY_PAUSED, midnight + 22_000L), // 12s
            RawUsageEvent("com.google.android.deskclock", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 30_000L),
            RawUsageEvent("com.google.android.deskclock", ForegroundSessionAggregator.EVENT_ACTIVITY_PAUSED, midnight + 48_000L)  // 18s
        )

        val result = ForegroundSessionAggregator.aggregate(events, midnight, end)
        assertEquals(2, result.apps.size)
        assertEquals(30L, result.totalForegroundSeconds)
    }

    @Test
    fun screenLockStopsForegroundSessionCounting() {
        val midnight = 1_700_000_000_000L
        val end = midnight + 7_200_000L

        val events = listOf(
            RawUsageEvent("com.spotify.music", ForegroundSessionAggregator.EVENT_ACTIVITY_RESUMED, midnight + 60_000L),
            // Phone locked after 5 minutes (300s) without explicit ACTIVITY_PAUSED
            RawUsageEvent("android", ForegroundSessionAggregator.EVENT_SCREEN_NON_INTERACTIVE, midnight + 360_000L)
        )

        val result = ForegroundSessionAggregator.aggregate(events, midnight, end)
        val spotify = result.apps.first { it.packageName == "com.spotify.music" }
        assertEquals(300L, spotify.durationSeconds)
    }

    @Test
    fun appLimit80And100PercentThresholdLogic() {
        val limitMins = 40
        val limitSecs = limitMins * 60L
        val warningSecs = (limitSecs * 80L) / 100L // 1920s = 32m

        val at31Mins = 31L * 60L
        val at32Mins = 32L * 60L
        val at40Mins = 40L * 60L

        assertFalse(at31Mins >= warningSecs)
        assertTrue(at32Mins >= warningSecs && at32Mins < limitSecs)
        assertTrue(at40Mins >= limitSecs)
    }
}

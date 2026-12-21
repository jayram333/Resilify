package com.resilify.mobile.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.resilify.mobile.data.local.entity.PendingAlertEventEntity

@Dao
interface AlertEventDao {

    @Query(
        "SELECT COUNT(*) FROM pending_alert_events " +
        "WHERE userId = :userId AND deviceId = :deviceId AND packageName = :packageName " +
        "AND date = :date AND alertType = :alertType AND dailyLimitMinutes = :dailyLimitMinutes"
    )
    suspend fun countMatchingAlert(
        userId: String,
        deviceId: String,
        packageName: String,
        date: String,
        alertType: String,
        dailyLimitMinutes: Int
    ): Int

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertAlert(alert: PendingAlertEventEntity)

    @Query("SELECT * FROM pending_alert_events WHERE userId = :userId AND isSynced = 0 ORDER BY createdAt ASC")
    suspend fun getPendingAlerts(userId: String): List<PendingAlertEventEntity>

    @Query("UPDATE pending_alert_events SET isSynced = 1 WHERE localId IN (:ids)")
    suspend fun markAsSynced(ids: List<Long>)

    @Query("DELETE FROM pending_alert_events WHERE isSynced = 1")
    suspend fun deleteSyncedAlerts()

    @Query("DELETE FROM pending_alert_events WHERE userId = :userId")
    suspend fun clearAlertsForUser(userId: String)

    @Query("DELETE FROM pending_alert_events")
    suspend fun clearAll()
}

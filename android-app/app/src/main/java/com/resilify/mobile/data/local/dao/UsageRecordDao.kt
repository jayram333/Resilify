package com.resilify.mobile.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.resilify.mobile.data.local.entity.OfflineUsageRecordEntity

@Dao
interface UsageRecordDao {

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertRecords(records: List<OfflineUsageRecordEntity>)

    @Query("SELECT * FROM offline_usage_records WHERE isSynced = 0 ORDER BY createdAt ASC")
    suspend fun getPendingRecords(): List<OfflineUsageRecordEntity>

    @Query("SELECT COUNT(*) FROM offline_usage_records WHERE isSynced = 0")
    suspend fun getPendingCount(): Int

    @Query("UPDATE offline_usage_records SET isSynced = 1 WHERE localId IN (:ids)")
    suspend fun markAsSynced(ids: List<Long>)

    @Query("DELETE FROM offline_usage_records WHERE isSynced = 1")
    suspend fun deleteSyncedRecords()

    @Query("DELETE FROM offline_usage_records WHERE isSynced = 0 AND date = :date AND deviceId = :deviceId")
    suspend fun clearPendingForDate(date: String, deviceId: String)

    @Query("DELETE FROM offline_usage_records")
    suspend fun deleteAll()
}

package com.resilify.mobile.data.local.dao

import androidx.room.Dao
import androidx.room.Insert
import androidx.room.OnConflictStrategy
import androidx.room.Query
import com.resilify.mobile.data.local.entity.CachedAppLimitEntity

@Dao
interface AppLimitDao {

    @Query("SELECT * FROM cached_app_limits WHERE userId = :userId AND enabled = 1")
    suspend fun getEnabledLimitsForUser(userId: String): List<CachedAppLimitEntity>

    @Insert(onConflict = OnConflictStrategy.REPLACE)
    suspend fun insertLimits(limits: List<CachedAppLimitEntity>)

    @Query("DELETE FROM cached_app_limits WHERE userId = :userId")
    suspend fun clearLimitsForUser(userId: String)

    @Query("DELETE FROM cached_app_limits")
    suspend fun clearAll()
}

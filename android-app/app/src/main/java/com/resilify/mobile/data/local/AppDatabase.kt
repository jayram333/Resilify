package com.resilify.mobile.data.local

import android.content.Context
import androidx.room.Database
import androidx.room.Room
import androidx.room.RoomDatabase
import com.resilify.mobile.data.local.dao.AlertEventDao
import com.resilify.mobile.data.local.dao.AppLimitDao
import com.resilify.mobile.data.local.dao.UsageRecordDao
import com.resilify.mobile.data.local.entity.CachedAppLimitEntity
import com.resilify.mobile.data.local.entity.OfflineUsageRecordEntity
import com.resilify.mobile.data.local.entity.PendingAlertEventEntity

@Database(
    entities = [
        OfflineUsageRecordEntity::class,
        CachedAppLimitEntity::class,
        PendingAlertEventEntity::class
    ],
    version = 2,
    exportSchema = false
)
abstract class AppDatabase : RoomDatabase() {

    abstract fun usageRecordDao(): UsageRecordDao
    abstract fun appLimitDao(): AppLimitDao
    abstract fun alertEventDao(): AlertEventDao

    companion object {
        @Volatile
        private var INSTANCE: AppDatabase? = null

        fun getInstance(context: Context): AppDatabase {
            return INSTANCE ?: synchronized(this) {
                val instance = Room.databaseBuilder(
                    context.applicationContext,
                    AppDatabase::class.java,
                    "resilify_mobile_offline_db"
                )
                    .fallbackToDestructiveMigration()
                    .build()
                INSTANCE = instance
                instance
            }
        }
    }
}

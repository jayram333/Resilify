# ProGuard rules for Resilify AI Companion
-keepattributes *Annotation*
-keepclassmembers class * {
    @com.google.gson.annotations.SerializedName <fields>;
}
-keep class com.resilify.ai.companion.data.model.** { *; }

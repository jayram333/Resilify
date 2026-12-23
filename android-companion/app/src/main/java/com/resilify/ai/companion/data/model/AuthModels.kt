package com.resilify.ai.companion.data.model

import com.google.gson.annotations.SerializedName

data class LoginRequest(
    @SerializedName("email") val email: String,
    @SerializedName("password") val password: String
)

data class AuthResponse(
    @SerializedName("access_token") val accessToken: String,
    @SerializedName("token_type") val tokenType: String,
    @SerializedName("user") val user: UserDto
)

data class UserDto(
    @SerializedName("id") val id: String,
    @SerializedName("name") val name: String,
    @SerializedName("email") val email: String,
    @SerializedName("location") val location: String? = null,
    @SerializedName("institution") val institution: String? = null,
    @SerializedName("role") val role: String = "user",
    @SerializedName("dailyGoalHours") val dailyGoalHours: Float = 4.0f
)

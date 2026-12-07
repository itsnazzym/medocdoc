import java.util.Properties

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

val keyProps = Properties()
val keyPropsFile = rootProject.file("key.properties")
if (keyPropsFile.exists()) keyPropsFile.inputStream().use { keyProps.load(it) }

android {
    namespace = "dev.medocdoc.medocdoc"
    compileSdk = 37
    ndkVersion = flutter.ndkVersion

    compileOptions {
        isCoreLibraryDesugaringEnabled = true
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        applicationId = "dev.medocdoc.app"
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        create("release") {
            if (keyPropsFile.exists()) {
                keyAlias = requireNotNull(keyProps["keyAlias"] as String?) { "key.properties lacks keyAlias" }
                keyPassword = requireNotNull(keyProps["keyPassword"] as String?) { "key.properties lacks keyPassword" }
                storeFile = file(requireNotNull(keyProps["storeFile"] as String?) { "key.properties lacks storeFile" })
                storePassword = requireNotNull(keyProps["storePassword"] as String?) { "key.properties lacks storePassword" }
            }
        }
    }

    buildTypes {
        release {
            // No fallback to the debug key: release tasks fail loudly without key.properties.
            signingConfig = signingConfigs.getByName("release")
        }
    }
}

tasks.configureEach {
    if (name.contains("Release")) {
        doFirst {
            if (!keyPropsFile.exists()) {
                throw GradleException("android/key.properties is missing: release builds must be signed with the Medocdoc key.")
            }
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

dependencies {
    coreLibraryDesugaring("com.android.tools:desugar_jdk_libs:2.1.5")
}

flutter {
    source = "../.."
}

package io.github.iffix.neutrino.remote_desktop

import io.github.iffix.neutrino.RepositoryFiles
import java.lang.reflect.Modifier
import org.junit.Assert.assertTrue
import org.junit.Test

class RustDeskNativeTest {
    @Test
    fun everyExternalCallHasItsJniExportUnderThePackageName() {
        val source = RepositoryFiles.text("client/android/app/src/main/cpp/rustdesk_jni.c")
        val prefix = "Java_" + jniMangled(RustDeskNative::class.java.name) + "_"
        val calls = RustDeskNative::class.java.declaredMethods.filter { Modifier.isNative(it.modifiers) }

        assertTrue(calls.isNotEmpty())
        for (call in calls) {
            val export = prefix + jniMangled(call.name)
            assertTrue(export, Regex("\\b" + Regex.escape(export) + "\\(").containsMatchIn(source))
        }
    }

    private fun jniMangled(name: String): String = name.replace("_", "_1").replace('.', '_')
}

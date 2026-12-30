import React, { useState } from "react";
import {
  View,
  Text,
  TextInput,
  Pressable,
  StyleSheet,
  useColorScheme,
  ActivityIndicator,
  ScrollView,
} from "react-native";
import { useRouter } from "expo-router";
import { Colors } from "@/theme/colors";
import { api, setSession } from "@/lib/api";

export default function LoginScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleLogin = async (loginEmail = email, loginPassword = password) => {
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/login", {
        email: loginEmail,
        password: loginPassword,
        remember_me: true,
      });
      setSession(data);
      router.replace("/(app)");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Invalid email or password");
    } finally {
      setLoading(false);
    }
  };

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: theme.background }]}
      contentContainerStyle={styles.content}
    >
      <View style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
        <Text style={[styles.title, { color: theme.foreground }]}>Welcome Back</Text>
        <Text style={[styles.subtitle, { color: theme.mutedText }]}>
          Sign in to your Unify account
        </Text>

        {error ? <Text style={styles.error}>{error}</Text> : null}

        <TextInput
          value={email}
          onChangeText={setEmail}
          placeholder="Email address"
          placeholderTextColor={theme.mutedText}
          autoCapitalize="none"
          keyboardType="email-address"
          style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
        />

        <TextInput
          value={password}
          onChangeText={setPassword}
          placeholder="Password"
          placeholderTextColor={theme.mutedText}
          secureTextEntry
          style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
        />

        <Pressable
          onPress={() => handleLogin()}
          disabled={loading}
          style={[styles.button, { backgroundColor: theme.buttonBg }]}
        >
          {loading ? (
            <ActivityIndicator color="#ffffff" />
          ) : (
            <Text style={styles.buttonText}>Sign In</Text>
          )}
        </Pressable>

        <Pressable
          onPress={() => handleLogin("john.doe@example.com", "Password123!")}
          style={[styles.secondaryBtn, { borderColor: theme.border }]}
        >
          <Text style={[styles.secondaryText, { color: theme.foreground }]}>
            Quick Demo Sign In (John Doe)
          </Text>
        </Pressable>

        <Pressable onPress={() => router.push("/(auth)/register")} style={styles.linkRow}>
          <Text style={[styles.linkText, { color: theme.buttonBg }]}>
            New to Unify? Create account
          </Text>
        </Pressable>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  content: { flexGrow: 1, justifyContent: "center", padding: 20 },
  card: { borderWidth: 1, borderRadius: 16, padding: 22, maxWidth: 440, width: "100%", alignSelf: "center" },
  title: { fontSize: 24, fontWeight: "800", marginBottom: 4 },
  subtitle: { fontSize: 14, marginBottom: 18 },
  error: { color: "#ef4444", fontSize: 13, marginBottom: 12 },
  input: { borderWidth: 1, borderRadius: 10, paddingHorizontal: 14, paddingVertical: 12, marginBottom: 12, fontSize: 15 },
  button: { borderRadius: 10, paddingVertical: 13, alignItems: "center", marginTop: 4 },
  buttonText: { color: "#ffffff", fontWeight: "700", fontSize: 15 },
  secondaryBtn: { borderWidth: 1, borderRadius: 10, paddingVertical: 11, alignItems: "center", marginTop: 10 },
  secondaryText: { fontWeight: "600", fontSize: 13 },
  linkRow: { marginTop: 16, alignItems: "center" },
  linkText: { fontSize: 14, fontWeight: "600" },
});

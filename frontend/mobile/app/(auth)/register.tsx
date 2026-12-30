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

export default function RegisterScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const router = useRouter();

  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const handleRegister = async () => {
    setError("");
    setLoading(true);
    try {
      const { data } = await api.post("/auth/register", {
        full_name: fullName,
        username,
        email,
        password,
      });
      setSession(data);
      router.replace("/(app)");
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Registration failed");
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
        <Text style={[styles.title, { color: theme.foreground }]}>Create Account</Text>
        <Text style={[styles.subtitle, { color: theme.mutedText }]}>
          Join Unify on mobile & web
        </Text>

        {error ? <Text style={styles.error}>{error}</Text> : null}

        <TextInput
          value={fullName}
          onChangeText={setFullName}
          placeholder="Full Name"
          placeholderTextColor={theme.mutedText}
          style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
        />
        <TextInput
          value={username}
          onChangeText={setUsername}
          placeholder="Username"
          placeholderTextColor={theme.mutedText}
          autoCapitalize="none"
          style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
        />
        <TextInput
          value={email}
          onChangeText={setEmail}
          placeholder="Email"
          placeholderTextColor={theme.mutedText}
          autoCapitalize="none"
          keyboardType="email-address"
          style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
        />
        <TextInput
          value={password}
          onChangeText={setPassword}
          placeholder="Password (min 6 chars)"
          placeholderTextColor={theme.mutedText}
          secureTextEntry
          style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
        />

        <Pressable
          onPress={handleRegister}
          disabled={loading}
          style={[styles.button, { backgroundColor: theme.buttonBg }]}
        >
          {loading ? (
            <ActivityIndicator color="#ffffff" />
          ) : (
            <Text style={styles.buttonText}>Create Account</Text>
          )}
        </Pressable>

        <Pressable onPress={() => router.push("/(auth)/login")} style={styles.linkRow}>
          <Text style={[styles.linkText, { color: theme.buttonBg }]}>
            Already have an account? Sign in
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
  linkRow: { marginTop: 16, alignItems: "center" },
  linkText: { fontSize: 14, fontWeight: "600" },
});

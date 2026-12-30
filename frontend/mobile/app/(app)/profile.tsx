import React, { useEffect, useState } from "react";
import { View, Text, TextInput, Pressable, ScrollView, StyleSheet, useColorScheme } from "react-native";
import { useRouter } from "expo-router";
import { Colors } from "@/theme/colors";
import { useResponsive } from "@/hooks/useResponsive";
import { api, clearSession, getToken } from "@/lib/api";
import { MobileSkeletonList } from "@/components/StateViews";

export default function ProfileScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();
  const router = useRouter();

  const [profile, setProfile] = useState<any>(null);
  const [stats, setStats] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [bio, setBio] = useState("");
  const [editing, setEditing] = useState(false);

  const loadProfile = async () => {
    if (!getToken()) {
      setProfile(null);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const [pRes, sRes] = await Promise.all([api.get("/users/me/profile"), api.get("/users/me/stats")]);
      setProfile(pRes.data);
      setBio(pRes.data.bio || "");
      setStats(sRes.data);
    } catch {
      setProfile(null);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const saveBio = async () => {
    try {
      const { data } = await api.put("/users/me/personal-info", { bio });
      setProfile(data);
      setEditing(false);
    } catch {}
  };

  const handleLogout = async () => {
    try {
      await api.post("/auth/logout");
    } catch {}
    clearSession();
    router.replace("/(auth)/login");
  };

  if (loading) {
    return (
      <ScrollView
        style={[styles.container, { backgroundColor: theme.background }]}
        contentContainerStyle={[styles.content, isTablet && styles.tabletContent]}
      >
        <MobileSkeletonList count={2} />
      </ScrollView>
    );
  }

  if (!profile) {
    return (
      <View style={[styles.center, { backgroundColor: theme.background }]}>
        <View style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border, width: "100%", maxWidth: 400 }]}>
          <Text style={[styles.name, { color: theme.foreground }]}>Not Signed In</Text>
          <Text style={{ color: theme.mutedText, marginBottom: 14 }}>
            Sign in to view your profile, stats, and sync across web & mobile.
          </Text>
          <Pressable onPress={() => router.push("/(auth)/login")} style={[styles.btn, { backgroundColor: theme.buttonBg }]}>
            <Text style={styles.btnText}>Sign In</Text>
          </Pressable>
          <Pressable onPress={() => router.push("/(anonymous)/anonymous")} style={[styles.outlineBtn, { borderColor: theme.border }]}>
            <Text style={{ color: theme.foreground, fontWeight: "600" }}>Open Anonymous Mode</Text>
          </Pressable>
        </View>
      </View>
    );
  }

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: theme.background }]}
      contentContainerStyle={[styles.content, isTablet && styles.tabletContent]}
    >
      <View style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
        <Text style={[styles.name, { color: theme.foreground }]}>{profile.full_name}</Text>
        <Text style={{ color: theme.mutedText }}>@{profile.username} · {profile.job_role}</Text>
        {editing ? (
          <View style={{ gap: 8, marginTop: 10 }}>
            <TextInput
              value={bio}
              onChangeText={setBio}
              multiline
              style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
            />
            <Pressable onPress={saveBio} style={[styles.btn, { backgroundColor: theme.buttonBg }]}>
              <Text style={styles.btnText}>Save Bio</Text>
            </Pressable>
          </View>
        ) : (
          <View style={{ gap: 8, marginTop: 10 }}>
            <Text style={{ color: theme.foreground, lineHeight: 20 }}>{profile.bio || "No bio yet."}</Text>
            <Pressable onPress={() => setEditing(true)} style={[styles.outlineBtn, { borderColor: theme.border }]}>
              <Text style={{ color: theme.buttonBg, fontWeight: "600" }}>Edit Bio</Text>
            </Pressable>
          </View>
        )}
      </View>

      {stats && (
        <View style={[styles.statsGrid, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
          {[
            ["Followers", stats.followers],
            ["Following", stats.following],
            ["Posts", stats.posts],
            ["Articles", stats.articles],
            ["Views", stats.views],
            ["Likes", stats.likes],
          ].map(([label, val]) => (
            <View key={String(label)} style={styles.statItem}>
              <Text style={[styles.statVal, { color: theme.foreground }]}>{val}</Text>
              <Text style={{ color: theme.mutedText, fontSize: 12 }}>{label}</Text>
            </View>
          ))}
        </View>
      )}

      <View style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
        <Pressable onPress={() => router.push("/(anonymous)/anonymous")} style={[styles.outlineBtn, { borderColor: theme.border }]}>
          <Text style={{ color: theme.foreground, fontWeight: "600" }}>Switch to Anonymous Mode</Text>
        </Pressable>
        <Pressable onPress={handleLogout} style={[styles.btn, { backgroundColor: "#ef4444", marginTop: 10 }]}>
          <Text style={styles.btnText}>Log Out</Text>
        </Pressable>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  center: { flex: 1, justifyContent: "center", alignItems: "center", padding: 20 },
  content: { padding: 14, gap: 14 },
  tabletContent: { padding: 24, maxWidth: 820, width: "100%", alignSelf: "center" },
  card: { borderWidth: 1, borderRadius: 14, padding: 16, gap: 6 },
  name: { fontSize: 21, fontWeight: "800" },
  input: { borderWidth: 1, borderRadius: 10, padding: 10, minHeight: 70 },
  btn: { borderRadius: 10, paddingVertical: 12, alignItems: "center" },
  btnText: { color: "#fff", fontWeight: "700" },
  outlineBtn: { borderWidth: 1, borderRadius: 10, paddingVertical: 10, alignItems: "center", marginTop: 6 },
  statsGrid: { borderWidth: 1, borderRadius: 14, padding: 14, flexDirection: "row", flexWrap: "wrap" },
  statItem: { width: "33.3%", alignItems: "center", paddingVertical: 10 },
  statVal: { fontSize: 18, fontWeight: "800" },
});

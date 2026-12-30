import React, { useEffect, useState } from "react";
import { View, Text, Pressable, ScrollView, StyleSheet, useColorScheme } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { Colors } from "@/theme/colors";
import { useResponsive } from "@/hooks/useResponsive";
import { api, getToken } from "@/lib/api";
import { MobileEmptyState, MobileSkeletonList } from "@/components/StateViews";

export default function SavedScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();

  const [type, setType] = useState<"article" | "video" | "opinion">("article");
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      setItems([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    api
      .get(`/saved?type=${type}`)
      .then((r) => setItems(r.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, [type]);

  const handleUnsave = async (item: any) => {
    try {
      await api.post("/saved/toggle", { target_type: item.target_type, target_id: item.target_id });
      setItems((prev) => prev.filter((i) => i.saved_id !== item.saved_id));
    } catch {}
  };

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: theme.background }]}
      contentContainerStyle={[styles.content, isTablet && styles.tabletContent]}
    >
      <View style={[styles.tabsRow, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
        {(["article", "video", "opinion"] as const).map((t) => (
          <Pressable
            key={t}
            onPress={() => setType(t)}
            style={[styles.tabBtn, type === t && { backgroundColor: theme.buttonBg }]}
          >
            <Text style={{ color: type === t ? "#fff" : theme.foreground, fontWeight: "700", textTransform: "capitalize" }}>
              {t}s
            </Text>
          </Pressable>
        ))}
      </View>

      {loading ? (
        <MobileSkeletonList count={3} />
      ) : items.length === 0 ? (
        <MobileEmptyState
          title={`No saved ${type}s`}
          subtitle={
            getToken()
              ? "Bookmark items from Home, Articles, or Opinions to see them here."
              : "Sign in from Profile to view your saved items."
          }
          icon="bookmark-outline"
        />
      ) : (
        items.map((item) => (
          <View key={item.saved_id} style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
            <View style={styles.row}>
              <Text style={[styles.title, { color: theme.foreground, flex: 1 }]}>{item.title}</Text>
              <Pressable onPress={() => handleUnsave(item)}>
                <Ionicons name="heart" size={20} color="#ef4444" />
              </Pressable>
            </View>
            <Text style={{ color: theme.mutedText, fontSize: 13 }}>{item.description}</Text>
          </View>
        ))
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  content: { padding: 14, gap: 12 },
  tabletContent: { padding: 24, maxWidth: 860, width: "100%", alignSelf: "center" },
  tabsRow: { flexDirection: "row", borderWidth: 1, borderRadius: 10, padding: 3, gap: 4 },
  tabBtn: { flex: 1, paddingVertical: 10, borderRadius: 8, alignItems: "center" },
  card: { borderWidth: 1, borderRadius: 14, padding: 15, gap: 6 },
  row: { flexDirection: "row", alignItems: "center", gap: 10 },
  title: { fontSize: 16, fontWeight: "700" },
});

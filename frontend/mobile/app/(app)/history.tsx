import React, { useEffect, useState } from "react";
import { View, Text, Pressable, ScrollView, StyleSheet, useColorScheme } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { Colors } from "@/theme/colors";
import { useResponsive } from "@/hooks/useResponsive";
import { api, getToken } from "@/lib/api";
import { MobileEmptyState, MobileSkeletonList } from "@/components/StateViews";

export default function HistoryScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();

  const [type, setType] = useState("all");
  const [items, setItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      setItems([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    const q = type === "all" ? "" : `?type=${type}`;
    api
      .get(`/history${q}`)
      .then((r) => setItems(r.data || []))
      .catch(() => setItems([]))
      .finally(() => setLoading(false));
  }, [type]);

  const toggleFav = async (id: number) => {
    try {
      const { data } = await api.post(`/history/${id}/favorite`);
      setItems((prev) => prev.map((i) => (i.id === id ? { ...i, isFavorite: data.isFavorite } : i)));
    } catch {}
  };

  const deleteItem = async (id: number) => {
    try {
      await api.post("/history/bulk-delete", { ids: [id] });
      setItems((prev) => prev.filter((i) => i.id !== id));
    } catch {}
  };

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: theme.background }]}
      contentContainerStyle={[styles.content, isTablet && styles.tabletContent]}
    >
      <View style={styles.chipsRow}>
        {["all", "article", "video", "opinion"].map((t) => (
          <Pressable
            key={t}
            onPress={() => setType(t)}
            style={[styles.chip, { backgroundColor: type === t ? theme.buttonBg : theme.boxBg, borderColor: theme.border }]}
          >
            <Text style={{ color: type === t ? "#fff" : theme.foreground, fontWeight: "600", textTransform: "capitalize" }}>
              {t}
            </Text>
          </Pressable>
        ))}
      </View>

      {loading ? (
        <MobileSkeletonList count={3} />
      ) : items.length === 0 ? (
        <MobileEmptyState
          title="No history yet"
          subtitle={
            getToken()
              ? "Articles, videos, and opinions you view will appear here."
              : "Sign in from Profile to view your activity history."
          }
          icon="time-outline"
        />
      ) : (
        items.map((item) => (
          <View key={item.id} style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
            <View style={styles.row}>
              <Text style={[styles.title, { color: theme.foreground, flex: 1 }]}>{item.title || item.action}</Text>
              <Pressable onPress={() => toggleFav(item.id)}>
                <Ionicons name={item.isFavorite ? "star" : "star-outline"} size={19} color={item.isFavorite ? "#eab308" : theme.mutedText} />
              </Pressable>
              <Pressable onPress={() => deleteItem(item.id)}>
                <Ionicons name="trash-outline" size={19} color="#ef4444" />
              </Pressable>
            </View>
            <Text style={{ color: theme.mutedText, fontSize: 12 }}>
              {item.category} · {item.date}
            </Text>
            {item.preview ? <Text style={{ color: theme.mutedText, fontSize: 13 }}>{item.preview}</Text> : null}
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
  chipsRow: { flexDirection: "row", gap: 8 },
  chip: { borderWidth: 1, borderRadius: 20, paddingHorizontal: 14, paddingVertical: 7 },
  card: { borderWidth: 1, borderRadius: 14, padding: 15, gap: 6 },
  row: { flexDirection: "row", alignItems: "center", gap: 12 },
  title: { fontSize: 15, fontWeight: "700" },
});

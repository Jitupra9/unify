import React, { useEffect, useState } from "react";
import {
  View,
  Text,
  TextInput,
  Pressable,
  ScrollView,
  StyleSheet,
  useColorScheme,
  Modal,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { Colors } from "@/theme/colors";
import { useResponsive } from "@/hooks/useResponsive";
import { api } from "@/lib/api";
import { MobileEmptyState, MobileSkeletonList } from "@/components/StateViews";

const CATEGORIES = ["all", "Tech", "Business", "Health", "Sports"];

export default function ArticlesScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();

  const [articles, setArticles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [category, setCategory] = useState("all");
  const [search, setSearch] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");

  const loadArticles = async () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (category !== "all") params.set("category", category);
    if (search.trim()) params.set("search", search.trim());
    try {
      const { data } = await api.get(`/articles?${params.toString()}`);
      setArticles(data || []);
    } catch {
      setArticles([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadArticles();
  }, [category, search]);

  const handleSave = async (id: number) => {
    try {
      const { data } = await api.post("/saved/toggle", { target_type: "article", target_id: id });
      setArticles((prev) => prev.map((a) => (a.id === id ? { ...a, is_saved: data.saved } : a)));
    } catch {}
  };

  const handleCreate = async () => {
    if (!title.trim() || body.trim().length < 10) return;
    try {
      const { data } = await api.post("/articles", {
        title: title.trim(),
        content: body.trim(),
        category: category === "all" ? "Tech" : category,
      });
      setArticles((prev) => [data, ...prev]);
      setTitle("");
      setBody("");
      setShowCreate(false);
    } catch {}
  };

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: theme.background }]}
      contentContainerStyle={[styles.content, isTablet && styles.tabletContent]}
    >
      <View style={styles.topRow}>
        <TextInput
          value={search}
          onChangeText={setSearch}
          placeholder="Search articles..."
          placeholderTextColor={theme.mutedText}
          style={[styles.searchInput, { color: theme.foreground, borderColor: theme.border, backgroundColor: theme.boxBg }]}
        />
        <Pressable onPress={() => setShowCreate(true)} style={[styles.newBtn, { backgroundColor: theme.buttonBg }]}>
          <Text style={styles.newBtnText}>+ New</Text>
        </Pressable>
      </View>

      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.chipsRow}>
        {CATEGORIES.map((cat) => (
          <Pressable
            key={cat}
            onPress={() => setCategory(cat)}
            style={[
              styles.chip,
              {
                backgroundColor: category === cat ? theme.buttonBg : theme.boxBg,
                borderColor: theme.border,
              },
            ]}
          >
            <Text style={{ color: category === cat ? "#fff" : theme.foreground, fontWeight: "600", fontSize: 13 }}>
              {cat === "all" ? "All" : cat}
            </Text>
          </Pressable>
        ))}
      </ScrollView>

      {loading ? (
        <MobileSkeletonList count={3} />
      ) : articles.length === 0 ? (
        <MobileEmptyState
          title="No articles found"
          subtitle="Try another category or publish a new article."
          icon="book-outline"
        />
      ) : (
        articles.map((art) => (
        <View key={art.id} style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
          <View style={styles.cardHeader}>
            <Text style={[styles.badge, { color: theme.buttonBg }]}>{art.category}</Text>
            <Pressable onPress={() => handleSave(art.id)}>
              <Ionicons name={art.is_saved ? "bookmark" : "bookmark-outline"} size={20} color={art.is_saved ? theme.buttonBg : theme.mutedText} />
            </Pressable>
          </View>
          <Text style={[styles.title, { color: theme.foreground }]}>{art.title}</Text>
          <Text style={[styles.excerpt, { color: theme.mutedText }]} numberOfLines={3}>
            {art.excerpt}
          </Text>
          <View style={styles.metaRow}>
            <Text style={{ color: theme.mutedText, fontSize: 12 }}>{art.author} · {art.read_time}</Text>
            <Text style={{ color: theme.mutedText, fontSize: 12 }}>{art.views} views · {art.likes} likes</Text>
          </View>
        </View>
      ))
      )}

      <Modal visible={showCreate} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={[styles.modalCard, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
            <Text style={[styles.title, { color: theme.foreground }]}>Publish Article</Text>
            <TextInput
              value={title}
              onChangeText={setTitle}
              placeholder="Article title"
              placeholderTextColor={theme.mutedText}
              style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
            />
            <TextInput
              value={body}
              onChangeText={setBody}
              placeholder="Write article content (min 10 chars)..."
              placeholderTextColor={theme.mutedText}
              multiline
              style={[styles.input, { minHeight: 110, color: theme.foreground, borderColor: theme.border }]}
            />
            <View style={styles.modalActions}>
              <Pressable onPress={() => setShowCreate(false)} style={[styles.cancelBtn, { borderColor: theme.border }]}>
                <Text style={{ color: theme.foreground }}>Cancel</Text>
              </Pressable>
              <Pressable onPress={handleCreate} style={[styles.newBtn, { backgroundColor: theme.buttonBg }]}>
                <Text style={styles.newBtnText}>Publish</Text>
              </Pressable>
            </View>
          </View>
        </View>
      </Modal>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  content: { padding: 14, gap: 12 },
  tabletContent: { padding: 24, maxWidth: 900, width: "100%", alignSelf: "center" },
  topRow: { flexDirection: "row", gap: 10 },
  searchInput: { flex: 1, borderWidth: 1, borderRadius: 10, paddingHorizontal: 12, paddingVertical: 10, fontSize: 14 },
  newBtn: { borderRadius: 10, paddingHorizontal: 16, justifyContent: "center", alignItems: "center", paddingVertical: 10 },
  newBtnText: { color: "#fff", fontWeight: "700" },
  chipsRow: { gap: 8 },
  chip: { borderWidth: 1, borderRadius: 20, paddingHorizontal: 14, paddingVertical: 7 },
  card: { borderWidth: 1, borderRadius: 14, padding: 16, gap: 8 },
  cardHeader: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  badge: { fontSize: 12, fontWeight: "700", textTransform: "uppercase" },
  title: { fontSize: 17, fontWeight: "700" },
  excerpt: { fontSize: 14, lineHeight: 20 },
  metaRow: { flexDirection: "row", justifyContent: "space-between", marginTop: 4 },
  modalOverlay: { flex: 1, backgroundColor: "rgba(0,0,0,0.5)", justifyContent: "center", padding: 20 },
  modalCard: { borderWidth: 1, borderRadius: 16, padding: 18, gap: 12 },
  input: { borderWidth: 1, borderRadius: 10, padding: 10, fontSize: 14 },
  modalActions: { flexDirection: "row", justifyContent: "flex-end", gap: 10 },
  cancelBtn: { borderWidth: 1, borderRadius: 10, paddingHorizontal: 16, paddingVertical: 10 },
});

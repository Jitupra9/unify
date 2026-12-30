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

export default function OpinionScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();

  const [tab, setTab] = useState<"trending" | "recent" | "following">("trending");
  const [opinions, setOpinions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [poll, setPoll] = useState<any>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [body, setBody] = useState("");

  useEffect(() => {
    setLoading(true);
    api
      .get(`/opinions?tab=${tab}`)
      .then((r) => setOpinions(r.data || []))
      .catch(() => setOpinions([]))
      .finally(() => setLoading(false));
  }, [tab]);

  useEffect(() => {
    api.get("/community/poll").then((r) => setPoll(r.data)).catch(() => {});
  }, []);

  const handleReact = async (id: number, reaction: "like" | "dislike") => {
    try {
      const { data } = await api.post(`/opinions/${id}/react`, { reaction_type: reaction });
      setOpinions((prev) =>
        prev.map((o) =>
          o.numeric_id === id
            ? { ...o, stats: { ...o.stats, likes: data.likes, dislikes: data.dislikes } }
            : o
        )
      );
    } catch {}
  };

  const handleVote = async (optionId: number) => {
    if (!poll) return;
    try {
      const { data } = await api.post(`/community/poll/${poll.id}/vote/${optionId}`);
      setPoll(data);
    } catch {}
  };

  const handleCreate = async () => {
    if (!title.trim() || !body.trim()) return;
    try {
      const { data } = await api.post("/opinions", { title: title.trim(), body: body.trim(), category: "tech" });
      setOpinions((prev) => [data, ...prev]);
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
      <View style={styles.headerRow}>
        <View style={[styles.tabsRow, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
          {(["trending", "recent", "following"] as const).map((t) => (
            <Pressable
              key={t}
              onPress={() => setTab(t)}
              style={[styles.tabBtn, tab === t && { backgroundColor: theme.buttonBg }]}
            >
              <Text style={{ color: tab === t ? "#fff" : theme.foreground, fontWeight: "700", fontSize: 13, textTransform: "capitalize" }}>
                {t}
              </Text>
            </Pressable>
          ))}
        </View>
        <Pressable onPress={() => setShowCreate(true)} style={[styles.newBtn, { backgroundColor: theme.buttonBg }]}>
          <Text style={{ color: "#fff", fontWeight: "700" }}>+ Opinion</Text>
        </Pressable>
      </View>

      {poll && (
        <View style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
          <Text style={[styles.pollTitle, { color: theme.foreground }]}>Poll of the Day</Text>
          <Text style={{ color: theme.mutedText, marginBottom: 8 }}>{poll.question}</Text>
          {poll.options.map((opt: any) => (
            <Pressable
              key={opt.id}
              onPress={() => handleVote(opt.id)}
              style={[
                styles.pollOption,
                {
                  borderColor: poll.voted_option_id === opt.id ? theme.buttonBg : theme.border,
                },
              ]}
            >
              <Text style={{ color: theme.foreground, flex: 1 }}>{opt.text}</Text>
              <Text style={{ color: theme.buttonBg, fontWeight: "700" }}>{opt.percent}%</Text>
            </Pressable>
          ))}
        </View>
      )}

      {loading ? (
        <MobileSkeletonList count={3} />
      ) : opinions.length === 0 ? (
        <MobileEmptyState
          title="No opinions yet"
          subtitle="Start a conversation by sharing your perspective."
          icon="chatbubbles-outline"
        />
      ) : (
        opinions.map((op) => (
        <View key={op.id} style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
          <Text style={{ color: theme.mutedText, fontSize: 12 }}>
            {op.author?.name} · {op.timestamp}
          </Text>
          <Text style={[styles.opTitle, { color: theme.foreground }]}>{op.content?.title}</Text>
          <Text style={[styles.opBody, { color: theme.mutedText }]}>{op.content?.body}</Text>
          <View style={styles.actionsRow}>
            <Pressable onPress={() => handleReact(op.numeric_id, "like")} style={styles.actionBtn}>
              <Ionicons name="thumbs-up-outline" size={18} color={theme.buttonBg} />
              <Text style={{ color: theme.foreground }}>{op.stats?.likes}</Text>
            </Pressable>
            <Pressable onPress={() => handleReact(op.numeric_id, "dislike")} style={styles.actionBtn}>
              <Ionicons name="thumbs-down-outline" size={18} color={theme.mutedText} />
              <Text style={{ color: theme.mutedText }}>{op.stats?.dislikes}</Text>
            </Pressable>
            <View style={styles.actionBtn}>
              <Ionicons name="chatbubble-outline" size={18} color={theme.mutedText} />
              <Text style={{ color: theme.mutedText }}>{op.stats?.comments}</Text>
            </View>
          </View>
        </View>
      ))
      )}

      <Modal visible={showCreate} animationType="slide" transparent>
        <View style={styles.modalOverlay}>
          <View style={[styles.modalCard, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
            <Text style={[styles.opTitle, { color: theme.foreground }]}>Share Opinion</Text>
            <TextInput
              value={title}
              onChangeText={setTitle}
              placeholder="Title"
              placeholderTextColor={theme.mutedText}
              style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
            />
            <TextInput
              value={body}
              onChangeText={setBody}
              placeholder="Your perspective..."
              placeholderTextColor={theme.mutedText}
              multiline
              style={[styles.input, { minHeight: 100, color: theme.foreground, borderColor: theme.border }]}
            />
            <View style={styles.modalActions}>
              <Pressable onPress={() => setShowCreate(false)} style={[styles.cancelBtn, { borderColor: theme.border }]}>
                <Text style={{ color: theme.foreground }}>Cancel</Text>
              </Pressable>
              <Pressable onPress={handleCreate} style={[styles.newBtn, { backgroundColor: theme.buttonBg }]}>
                <Text style={{ color: "#fff", fontWeight: "700" }}>Publish</Text>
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
  tabletContent: { padding: 24, maxWidth: 860, width: "100%", alignSelf: "center" },
  headerRow: { flexDirection: "row", gap: 8, alignItems: "center" },
  tabsRow: { flex: 1, flexDirection: "row", borderWidth: 1, borderRadius: 10, padding: 3, gap: 4 },
  tabBtn: { flex: 1, paddingVertical: 8, borderRadius: 8, alignItems: "center" },
  newBtn: { borderRadius: 10, paddingHorizontal: 14, paddingVertical: 10 },
  card: { borderWidth: 1, borderRadius: 14, padding: 15, gap: 8 },
  pollTitle: { fontSize: 15, fontWeight: "800" },
  pollOption: { borderWidth: 1, borderRadius: 10, padding: 10, flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  opTitle: { fontSize: 17, fontWeight: "700" },
  opBody: { fontSize: 14, lineHeight: 20 },
  actionsRow: { flexDirection: "row", gap: 20, marginTop: 4 },
  actionBtn: { flexDirection: "row", alignItems: "center", gap: 6 },
  modalOverlay: { flex: 1, backgroundColor: "rgba(0,0,0,0.5)", justifyContent: "center", padding: 20 },
  modalCard: { borderWidth: 1, borderRadius: 16, padding: 18, gap: 12 },
  input: { borderWidth: 1, borderRadius: 10, padding: 10, fontSize: 14 },
  modalActions: { flexDirection: "row", justifyContent: "flex-end", gap: 10 },
  cancelBtn: { borderWidth: 1, borderRadius: 10, paddingHorizontal: 16, paddingVertical: 10 },
});

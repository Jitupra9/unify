import React, { useEffect, useState } from "react";
import {
  View,
  Text,
  TextInput,
  Pressable,
  ScrollView,
  StyleSheet,
  useColorScheme,
  RefreshControl,
} from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { Colors } from "@/theme/colors";
import { useResponsive } from "@/hooks/useResponsive";
import { api, getToken } from "@/lib/api";
import { MobileEmptyState, MobileSkeletonList } from "@/components/StateViews";

export default function HomeScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();

  const [tab, setTab] = useState<"posts" | "videos" | "photos">("posts");
  const [posts, setPosts] = useState<any[]>([]);
  const [stories, setStories] = useState<any[]>([]);
  const [newPost, setNewPost] = useState("");
  const [commentMap, setCommentMap] = useState<Record<number, string>>({});
  const [openCommentId, setOpenCommentId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const loadData = async (activeTab = tab) => {
    setLoading(true);
    try {
      const [postsRes, storiesRes] = await Promise.all([
        api.get(`/posts?tab=${activeTab}`),
        api.get("/posts/stories"),
      ]);
      setPosts(postsRes.data || []);
      setStories(storiesRes.data || []);
    } catch {
      setPosts([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData(tab);
  }, [tab]);

  const onRefresh = async () => {
    setRefreshing(true);
    await loadData(tab);
    setRefreshing(false);
  };

  const handleCreatePost = async () => {
    if (!newPost.trim()) return;
    try {
      const { data } = await api.post("/posts", { content: newPost.trim(), media_type: "text" });
      setPosts((prev) => [data, ...prev]);
      setNewPost("");
    } catch {}
  };

  const handleLike = async (postId: number) => {
    if (!getToken()) return;
    try {
      const { data } = await api.post(`/posts/${postId}/react`, { reaction_type: "like" });
      setPosts((prev) =>
        prev.map((p) => (p.id === postId ? { ...p, likes: data.likes, isLiked: data.isLiked } : p))
      );
    } catch {}
  };

  const handleShare = async (postId: number) => {
    try {
      const { data } = await api.post(`/posts/${postId}/share`);
      setPosts((prev) => prev.map((p) => (p.id === postId ? { ...p, shares: data.shares } : p)));
    } catch {}
  };

  const handleComment = async (postId: number) => {
    const text = (commentMap[postId] || "").trim();
    if (!text) return;
    try {
      const { data } = await api.post("/comments", {
        target_type: "post",
        target_id: postId,
        content: text,
      });
      setPosts((prev) =>
        prev.map((p) =>
          p.id === postId
            ? {
                ...p,
                comments: p.comments + 1,
                commentsList: [{ user: data.userName, text: data.content, time: data.timestamp }, ...(p.commentsList || [])],
              }
            : p
        )
      );
      setCommentMap((prev) => ({ ...prev, [postId]: "" }));
    } catch {}
  };

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: theme.background }]}
      contentContainerStyle={[styles.content, isTablet && styles.tabletContent]}
      refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} />}
    >
      {/* Composer */}
      <View style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
        <TextInput
          value={newPost}
          onChangeText={setNewPost}
          placeholder="What's on your mind?"
          placeholderTextColor={theme.mutedText}
          multiline
          style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
        />
        <Pressable onPress={handleCreatePost} style={[styles.postBtn, { backgroundColor: theme.buttonBg }]}>
          <Text style={styles.postBtnText}>Publish Post</Text>
        </Pressable>
      </View>

      {/* Stories */}
      {stories.length > 0 && (
        <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={styles.storiesRow}>
          {stories.map((s) => (
            <View key={s.id} style={[styles.storyCard, { backgroundColor: theme.boxBg, borderColor: theme.buttonBg }]}>
              <View style={[styles.storyAvatar, { backgroundColor: theme.buttonBg }]}>
                <Text style={styles.storyAvatarText}>{s.avatar}</Text>
              </View>
              <Text numberOfLines={1} style={[styles.storyName, { color: theme.foreground }]}>
                {s.user}
              </Text>
            </View>
          ))}
        </ScrollView>
      )}

      {/* Feed Tabs */}
      <View style={[styles.tabsRow, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
        {(["posts", "videos", "photos"] as const).map((t) => (
          <Pressable
            key={t}
            onPress={() => setTab(t)}
            style={[styles.tabBtn, tab === t && { borderBottomColor: theme.buttonBg, borderBottomWidth: 2 }]}
          >
            <Text style={{ color: tab === t ? theme.buttonBg : theme.mutedText, fontWeight: "700", textTransform: "capitalize" }}>
              {t}
            </Text>
          </Pressable>
        ))}
      </View>

      {/* Feed */}
      {loading ? (
        <MobileSkeletonList count={3} />
      ) : posts.length === 0 ? (
        <MobileEmptyState
          title={`No ${tab} yet`}
          subtitle="Be the first to share something with the Unify community."
          icon="newspaper-outline"
        />
      ) : (
        posts.map((post) => (
        <View key={post.id} style={[styles.card, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
          <View style={styles.postHeader}>
            <View style={[styles.avatar, { backgroundColor: theme.buttonBg }]}>
              <Text style={styles.avatarText}>{post.avatar}</Text>
            </View>
            <View style={{ flex: 1 }}>
              <Text style={[styles.author, { color: theme.foreground }]}>{post.user}</Text>
              <Text style={{ color: theme.mutedText, fontSize: 12 }}>
                {post.handle} · {post.time}
              </Text>
            </View>
          </View>

          <Text style={[styles.bodyText, { color: theme.foreground }]}>{post.content}</Text>

          <View style={[styles.actionsRow, { borderTopColor: theme.border }]}>
            <Pressable onPress={() => handleLike(post.id)} style={styles.actionBtn}>
              <Ionicons name={post.isLiked ? "heart" : "heart-outline"} size={18} color={post.isLiked ? theme.buttonBg : theme.mutedText} />
              <Text style={{ color: theme.mutedText, fontSize: 13 }}>{post.likes}</Text>
            </Pressable>
            <Pressable onPress={() => setOpenCommentId(openCommentId === post.id ? null : post.id)} style={styles.actionBtn}>
              <Ionicons name="chatbubble-outline" size={18} color={theme.mutedText} />
              <Text style={{ color: theme.mutedText, fontSize: 13 }}>{post.comments}</Text>
            </Pressable>
            <Pressable onPress={() => handleShare(post.id)} style={styles.actionBtn}>
              <Ionicons name="share-social-outline" size={18} color={theme.mutedText} />
              <Text style={{ color: theme.mutedText, fontSize: 13 }}>{post.shares}</Text>
            </Pressable>
          </View>

          {openCommentId === post.id && (
            <View style={{ marginTop: 10, gap: 8 }}>
              {(post.commentsList || []).map((c: any, idx: number) => (
                <View key={idx} style={[styles.commentBox, { borderColor: theme.border }]}>
                  <Text style={{ color: theme.foreground, fontWeight: "700", fontSize: 12 }}>{c.user}</Text>
                  <Text style={{ color: theme.foreground, fontSize: 13 }}>{c.text}</Text>
                </View>
              ))}
              <View style={styles.commentInputRow}>
                <TextInput
                  value={commentMap[post.id] || ""}
                  onChangeText={(val) => setCommentMap((prev) => ({ ...prev, [post.id]: val }))}
                  placeholder="Write a comment..."
                  placeholderTextColor={theme.mutedText}
                  style={[styles.commentInput, { color: theme.foreground, borderColor: theme.border }]}
                />
                <Pressable onPress={() => handleComment(post.id)} style={[styles.sendBtn, { backgroundColor: theme.buttonBg }]}>
                  <Text style={{ color: "#fff", fontWeight: "700", fontSize: 12 }}>Send</Text>
                </Pressable>
              </View>
            </View>
          )}
        </View>
      ))
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  content: { padding: 14, gap: 14 },
  tabletContent: { padding: 24, maxWidth: 820, width: "100%", alignSelf: "center" },
  card: { borderWidth: 1, borderRadius: 14, padding: 14 },
  input: { borderWidth: 1, borderRadius: 10, padding: 10, minHeight: 58, fontSize: 14, marginBottom: 10 },
  postBtn: { borderRadius: 10, paddingVertical: 10, alignItems: "center" },
  postBtnText: { color: "#fff", fontWeight: "700", fontSize: 14 },
  storiesRow: { gap: 10, paddingVertical: 2 },
  storyCard: { width: 84, height: 104, borderRadius: 12, borderWidth: 1.5, alignItems: "center", justifyContent: "center", padding: 8, gap: 6 },
  storyAvatar: { width: 38, height: 38, borderRadius: 19, alignItems: "center", justifyContent: "center" },
  storyAvatarText: { color: "#fff", fontWeight: "700", fontSize: 13 },
  storyName: { fontSize: 12, fontWeight: "600" },
  tabsRow: { flexDirection: "row", borderWidth: 1, borderRadius: 12, overflow: "hidden" },
  tabBtn: { flex: 1, paddingVertical: 12, alignItems: "center" },
  postHeader: { flexDirection: "row", alignItems: "center", gap: 10, marginBottom: 10 },
  avatar: { width: 38, height: 38, borderRadius: 19, alignItems: "center", justifyContent: "center" },
  avatarText: { color: "#fff", fontWeight: "700" },
  author: { fontSize: 15, fontWeight: "700" },
  bodyText: { fontSize: 14, lineHeight: 20, marginBottom: 12 },
  actionsRow: { flexDirection: "row", justifyContent: "space-around", borderTopWidth: 1, paddingTop: 10 },
  actionBtn: { flexDirection: "row", alignItems: "center", gap: 6, paddingVertical: 4 },
  commentBox: { borderWidth: 1, borderRadius: 8, padding: 8 },
  commentInputRow: { flexDirection: "row", gap: 8 },
  commentInput: { flex: 1, borderWidth: 1, borderRadius: 8, paddingHorizontal: 10, paddingVertical: 8, fontSize: 13 },
  sendBtn: { borderRadius: 8, paddingHorizontal: 14, justifyContent: "center" },
});

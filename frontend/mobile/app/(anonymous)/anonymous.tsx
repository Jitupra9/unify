import React, { useState } from "react";
import {
  View,
  Text,
  TextInput,
  Pressable,
  ScrollView,
  StyleSheet,
  useColorScheme,
} from "react-native";
import { useRouter } from "expo-router";
import { Colors } from "@/theme/colors";
import { api } from "@/lib/api";

export default function AnonymousScreen() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const router = useRouter();

  const [anonId] = useState(`anon-${Math.random().toString(36).slice(2, 8)}`);
  const [roomCode, setRoomCode] = useState<string | null>(null);
  const [joinCode, setJoinCode] = useState("");
  const [messages, setMessages] = useState<any[]>([]);
  const [text, setText] = useState("");

  const loadMessages = async (code: string) => {
    const { data } = await api.get(`/anonymous/rooms/${code}/messages`);
    setMessages(data || []);
  };

  const handleRandomMatch = async () => {
    try {
      const { data } = await api.post(`/anonymous/match?anon_user_id=${anonId}`);
      setRoomCode(data.room_code);
      await loadMessages(data.room_code);
    } catch {}
  };

  const handleJoinRoom = async () => {
    if (!joinCode.trim()) return;
    try {
      const { data } = await api.post("/anonymous/rooms/join", { room_code: joinCode.trim() });
      setRoomCode(data.room_code);
      setJoinCode("");
      await loadMessages(data.room_code);
    } catch {}
  };

  const handleSend = async () => {
    if (!text.trim() || !roomCode) return;
    try {
      const { data } = await api.post(`/anonymous/rooms/${roomCode}/messages`, {
        room_code: roomCode,
        anon_user_id: anonId,
        anon_name: "You",
        content: text.trim(),
        msg_type: "text",
      });
      setMessages((prev) => [...prev, data]);
      setText("");
    } catch {}
  };

  return (
    <View style={[styles.container, { backgroundColor: theme.background }]}>
      <View style={[styles.header, { backgroundColor: theme.boxBg, borderBottomColor: theme.border }]}>
        <Text style={[styles.title, { color: theme.foreground }]}>Anonymous Mode</Text>
        <Pressable onPress={() => router.replace("/(app)")}>
          <Text style={{ color: theme.buttonBg, fontWeight: "700" }}>Return</Text>
        </Pressable>
      </View>

      <View style={styles.controls}>
        <Pressable onPress={handleRandomMatch} style={[styles.btn, { backgroundColor: theme.buttonBg }]}>
          <Text style={styles.btnText}>Random Match</Text>
        </Pressable>
        <View style={styles.joinRow}>
          <TextInput
            value={joinCode}
            onChangeText={setJoinCode}
            placeholder="Room code..."
            placeholderTextColor={theme.mutedText}
            style={[styles.input, { color: theme.foreground, borderColor: theme.border }]}
          />
          <Pressable onPress={handleJoinRoom} style={[styles.btn, { backgroundColor: theme.primaryActiveBg }]}>
            <Text style={styles.btnText}>Join</Text>
          </Pressable>
        </View>
        {roomCode ? (
          <Text style={{ color: theme.mutedText, fontSize: 12 }}>Active Room: {roomCode}</Text>
        ) : null}
      </View>

      <ScrollView style={styles.chatList} contentContainerStyle={{ gap: 8, padding: 14 }}>
        {messages.map((m) => (
          <View
            key={m.id}
            style={[
              styles.msgBubble,
              {
                backgroundColor: m.userId === anonId ? theme.buttonBg : theme.boxBg,
                borderColor: theme.border,
                alignSelf: m.userId === anonId ? "flex-end" : "flex-start",
              },
            ]}
          >
            <Text style={{ color: m.userId === anonId ? "#fff" : theme.foreground, fontSize: 14 }}>
              {m.content}
            </Text>
          </View>
        ))}
      </ScrollView>

      {roomCode ? (
        <View style={[styles.composer, { borderTopColor: theme.border, backgroundColor: theme.boxBg }]}>
          <TextInput
            value={text}
            onChangeText={setText}
            placeholder="Type anonymously..."
            placeholderTextColor={theme.mutedText}
            style={[styles.input, { flex: 1, color: theme.foreground, borderColor: theme.border }]}
          />
          <Pressable onPress={handleSend} style={[styles.btn, { backgroundColor: theme.buttonBg }]}>
            <Text style={styles.btnText}>Send</Text>
          </Pressable>
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1 },
  header: { flexDirection: "row", justifyContent: "space-between", alignItems: "center", paddingTop: 48, paddingBottom: 14, paddingHorizontal: 16, borderBottomWidth: 1 },
  title: { fontSize: 18, fontWeight: "700" },
  controls: { padding: 14, gap: 10 },
  joinRow: { flexDirection: "row", gap: 8 },
  input: { borderWidth: 1, borderRadius: 10, paddingHorizontal: 12, paddingVertical: 10, fontSize: 14, flex: 1 },
  btn: { paddingHorizontal: 16, paddingVertical: 11, borderRadius: 10, alignItems: "center", justifyContent: "center" },
  btnText: { color: "#fff", fontWeight: "700", fontSize: 14 },
  chatList: { flex: 1 },
  msgBubble: { padding: 10, borderRadius: 12, borderWidth: 1, maxWidth: "80%" },
  composer: { flexDirection: "row", gap: 8, padding: 12, borderTopWidth: 1 },
});

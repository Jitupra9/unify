import React, { useEffect, useRef } from "react";
import { Animated, View, Text, StyleSheet, useColorScheme } from "react-native";
import { Ionicons } from "@expo/vector-icons";
import { Colors } from "@/theme/colors";

export function MobileSkeletonList({ count = 3 }: { count?: number }) {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const opacity = useRef(new Animated.Value(0.45)).current;

  useEffect(() => {
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(opacity, { toValue: 0.9, duration: 650, useNativeDriver: true }),
        Animated.timing(opacity, { toValue: 0.45, duration: 650, useNativeDriver: true }),
      ]),
    );
    loop.start();
    return () => loop.stop();
  }, [opacity]);

  return (
    <View style={{ gap: 12 }}>
      {Array.from({ length: count }).map((_, idx) => (
        <Animated.View
          key={idx}
          style={[
            styles.card,
            { backgroundColor: theme.boxBg, borderColor: theme.border, opacity },
          ]}
        >
          <View style={styles.row}>
            <View style={[styles.avatar, { backgroundColor: theme.border }]} />
            <View style={{ flex: 1, gap: 6 }}>
              <View style={[styles.lineShort, { backgroundColor: theme.border }]} />
              <View style={[styles.lineTiny, { backgroundColor: theme.border }]} />
            </View>
          </View>
          <View style={[styles.lineFull, { backgroundColor: theme.border }]} />
          <View style={[styles.lineMed, { backgroundColor: theme.border }]} />
        </Animated.View>
      ))}
    </View>
  );
}

export function MobileEmptyState({
  title = "No content yet",
  subtitle = "Nothing to show here right now.",
  icon = "document-text-outline",
}: {
  title?: string;
  subtitle?: string;
  icon?: keyof typeof Ionicons.glyphMap;
}) {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];

  return (
    <View style={[styles.emptyCard, { backgroundColor: theme.boxBg, borderColor: theme.border }]}>
      <View style={[styles.iconWrap, { backgroundColor: theme.border }]}>
        <Ionicons name={icon} size={26} color={theme.mutedText} />
      </View>
      <Text style={[styles.emptyTitle, { color: theme.foreground }]}>{title}</Text>
      <Text style={[styles.emptySub, { color: theme.mutedText }]}>{subtitle}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  card: { borderWidth: 1, borderRadius: 14, padding: 15, gap: 10 },
  row: { flexDirection: "row", alignItems: "center", gap: 10 },
  avatar: { width: 38, height: 38, borderRadius: 19 },
  lineShort: { height: 12, width: "50%", borderRadius: 6 },
  lineTiny: { height: 10, width: "30%", borderRadius: 5 },
  lineFull: { height: 12, width: "100%", borderRadius: 6 },
  lineMed: { height: 12, width: "72%", borderRadius: 6 },
  emptyCard: { borderWidth: 1, borderRadius: 14, padding: 28, alignItems: "center", gap: 8 },
  iconWrap: { width: 52, height: 52, borderRadius: 26, alignItems: "center", justifyContent: "center", marginBottom: 4 },
  emptyTitle: { fontSize: 16, fontWeight: "700", textAlign: "center" },
  emptySub: { fontSize: 13, textAlign: "center", lineHeight: 19 },
});

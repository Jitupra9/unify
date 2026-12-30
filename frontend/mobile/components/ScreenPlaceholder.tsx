import React from "react";
import { View, Text, StyleSheet, useColorScheme, ScrollView } from "react-native";
import { Colors } from "@/theme/colors";
import { useResponsive } from "@/hooks/useResponsive";

type Props = {
  title: string;
  subtitle: string;
};

export function ScreenPlaceholder({ title, subtitle }: Props) {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();

  return (
    <ScrollView
      style={[styles.container, { backgroundColor: theme.background }]}
      contentContainerStyle={[
        styles.content,
        isTablet && styles.tabletContent,
      ]}
    >
      <View
        style={[
          styles.card,
          {
            backgroundColor: theme.boxBg,
            borderColor: theme.border,
          },
        ]}
      >
        <Text style={[styles.title, { color: theme.foreground }]}>{title}</Text>
        <Text style={[styles.subtitle, { color: theme.mutedText }]}>
          {subtitle}
        </Text>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
  },
  content: {
    padding: 16,
  },
  tabletContent: {
    padding: 24,
    maxWidth: 960,
    width: "100%",
    alignSelf: "center",
  },
  card: {
    borderWidth: 1,
    borderRadius: 12,
    padding: 20,
  },
  title: {
    fontSize: 22,
    fontWeight: "700",
    marginBottom: 6,
  },
  subtitle: {
    fontSize: 14,
    lineHeight: 20,
  },
});

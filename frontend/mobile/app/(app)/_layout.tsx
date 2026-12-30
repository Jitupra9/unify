import React from "react";
import { View, Text, Pressable, StyleSheet, useColorScheme } from "react-native";
import { Tabs, Slot, usePathname, useRouter } from "expo-router";
import { Ionicons } from "@expo/vector-icons";
import { Colors } from "@/theme/colors";
import { useResponsive } from "@/hooks/useResponsive";

const NAV_ITEMS = [
  { name: "index", href: "/", label: "Home", icon: "home-outline" },
  { name: "articles", href: "/articles", label: "Articles", icon: "newspaper-outline" },
  { name: "opinion", href: "/opinion", label: "Opinion", icon: "chatbubble-ellipses-outline" },
  { name: "saved", href: "/saved", label: "Saved", icon: "bookmark-outline" },
  { name: "history", href: "/history", label: "History", icon: "time-outline" },
  { name: "profile", href: "/profile", label: "Profile", icon: "person-outline" },
] as const;

export default function AppLayout() {
  const scheme = useColorScheme() === "dark" ? "dark" : "light";
  const theme = Colors[scheme];
  const { isTablet } = useResponsive();
  const pathname = usePathname();
  const router = useRouter();

  if (isTablet) {
    return (
      <View style={[styles.tabletShell, { backgroundColor: theme.background }]}>
        <View
          style={[
            styles.sidebar,
            { backgroundColor: theme.boxBg, borderRightColor: theme.border },
          ]}
        >
          <Text style={[styles.brand, { color: theme.foreground }]}>Unify</Text>
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.href;
            return (
              <Pressable
                key={item.name}
                onPress={() => router.push(item.href)}
                style={[
                  styles.navItem,
                  active && { backgroundColor: theme.primaryActiveBg },
                ]}
              >
                <Ionicons
                  name={item.icon}
                  size={20}
                  color={active ? "#ffffff" : theme.mutedText}
                />
                <Text
                  style={[
                    styles.navLabel,
                    { color: active ? "#ffffff" : theme.foreground },
                  ]}
                >
                  {item.label}
                </Text>
              </Pressable>
            );
          })}
        </View>
        <View style={styles.mainContent}>
          <Slot />
        </View>
      </View>
    );
  }

  return (
    <Tabs
      screenOptions={{
        headerStyle: { backgroundColor: theme.boxBg },
        headerTintColor: theme.foreground,
        tabBarStyle: {
          backgroundColor: theme.boxBg,
          borderTopColor: theme.border,
        },
        tabBarActiveTintColor: theme.buttonBg,
        tabBarInactiveTintColor: theme.mutedText,
      }}
    >
      {NAV_ITEMS.map((item) => (
        <Tabs.Screen
          key={item.name}
          name={item.name}
          options={{
            title: item.label,
            tabBarIcon: ({ color, size }) => (
              <Ionicons name={item.icon} size={size} color={color as any} />
            ),
          }}
        />
      ))}
    </Tabs>
  );
}

const styles = StyleSheet.create({
  tabletShell: {
    flex: 1,
    flexDirection: "row",
  },
  sidebar: {
    width: 240,
    borderRightWidth: 1,
    paddingTop: 48,
    paddingHorizontal: 14,
    gap: 6,
  },
  brand: {
    fontSize: 22,
    fontWeight: "800",
    marginBottom: 16,
    paddingHorizontal: 10,
  },
  navItem: {
    flexDirection: "row",
    alignItems: "center",
    gap: 12,
    paddingVertical: 10,
    paddingHorizontal: 12,
    borderRadius: 10,
  },
  navLabel: {
    fontSize: 15,
    fontWeight: "600",
  },
  mainContent: {
    flex: 1,
  },
});

"use client";
import { useEffect, useState } from "react";
import LeftContent from "@/components/Home/LeftContent";
import RightContent from "@/components/Home/RightContent";
import CenterContent from "@/components/Home/CenterContent";
import { api, getAccessToken } from "@/lib/api";

function Home() {
  const [activeTab, setActiveTab] = useState("posts");
  const [commentVisible, setCommentVisible] = useState<number | null>(null);
  const [commentText, setCommentText] = useState("");
  const [activeView, setActiveView] = useState("home");
  const [selectedFriend, setSelectedFriend] = useState<any>(null);
  const [messageText, setMessageText] = useState("");

  const [friendRequests, setFriendRequests] = useState<any[]>([]);
  const [stories, setStories] = useState<any[]>([]);
  const [activeFriends, setActiveFriends] = useState<any[]>([]);
  const [suggestedFriends, setSuggestedFriends] = useState<any[]>([]);
  const [suggestedGroups, setSuggestedGroups] = useState<any[]>([]);
  const [upcomingEvents, setUpcomingEvents] = useState<any[]>([]);
  const [recentActivities, setRecentActivities] = useState<any[]>([]);
  const [posts, setPosts] = useState<any[]>([]);
  const [loadingPosts, setLoadingPosts] = useState(true);
  const [messages, setMessages] = useState<any[]>([]);

  const loadFeed = async (tab = activeTab) => {
    setLoadingPosts(true);
    try {
      const { data } = await api.get(`/posts?tab=${tab}`);
      setPosts(data || []);
    } catch {
      setPosts([]);
    } finally {
      setLoadingPosts(false);
    }
  };

  useEffect(() => {
    loadFeed(activeTab);
  }, [activeTab]);

  useEffect(() => {
    api.get("/posts/stories").then((r) => setStories(r.data || [])).catch(() => {});
    api.get("/community/groups").then((r) => setSuggestedGroups(r.data || [])).catch(() => {});
    api.get("/community/events").then((r) => setUpcomingEvents(r.data || [])).catch(() => {});
    api.get("/users/suggestions").then((r) => {
      const people = r.data || [];
      setActiveFriends(people.slice(0, 5));
      setSuggestedFriends(people.slice(0, 4));
    }).catch(() => {});

    if (getAccessToken()) {
      api.get("/users/friend-requests").then((r) => setFriendRequests(r.data || [])).catch(() => {});
      api.get("/notifications").then((r) => {
        const mapped = (r.data || []).slice(0, 4).map((n: any) => ({
          user: n.user || "User",
          action: n.content,
          time: n.time,
          avatar: n.avatar || "U",
        }));
        setRecentActivities(mapped);
      }).catch(() => {});
    }
  }, []);

  const handleCreatePost = async (payload: { content: string; media_type?: string }) => {
    try {
      const { data } = await api.post("/posts", payload);
      setPosts((prev) => [data, ...prev]);
    } catch (err) {
      console.error("Failed to create post:", err);
    }
  };

  const toggleLike = async (postId: number) => {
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
      setPosts((prev) =>
        prev.map((p) => (p.id === postId ? { ...p, shares: data.shares } : p))
      );
    } catch {}
  };

  const toggleComment = (postId: number) => {
    setCommentVisible(commentVisible === postId ? null : postId);
  };

  const handleCommentSubmit = async (postId: number) => {
    if (!commentText.trim()) return;
    try {
      const { data } = await api.post("/comments", {
        target_type: "post",
        target_id: postId,
        content: commentText,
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
      setCommentText("");
    } catch {}
  };

  const handleMessageClick = async (friend: any) => {
    setSelectedFriend(friend);
    setActiveView("messages");
    try {
      const { data } = await api.get(`/messages/${friend.id}`);
      setMessages(data || []);
    } catch {
      setMessages([]);
    }
  };

  const handleBackToHome = () => {
    setActiveView("home");
    setSelectedFriend(null);
  };

  const handleSendMessage = async () => {
    if (!messageText.trim() || !selectedFriend) return;
    try {
      const { data } = await api.post("/messages", {
        receiver_id: selectedFriend.id,
        content: messageText,
      });
      setMessages((prev) => [...prev, data]);
      setMessageText("");
    } catch {}
  };

  const handleAcceptRequest = async (id: number) => {
    try {
      await api.post(`/users/friend-requests/${id}/accept`);
      setFriendRequests((prev) => prev.filter((req) => req.id !== id));
    } catch {}
  };

  const handleRejectRequest = async (id: number) => {
    try {
      await api.post(`/users/friend-requests/${id}/reject`);
      setFriendRequests((prev) => prev.filter((req) => req.id !== id));
    } catch {}
  };

  return (
    <div className=" overflow-hidden" style={{ willChange: "transform" }}>
      <div className=" text-gray-900 dark:text-gray-100">
        <main className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-7 xl:col-span-6 xl:col-start-4 order-1">
            <CenterContent
              activeView={activeView}
              stories={stories}
              activeTab={activeTab}
              setActiveTab={setActiveTab}
              posts={posts}
              loadingPosts={loadingPosts}
              commentVisible={commentVisible}
              commentText={commentText}
              setCommentText={setCommentText}
              handleCommentSubmit={handleCommentSubmit}
              handleBackToHome={handleBackToHome}
              selectedFriend={selectedFriend}
              messages={messages}
              setMessageText={setMessageText}
              handleSendMessage={handleSendMessage}
              messageText={messageText}
              toggleLike={toggleLike}
              toggleComment={toggleComment}
              handleShare={handleShare}
              onCreatePost={handleCreatePost}
            />
          </div>

          <div className="lg:col-span-5 xl:contents order-2 hidel_slide_roler lg:h-[calc(100vh-80px)]  overflow-y-auto xl:h-max">
            <div className="xl:col-span-3 xl:order-first mb-3">
              <LeftContent
                activeFriends={activeFriends}
                suggestedFriends={suggestedFriends}
                friendRequests={friendRequests}
                handleMessageClick={handleMessageClick}
                handleAcceptRequest={handleAcceptRequest}
                handleRejectRequest={handleRejectRequest}
              />
            </div>

            <div className="xl:col-span-3 xl:order-last">
              <RightContent
                suggestedGroups={suggestedGroups}
                upcomingEvents={upcomingEvents}
                recentActivities={recentActivities}
              />
            </div>
          </div>
        </main>
      </div>
    </div>
  );
}

export default Home;

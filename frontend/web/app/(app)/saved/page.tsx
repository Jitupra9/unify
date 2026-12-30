"use client";
import { useEffect, useState } from "react";
import Content from "@/components/save/SaveContent";
import Headers from "@/components/save/Saveheaders";
import RecentActivity from "@/components/save/RecentActivity";
import SavedType from "@/components/save/SavedType";
import { WebEmptyState, WebSkeletonList } from "@/components/shared/StateViews";
import { api, getAccessToken } from "@/lib/api";

function Saved() {
  const [activeTab, setActiveTab] = useState("article");
  const [savedItems, setSavedItems] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const loadSaved = async (tab = activeTab) => {
    if (!getAccessToken()) {
      setSavedItems([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    try {
      const { data } = await api.get(`/saved?type=${tab}`);
      setSavedItems(data || []);
    } catch {
      setSavedItems([]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSaved(activeTab);
  }, [activeTab]);

  const toggleSaveItem = async (index: any) => {
    const item = savedItems[index];
    if (!item?.target_id) return;
    try {
      await api.post("/saved/toggle", {
        target_type: item.target_type || activeTab,
        target_id: item.target_id,
      });
      setSavedItems((prev) => prev.filter((_, idx) => idx !== index));
    } catch {}
  };

  return (
    <div className=" mb-16" style={{ willChange: "transform" }}>
      <Headers />
      <div className="content mt-10 sm:mt-20 text-gray-600 dark:text-gray-200">
        <SavedType activeTab={activeTab} setActiveTab={setActiveTab} />
        <div className="flex flex-col gap-y-4 w-full sm:flex-row justify-between *:bg-white *:dark:bg-gray-900 *:bg-opacity-90 *:p-5 *:rounded-lg *:shadow-sm">
          <div className="w-full sm:w-[68%]">
            {loading ? (
              <WebSkeletonList count={3} />
            ) : savedItems.length === 0 ? (
              <WebEmptyState
                title={`No saved ${activeTab}s`}
                description="Items you bookmark will appear here."
              />
            ) : (
              <Content
                toggleSaveItem={toggleSaveItem}
                activeTab={activeTab}
                savedItems={savedItems}
              />
            )}
          </div>
          <RecentActivity />
        </div>
      </div>
    </div>
  );
}

export default Saved;

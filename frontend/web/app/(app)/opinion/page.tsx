"use client";
import React, { useEffect, useState } from "react";
import LeftContainer from "@/components/opinion/lefftContainer";
import RightContainer from "@/components/opinion/RightContainer";
import CenterContent from "@/components/opinion/CenterContent";
import NewOpinionForm from "@/components/opinion/NewOpinionForm";
import { api } from "@/lib/api";
import {
  Sparkles,
  Grid as LayoutGrid,
  Users,
  Award,
  Zap,
  BarChart2,
  User,
  Heart,
} from "lucide-react";

function OpinionHub() {
  const [activeFilter, setActiveFilter] = useState("trending");
  const [searchTerm, setSearchTerm] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [viewMode, setViewMode] = useState("comfortable"); // 'compact', 'comfortable', 'detailed'
  const [activeCategory, setActiveCategory] = useState("all");
  const [selectedOpinion, setSelectedOpinion] = useState(null);

  const [opinions, setOpinions] = useState<any[]>([]);
  const [loadingOpinions, setLoadingOpinions] = useState(true);
  const [trendingTags, setTrendingTags] = useState<any[]>([]);
  const [suggestedPeople, setSuggestedPeople] = useState<any[]>([]);

  useEffect(() => {
    setLoadingOpinions(true);
    const params = new URLSearchParams();
    params.set("tab", activeFilter);
    if (activeCategory !== "all") params.set("category", activeCategory);
    if (searchTerm) params.set("search", searchTerm);
    api
      .get(`/opinions?${params.toString()}`)
      .then((r) => setOpinions(r.data || []))
      .catch(() => setOpinions([]))
      .finally(() => setLoadingOpinions(false));
  }, [activeFilter, activeCategory, searchTerm]);

  useEffect(() => {
    api.get("/opinions/trending-tags").then((r) => setTrendingTags(r.data || [])).catch(() => {});
    api.get("/users/suggestions?limit=3").then((r) => {
      setSuggestedPeople((r.data || []).map((u: any) => ({
        id: String(u.id),
        name: u.name,
        bio: u.role,
        followers: `${u.followers}`,
      })));
    }).catch(() => {});
  }, []);

  const categories = [
    { id: "all", name: "All Topics", icon: <LayoutGrid size={16} /> },
    { id: "tech", name: "Technology", icon: <Zap size={16} /> },
    { id: "social", name: "Social", icon: <Sparkles size={16} /> },
    { id: "business", name: "Business", icon: <BarChart2 size={16} /> },
    { id: "politics", name: "Politics", icon: <Users size={16} /> },
    { id: "health", name: "Health", icon: <Heart size={16} /> },
  ];

  const filteredOpinions = opinions
    .filter(
      (opinion) =>
        activeCategory === "all" ||
        opinion.category === activeCategory ||
        (activeCategory !== "all" &&
          opinion.tags.some(
            (tag) => tag.toLowerCase() === activeCategory.toLowerCase(),
          )),
    )
    .filter((opinion) => {
      if (!searchTerm) return true;

      const searchLower = searchTerm.toLowerCase();
      const inTitle = opinion.content.title.toLowerCase().includes(searchLower);
      const inBody = opinion.content.body.toLowerCase().includes(searchLower);
      const inTags = opinion.tags.some((tag) =>
        tag.toLowerCase().includes(searchLower),
      );
      const inAuthor = opinion.author.name.toLowerCase().includes(searchLower);

      return inTitle || inBody || inTags || inAuthor;
    })
    .sort((a, b) => {
      switch (activeFilter) {
        case "trending":
          const scoreA =
            a.stats.likes + a.stats.comments * 2 + a.stats.shares * 3;
          const scoreB =
            b.stats.likes + b.stats.comments * 2 + b.stats.shares * 3;
          return scoreB - scoreA;

        case "recent":
          return (
            new Date(b.timestamp).getTime() - new Date(a.timestamp).getTime()
          );

        case "controversial":
          const ratioA =
            a.stats.likes > 0 ? a.stats.dislikes / a.stats.likes : 0;
          const ratioB =
            b.stats.likes > 0 ? b.stats.dislikes / b.stats.likes : 0;
          return ratioB - ratioA;

        case "following":
          return 0;

        case "top":
          return b.stats.views - a.stats.views;

        default:
          return 0;
      }
    })
    .map((opinion) => {
      if (!searchTerm) return opinion;

      const regex = new RegExp(`(${searchTerm})`, "gi");
      const highlightedBody = opinion.content.body.replace(
        regex,
        '<span class="bg-yellow-200 dark:bg-yellow-800">$1</span>',
      );

      return {
        ...opinion,
        content: {
          ...opinion.content,
          highlightedBody,
        },
      };
    });

  const getBadge = (badge: any) => {
    switch (badge) {
      case "expert":
        return (
          <span className="bg-yellow-100 text-yellow-800 text-xs px-2 py-0.5 rounded flex items-center gap-1">
            <Award size={12} /> Expert
          </span>
        );
      case "verified":
        return (
          <span className="bg-blue-100 text-blue-800 text-xs px-2 py-0.5 rounded flex items-center gap-1">
            <User size={12} /> Verified
          </span>
        );
      default:
        return null;
    }
  };

  return (
    <div
      className="xl:max-w-7xl flex justify-center items-center   text-gray-900 dark:text-gray-100"
      style={{ willChange: "transform" }}
    >
      <div className="">
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-6 xl:col-span-6 xl:col-start-4 order-1  lg:h-[calc(100vh-80px)] overflow-y-auto hidel_slide_roler">
            <CenterContent
              setShowForm={setShowForm}
              setActiveFilter={setActiveFilter}
              setSearchTerm={setSearchTerm}
              searchTerm={searchTerm}
              viewMode={viewMode}
              setViewMode={setViewMode}
              filteredOpinions={filteredOpinions}
              loading={loadingOpinions}
              setSelectedOpinion={setSelectedOpinion}
              activeFilter={activeFilter}
              getBadge={getBadge}
            />
          </div>

          <div className="lg:col-span-6 xl:contents order-2 hidel_slide_roler lg:h-[calc(100vh-80px)] overflow-y-auto xl:h-max">
            <div className="xl:col-span-3 xl:order-first mb-3  xl:h-[calc(100vh-80px)] overflow-y-auto hidel_slide_roler">
              <LeftContainer
                categories={categories}
                activeCategory={activeCategory}
                setActiveCategory={setActiveCategory}
              />
            </div>

            <div className="xl:col-span-3 xl:order-last  xl:h-[calc(100vh-80px)] overflow-y-auto hidel_slide_roler">
              <RightContainer
                trendingTags={trendingTags}
                suggestedPeople={suggestedPeople}
              />
            </div>
          </div>
        </div>
        {showForm && (
          <NewOpinionForm
            setShowForm={setShowForm}
            categories={categories}
            onCreated={(newOp: any) => setOpinions((prev) => [newOp, ...prev])}
          />
        )}
      </div>
    </div>
  );
}

export default OpinionHub;

import React from "react";
import { Inbox } from "lucide-react";

export function WebSkeletonList({
  count = 3,
  variant = "card",
}: {
  count?: number;
  variant?: "card" | "grid";
}) {
  if (variant === "grid") {
    return (
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
        {Array.from({ length: count }).map((_, idx) => (
          <div
            key={idx}
            className="rounded-xl bg-white dark:bg-gray-800 border border-gray-100 dark:border-gray-700 overflow-hidden animate-pulse"
          >
            <div className="h-44 bg-gray-200 dark:bg-gray-700" />
            <div className="p-4 space-y-3">
              <div className="h-3 w-24 bg-gray-200 dark:bg-gray-700 rounded" />
              <div className="h-4 w-5/6 bg-gray-200 dark:bg-gray-700 rounded" />
              <div className="h-3 w-full bg-gray-200 dark:bg-gray-700 rounded" />
              <div className="h-3 w-2/3 bg-gray-200 dark:bg-gray-700 rounded" />
            </div>
          </div>
        ))}
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="rounded-xl bg-white dark:bg-gray-900 border border-gray-100 dark:border-gray-800 p-4 space-y-3 animate-pulse"
        >
          <div className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-full bg-gray-200 dark:bg-gray-800" />
            <div className="space-y-2 flex-1">
              <div className="h-3.5 w-36 bg-gray-200 dark:bg-gray-800 rounded" />
              <div className="h-3 w-24 bg-gray-200 dark:bg-gray-800 rounded" />
            </div>
          </div>
          <div className="h-3.5 w-full bg-gray-200 dark:bg-gray-800 rounded" />
          <div className="h-3.5 w-4/5 bg-gray-200 dark:bg-gray-800 rounded" />
        </div>
      ))}
    </div>
  );
}

export function WebEmptyState({
  title = "No content yet",
  description = "There is nothing to display here right now.",
}: {
  title?: string;
  description?: string;
}) {
  return (
    <div className="rounded-xl bg-white dark:bg-gray-900 border border-gray-200 dark:border-gray-800 p-10 text-center flex flex-col items-center justify-center">
      <div className="w-12 h-12 rounded-full bg-gray-100 dark:bg-gray-800 flex items-center justify-center mb-3">
        <Inbox className="w-6 h-6 text-gray-400 dark:text-gray-500" />
      </div>
      <h3 className="text-base font-semibold text-gray-800 dark:text-gray-100">
        {title}
      </h3>
      <p className="text-sm text-gray-500 dark:text-gray-400 mt-1 max-w-sm">
        {description}
      </p>
    </div>
  );
}

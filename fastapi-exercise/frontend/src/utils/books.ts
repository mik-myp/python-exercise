import type { BookStatus } from "@/types/api";

export const bookStatuses: { value: BookStatus; label: string; description: string }[] = [
  { value: "want", label: "想读", description: "留给下一次心动" },
  { value: "reading", label: "在读", description: "正在翻开的故事" },
  { value: "finished", label: "已读", description: "每一页都算数" },
];

export const statusLabel = (status: BookStatus) =>
  bookStatuses.find((item) => item.value === status)?.label ?? status;
export const isBookStatus = (value: string | null): value is BookStatus =>
  bookStatuses.some((item) => item.value === value);

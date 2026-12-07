import { Badge } from "@/components/ui/badge";
import { statusLabels, type Status } from "@/shared/api/types";
import { cn } from "@/lib/utils";

const readingStatusStyles: Record<Status, string> = {
  want: "border-transparent bg-slate-soft text-muted-foreground",
  reading: "border-transparent bg-pine-soft text-primary",
  finished: "border-transparent bg-brass-soft text-brass",
};

export function ReadingStatusBadge({ status, className }: { status: Status; className?: string }) {
  return (
    <Badge variant="outline" className={cn(readingStatusStyles[status], className)}>
      {statusLabels[status]}
    </Badge>
  );
}

export function CallStatusBadge({ status }: { status: "ok" | "error" }) {
  return (
    <Badge
      variant="outline"
      className={
        status === "ok"
          ? "border-transparent bg-pine-soft text-primary"
          : "border-transparent bg-danger-soft text-destructive"
      }
    >
      {status === "ok" ? "成功" : "失败"}
    </Badge>
  );
}

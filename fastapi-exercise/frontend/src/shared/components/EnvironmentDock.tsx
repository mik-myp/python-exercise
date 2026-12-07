import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { MoonIcon, SunIcon } from "lucide-react";
import { Button } from "@/components/ui/button";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import { createClient } from "@/shared/api/client";
import { scopeKey } from "@/shared/api/http";
import type { Source, Version } from "@/shared/api/types";
import { useCurrentScope, useSessionStore } from "@/shared/stores/session";
import { useThemeStore } from "@/shared/stores/theme";

export function EnvironmentDock({ tone = "sidebar" }: { tone?: "sidebar" | "folio" }) {
  const scope = useCurrentScope();
  const changeVersion = useSessionStore((s) => s.changeVersion);
  const changeSource = useSessionStore((s) => s.changeSource);
  const themeMode = useThemeStore((s) => s.mode);
  const toggleTheme = useThemeStore((s) => s.toggle);
  const navigate = useNavigate();

  const health = useQuery({
    queryKey: ["health", scopeKey(scope)],
    queryFn: ({ signal }) => createClient(scope).health(signal),
    retry: false,
    refetchOnWindowFocus: false,
  });

  const statusText = health.isPending ? "检查中" : health.isError ? "未连接" : "已连接";
  const isFolio = tone === "folio";

  const statusDotClass = health.isPending
    ? "bg-brass animate-pulse"
    : health.isError
      ? "bg-destructive"
      : isFolio
        ? "bg-emerald-300"
        : "bg-primary";

  const envHint =
    scope.source === "mock"
      ? "本地 Mock 演示，刷新页面即清空"
      : scope.version === "v1"
        ? "连接 v1 真实接口，重启服务数据清空"
        : "连接 v2 真实接口，失败不回退 Mock";

  return (
    <div
      className={cn(
        "flex flex-col gap-3 rounded-lg border p-3 text-xs",
        isFolio
          ? "border-folio-border bg-black/15 text-folio-foreground"
          : "border-sidebar-border bg-background/70 text-foreground",
      )}
    >
      <div className="flex items-center justify-between gap-2">
        <Tooltip>
          <TooltipTrigger
            render={
              <span className="inline-flex cursor-default items-center gap-1.5 font-medium" />
            }
          >
            <span className={cn("size-2 rounded-full", statusDotClass)} aria-hidden="true" />
            <span>{statusText}</span>
          </TooltipTrigger>
          <TooltipContent>
            {health.isError
              ? "服务不可连接"
              : health.isPending
                ? "正在检查服务"
                : "健康检查正常，不代表所有接口可用"}
          </TooltipContent>
        </Tooltip>

        <Button
          variant="ghost"
          size="icon-xs"
          onClick={toggleTheme}
          aria-label="切换明暗主题"
          title={themeMode === "dark" ? "切换到浅色书斋" : "切换到夜间书灯"}
          className={cn(
            isFolio && "text-folio-muted hover:bg-white/10 hover:text-folio-foreground",
          )}
        >
          {themeMode === "dark" ? <SunIcon /> : <MoonIcon />}
        </Button>
      </div>

      <div className="flex flex-col gap-2">
        <ToggleGroup
          aria-label="选择版本"
          variant="outline"
          size="sm"
          spacing={0}
          className="w-full"
          value={[scope.version]}
          onValueChange={(next) => {
            const chosen = next[0] as Version | undefined;
            if (chosen && chosen !== scope.version) {
              navigate("/");
              changeVersion(chosen);
            }
          }}
        >
          <ToggleGroupItem
            value="v1"
            className={cn(
              "h-7 flex-1 text-xs",
              isFolio
                ? "border-folio-border text-folio-muted hover:bg-white/10 hover:text-folio-foreground aria-pressed:bg-white/15 aria-pressed:text-folio-foreground"
                : "text-muted-foreground aria-pressed:bg-sidebar-accent aria-pressed:font-medium aria-pressed:text-sidebar-accent-foreground",
            )}
          >
            v1 内存版
          </ToggleGroupItem>
          <ToggleGroupItem
            value="v2"
            className={cn(
              "h-7 flex-1 text-xs",
              isFolio
                ? "border-folio-border text-folio-muted hover:bg-white/10 hover:text-folio-foreground aria-pressed:bg-white/15 aria-pressed:text-folio-foreground"
                : "text-muted-foreground aria-pressed:bg-sidebar-accent aria-pressed:font-medium aria-pressed:text-sidebar-accent-foreground",
            )}
          >
            v2 数据库版
          </ToggleGroupItem>
        </ToggleGroup>

        <ToggleGroup
          aria-label="选择数据来源"
          variant="outline"
          size="sm"
          spacing={0}
          className="w-full"
          value={[scope.source]}
          onValueChange={(next) => {
            const chosen = next[0] as Source | undefined;
            if (chosen && chosen !== scope.source) {
              navigate("/");
              changeSource(chosen);
            }
          }}
        >
          <ToggleGroupItem
            value="mock"
            className={cn(
              "h-7 flex-1 text-xs",
              isFolio
                ? "border-folio-border text-folio-muted hover:bg-white/10 hover:text-folio-foreground aria-pressed:bg-white/15 aria-pressed:text-folio-foreground"
                : "text-muted-foreground aria-pressed:bg-sidebar-accent aria-pressed:font-medium aria-pressed:text-sidebar-accent-foreground",
            )}
          >
            Mock 演示
          </ToggleGroupItem>
          <ToggleGroupItem
            value="real"
            className={cn(
              "h-7 flex-1 text-xs",
              isFolio
                ? "border-folio-border text-folio-muted hover:bg-white/10 hover:text-folio-foreground aria-pressed:bg-white/15 aria-pressed:text-folio-foreground"
                : "text-muted-foreground aria-pressed:bg-sidebar-accent aria-pressed:font-medium aria-pressed:text-sidebar-accent-foreground",
            )}
          >
            真实接口
          </ToggleGroupItem>
        </ToggleGroup>
      </div>

      <p
        className={cn(
          "text-[11px] leading-relaxed",
          isFolio ? "text-folio-muted" : "text-muted-foreground",
        )}
      >
        {envHint}
      </p>
    </div>
  );
}

import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangleIcon, RefreshCwIcon, ScrollTextIcon } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { createClient } from "@/shared/api/client";
import { errorMessage, scopeKey } from "@/shared/api/http";
import { CallStatusBadge } from "@/shared/components/StatusBadge";
import { useCurrentScope, useCurrentToken } from "@/shared/stores/session";

export function LlmLogsPage({ userId }: { userId: string }) {
  const scope = useCurrentScope();
  const token = useCurrentToken();

  const key = scopeKey(scope);
  const client = useMemo(() => createClient(scope, token), [scope, token]);

  const logsQuery = useQuery({
    queryKey: ["data", key, token, userId, "llm-logs"],
    queryFn: ({ signal }) => client.llmLogs(signal),
  });

  const logs = logsQuery.data ?? [];

  const summary = useMemo(() => {
    const okCount = logs.filter((item) => item.status === "ok").length;
    const errorCount = logs.length - okCount;
    const totalPrompt = logs.reduce((acc, item) => acc + (item.prompt_tokens ?? 0), 0);
    const totalCompletion = logs.reduce((acc, item) => acc + (item.completion_tokens ?? 0), 0);
    const avgLatency = logs.length
      ? Math.round(logs.reduce((acc, item) => acc + item.latency_ms, 0) / logs.length)
      : 0;
    return { okCount, errorCount, totalPrompt, totalCompletion, avgLatency };
  }, [logs]);

  return (
    <div className="flex w-full flex-col gap-6">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-5">
        <div className="flex flex-col gap-1">
          <p className="text-xs text-muted-foreground">
            只增不改的 LLM 外部调用流水，删会话不丢账单
          </p>
          <h1 className="font-serif text-3xl font-semibold tracking-tight text-foreground">
            调用账本
          </h1>
        </div>

        <Button
          variant="outline"
          size="sm"
          disabled={logsQuery.isFetching}
          onClick={() => void logsQuery.refetch()}
        >
          <RefreshCwIcon
            data-icon="inline-start"
            className={logsQuery.isFetching ? "animate-spin" : undefined}
          />
          刷新账本
        </Button>
      </header>

      {/* 细线四分数字账头（替代孤立 KPI 卡片） */}
      <dl className="grid grid-cols-2 divide-y divide-border overflow-hidden rounded-xl border border-border bg-card sm:divide-y-0 lg:grid-cols-4 lg:divide-x">
        <div className="flex flex-col gap-1 px-5 py-4">
          <dt className="text-xs text-muted-foreground">调用总计</dt>
          <dd className="flex items-baseline gap-2">
            <span className="font-mono text-2xl font-semibold text-foreground tabular-nums">
              {logs.length}
            </span>
            <span className="text-xs text-muted-foreground">
              成功 {summary.okCount} / 失败 {summary.errorCount}
            </span>
          </dd>
        </div>

        <div className="flex flex-col gap-1 border-l border-border px-5 py-4 lg:border-l-0">
          <dt className="text-xs text-muted-foreground">累计输入 Token</dt>
          <dd className="font-mono text-2xl font-semibold text-foreground tabular-nums">
            {summary.totalPrompt.toLocaleString()}
          </dd>
        </div>

        <div className="flex flex-col gap-1 border-t border-border px-5 py-4 lg:border-t-0">
          <dt className="text-xs text-muted-foreground">累计输出 Token</dt>
          <dd className="font-mono text-2xl font-semibold text-foreground tabular-nums">
            {summary.totalCompletion.toLocaleString()}
          </dd>
        </div>

        <div className="flex flex-col gap-1 border-t border-l border-border px-5 py-4 lg:border-t-0 lg:border-l-0">
          <dt className="text-xs text-muted-foreground">平均耗时</dt>
          <dd className="flex items-baseline gap-1">
            <span className="font-mono text-2xl font-semibold text-foreground tabular-nums">
              {summary.avgLatency}
            </span>
            <span className="text-xs text-muted-foreground">ms</span>
          </dd>
        </div>
      </dl>

      {logsQuery.isPending ? (
        <div className="flex flex-col gap-3 rounded-xl border border-border bg-card p-4">
          {Array.from({ length: 4 }).map((_, idx) => (
            <Skeleton key={idx} className="h-9 w-full" />
          ))}
        </div>
      ) : logsQuery.isError ? (
        <Empty className="border border-border bg-card py-14">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <AlertTriangleIcon />
            </EmptyMedia>
            <EmptyTitle>调用账本加载失败</EmptyTitle>
            <EmptyDescription>{errorMessage(logsQuery.error)}</EmptyDescription>
          </EmptyHeader>
          <EmptyContent>
            <Button variant="outline" onClick={() => void logsQuery.refetch()}>
              重试
            </Button>
          </EmptyContent>
        </Empty>
      ) : logs.length ? (
        <div className="overflow-hidden rounded-xl border border-border bg-card">
          <div className="overflow-x-auto">
            <Table>
              <TableHeader>
                <TableRow className="bg-muted/35 hover:bg-muted/35">
                  <TableHead>状态</TableHead>
                  <TableHead>请求 / 实际模型</TableHead>
                  <TableHead className="text-right">输入 / 输出 Token</TableHead>
                  <TableHead className="text-right">耗时</TableHead>
                  <TableHead>停止原因 / 异常</TableHead>
                  <TableHead className="text-right">时间</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {logs.map((log) => (
                  <TableRow key={log.log_id}>
                    <TableCell>
                      <CallStatusBadge status={log.status} />
                    </TableCell>
                    <TableCell>
                      <div className="flex flex-col gap-0.5 font-mono text-xs">
                        <span className="text-foreground">{log.req_model}</span>
                        {log.res_model && log.res_model !== log.req_model && (
                          <span className="text-muted-foreground">→ {log.res_model}</span>
                        )}
                      </div>
                    </TableCell>
                    <TableCell className="text-right font-mono text-xs tabular-nums">
                      {log.prompt_tokens ?? "—"} / {log.completion_tokens ?? "—"}
                    </TableCell>
                    <TableCell className="text-right font-mono text-xs tabular-nums">
                      {log.latency_ms} ms
                    </TableCell>
                    <TableCell className="max-w-64">
                      {log.error_message ? (
                        <span
                          className="block truncate text-xs text-destructive"
                          title={log.error_message}
                        >
                          {log.error_message}
                        </span>
                      ) : log.finish_reason ? (
                        <Badge variant="outline" className="font-mono text-xs">
                          {log.finish_reason}
                        </Badge>
                      ) : (
                        <span className="text-xs text-muted-foreground">—</span>
                      )}
                    </TableCell>
                    <TableCell className="text-right font-mono text-xs text-muted-foreground tabular-nums">
                      {new Date(log.created_at).toLocaleString("zh-CN")}
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </div>
      ) : (
        <Empty className="border border-border bg-card py-16">
          <EmptyHeader>
            <EmptyMedia variant="icon">
              <ScrollTextIcon />
            </EmptyMedia>
            <EmptyTitle>还没有模型调用记录</EmptyTitle>
            <EmptyDescription>
              前往「AI 阅读助手」发送一轮对话，这里就会自动记录模型、Token 消耗与耗时。
            </EmptyDescription>
          </EmptyHeader>
        </Empty>
      )}
    </div>
  );
}

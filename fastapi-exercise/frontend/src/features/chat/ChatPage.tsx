import { useEffect, useMemo, useRef, useState, type FormEvent } from "react";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate, useParams } from "react-router-dom";
import {
  AlertCircleIcon,
  BotIcon,
  MessageSquarePlusIcon,
  MessageSquareTextIcon,
  SendIcon,
  SquareIcon,
} from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { toast } from "@/components/ui/toast";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { cn } from "@/lib/utils";
import { createClient } from "@/shared/api/client";
import { errorMessage, scopeKey } from "@/shared/api/http";
import { useCurrentScope, useCurrentToken, useSessionStore } from "@/shared/stores/session";

type DeliveryMode = "stream" | "sync";

/**
 * 书斋无框伴读台：直接建立在统一 fetch/SSE 客户端之上，验证多轮落库与实时吐字。
 * 后续进入 Stage 2 Step 7（Tool Calling）与 Stage 3～4（RAG 引用、审批流）时，
 * 可按需在同接口层之上接入 assistant-ui（Base UI 变体）与 ExternalStoreRuntime。
 */
export function ChatPage({ userId }: { userId: string }) {
  const scope = useCurrentScope();
  const token = useCurrentToken();
  const epoch = useSessionStore((s) => s.epoch);
  const isCurrent = useSessionStore((s) => s.isCurrent);
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const { sessionId } = useParams();

  const [newTitle, setNewTitle] = useState("");
  const [creatingSession, setCreatingSession] = useState(false);
  const [mode, setMode] = useState<DeliveryMode>("stream");
  const [draft, setDraft] = useState("");
  const [sending, setSending] = useState(false);
  const [pendingUserText, setPendingUserText] = useState<string | null>(null);
  const [streamingReply, setStreamingReply] = useState("");
  const [streamError, setStreamError] = useState<string | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  const key = scopeKey(scope);
  const dataKey = useMemo(() => ["data", key, token, userId] as const, [key, token, userId]);
  const client = useMemo(() => createClient(scope, token), [scope, token]);

  const sessionsQuery = useQuery({
    queryKey: [...dataKey, "chat-sessions"],
    queryFn: ({ signal }) => client.chatSessions(signal),
  });

  const sessions = sessionsQuery.data ?? [];
  const activeSessionId = sessionId ?? sessions[0]?.session_id;
  const activeSession = sessions.find((s) => s.session_id === activeSessionId);

  const messagesQuery = useQuery({
    queryKey: [...dataKey, "chat-messages", activeSessionId],
    queryFn: ({ signal }) => client.chatMessages(activeSessionId!, signal),
    enabled: Boolean(activeSessionId),
  });

  const messages = messagesQuery.data ?? [];

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages.length, pendingUserText, streamingReply]);

  useEffect(() => {
    return () => {
      abortRef.current?.abort();
    };
  }, [activeSessionId, epoch]);

  async function handleCreateSession(event?: FormEvent) {
    event?.preventDefault();
    setCreatingSession(true);
    try {
      const created = await client.createChatSession(newTitle.trim() || undefined);
      await queryClient.invalidateQueries({ queryKey: [...dataKey, "chat-sessions"] });
      if (isCurrent(epoch)) {
        setNewTitle("");
        setStreamError(null);
        navigate(`/chat/${created.session_id}`);
      }
    } catch (error) {
      if (isCurrent(epoch)) toast.add({ title: errorMessage(error), type: "error" });
    } finally {
      if (isCurrent(epoch)) setCreatingSession(false);
    }
  }

  function handleStop() {
    abortRef.current?.abort();
    abortRef.current = null;
    setSending(false);
    setPendingUserText(null);
    setStreamingReply("");
    toast.add({ title: "已中断本次流式生成", type: "info" });
  }

  async function handleSend(event: FormEvent) {
    event.preventDefault();
    const content = draft.trim();
    if (!content || sending) return;

    setStreamError(null);
    setSending(true);
    setDraft("");

    let targetSessionId = activeSessionId;
    try {
      if (!targetSessionId) {
        const created = await client.createChatSession(content.slice(0, 24));
        targetSessionId = created.session_id;
        await queryClient.invalidateQueries({ queryKey: [...dataKey, "chat-sessions"] });
        if (isCurrent(epoch)) navigate(`/chat/${created.session_id}`);
      }

      setPendingUserText(content);
      setStreamingReply("");
      const controller = new AbortController();
      abortRef.current = controller;

      if (mode === "sync") {
        await client.sendChatMessage(targetSessionId, content, controller.signal);
      } else {
        let receivedError: string | null = null;
        await client.streamChatMessage(
          targetSessionId,
          content,
          (evt) => {
            if (!isCurrent(epoch)) return;
            if (evt.type === "delta") {
              setStreamingReply((prev) => prev + evt.content);
            } else if (evt.type === "error") {
              receivedError = evt.detail;
              setStreamError(evt.detail);
              toast.add({ title: evt.detail, type: "error" });
            }
          },
          controller.signal,
        );
        if (receivedError) {
          await queryClient.invalidateQueries({ queryKey: [...dataKey, "llm-logs"] });
          return;
        }
      }

      await Promise.all([
        queryClient.invalidateQueries({ queryKey: [...dataKey, "chat-messages", targetSessionId] }),
        queryClient.invalidateQueries({ queryKey: [...dataKey, "chat-sessions"] }),
        queryClient.invalidateQueries({ queryKey: [...dataKey, "llm-logs"] }),
      ]);
    } catch (error) {
      if (isCurrent(epoch)) {
        const msg = errorMessage(error);
        setStreamError(msg);
        toast.add({ title: msg, type: "error" });
        await queryClient.invalidateQueries({ queryKey: [...dataKey, "llm-logs"] });
      }
    } finally {
      abortRef.current = null;
      if (isCurrent(epoch)) {
        setSending(false);
        setPendingUserText(null);
        setStreamingReply("");
      }
    }
  }

  return (
    <div className="flex w-full flex-1 flex-col gap-5">
      <header className="flex flex-wrap items-end justify-between gap-4 border-b border-border pb-4">
        <div className="flex flex-col gap-1">
          <p className="text-xs text-muted-foreground">多轮上下文落库 · 实时 SSE 吐字 · 自动入账</p>
          <h1 className="font-serif text-3xl font-semibold tracking-tight text-foreground">
            AI 阅读助手
          </h1>
        </div>
      </header>

      <div className="grid min-h-[560px] flex-1 grid-cols-1 overflow-hidden rounded-xl border border-border bg-card lg:grid-cols-[260px_1fr] xl:grid-cols-[288px_1fr]">
        {/* 左栏：会话记录列表 */}
        <section
          aria-label="历史会话列表"
          className="flex flex-col border-b border-border bg-sidebar/35 lg:border-r lg:border-b-0"
        >
          <form
            onSubmit={handleCreateSession}
            className="flex items-center gap-2 border-b border-border p-3"
          >
            <Input
              aria-label="新会话标题"
              placeholder="可选：新会话标题"
              value={newTitle}
              maxLength={200}
              onChange={(event) => setNewTitle(event.target.value)}
              className="h-8 bg-card text-xs"
            />
            <Button type="submit" size="icon-sm" aria-label="新建会话" disabled={creatingSession}>
              {creatingSession ? <Spinner /> : <MessageSquarePlusIcon />}
            </Button>
          </form>

          <ScrollArea className="max-h-44 flex-1 lg:max-h-none">
            <div className="flex flex-col divide-y divide-border/60">
              {sessionsQuery.isPending ? (
                <div className="flex items-center justify-center py-8 text-xs text-muted-foreground">
                  <Spinner />
                </div>
              ) : sessions.length ? (
                sessions.map((session) => {
                  const isActive = session.session_id === activeSessionId;
                  return (
                    <Button
                      key={session.session_id}
                      type="button"
                      variant="ghost"
                      onClick={() => {
                        if (!sending) {
                          setStreamError(null);
                          navigate(`/chat/${session.session_id}`);
                        }
                      }}
                      className={cn(
                        "relative flex h-auto w-full flex-col items-stretch gap-0.5 rounded-none px-4 py-3 text-left font-normal whitespace-normal",
                        isActive ? "bg-pine-soft/75 hover:bg-pine-soft/85" : "hover:bg-muted/50",
                      )}
                    >
                      {isActive && (
                        <span
                          aria-hidden="true"
                          className="absolute inset-y-2 left-0 w-0.5 rounded-r-full bg-primary"
                        />
                      )}
                      <span className="truncate text-sm font-medium text-foreground">
                        {session.title}
                      </span>
                      <span className="font-mono text-[11px] text-muted-foreground tabular-nums">
                        {new Date(session.updated_at).toLocaleString("zh-CN")}
                      </span>
                    </Button>
                  );
                })
              ) : (
                <p className="px-4 py-8 text-center text-xs text-muted-foreground">
                  尚无会话记录，直接发问或点击右上角新建。
                </p>
              )}
            </div>
          </ScrollArea>
        </section>

        {/* 右栏：书页式对话流与悬浮输入舱 */}
        <section aria-label="对话画布" className="flex min-h-[480px] flex-col bg-card">
          <div className="flex items-center justify-between border-b border-border px-5 py-3">
            <div className="flex min-w-0 items-center gap-2">
              <MessageSquareTextIcon className="size-4 shrink-0 text-primary" aria-hidden="true" />
              <span className="truncate font-serif text-base font-medium text-foreground">
                {activeSession ? activeSession.title : "新对话"}
              </span>
            </div>
            <span className="font-mono text-xs text-muted-foreground tabular-nums">
              {messages.length} 条记录
            </span>
          </div>

          <ScrollArea className="flex-1 px-6 py-6 lg:px-8">
            <div className="flex w-full flex-col gap-6">
              {messagesQuery.isPending && activeSessionId ? (
                <div className="flex items-center justify-center py-12 text-sm text-muted-foreground">
                  <Spinner />
                </div>
              ) : messages.length === 0 && !pendingUserText ? (
                <Empty className="py-16">
                  <EmptyHeader>
                    <EmptyMedia variant="icon">
                      <BotIcon />
                    </EmptyMedia>
                    <EmptyTitle>书斋伴读已就绪</EmptyTitle>
                    <EmptyDescription>
                      可以围绕正在读的书提出问题，所有问答按会话序号落库并自动记录 Token 账单。
                    </EmptyDescription>
                  </EmptyHeader>
                  {!activeSessionId && (
                    <EmptyContent>
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => void handleCreateSession()}
                      >
                        <MessageSquarePlusIcon data-icon="inline-start" />
                        新建空白会话
                      </Button>
                    </EmptyContent>
                  )}
                </Empty>
              ) : (
                <>
                  {messages.map((msg) => {
                    const isUser = msg.role === "user";
                    if (isUser) {
                      return (
                        <div key={msg.message_id} className="flex justify-end">
                          <div className="flex max-w-[82%] flex-col items-end gap-1">
                            <div className="rounded-2xl rounded-tr-sm bg-primary px-4 py-2.5 text-sm leading-relaxed text-primary-foreground">
                              <p className="whitespace-pre-wrap">{msg.content}</p>
                            </div>
                            <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
                              #{msg.seq}
                            </span>
                          </div>
                        </div>
                      );
                    }

                    return (
                      <div key={msg.message_id} className="flex items-start gap-3.5">
                        <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full bg-pine-soft text-primary">
                          <BotIcon className="size-3.5" aria-hidden="true" />
                        </div>
                        <div className="flex min-w-0 flex-1 flex-col gap-1.5 border-b border-border/60 pb-5">
                          <p className="whitespace-pre-wrap text-[15px] leading-7 text-foreground/95">
                            {msg.content}
                          </p>
                          <span className="font-mono text-[10px] text-muted-foreground tabular-nums">
                            #{msg.seq}
                          </span>
                        </div>
                      </div>
                    );
                  })}

                  {pendingUserText && (
                    <div className="flex justify-end">
                      <div className="max-w-[82%] rounded-2xl rounded-tr-sm bg-primary px-4 py-2.5 text-sm leading-relaxed text-primary-foreground">
                        <p className="whitespace-pre-wrap">{pendingUserText}</p>
                      </div>
                    </div>
                  )}

                  {sending && (
                    <div className="flex items-start gap-3.5">
                      <div className="mt-0.5 flex size-7 shrink-0 items-center justify-center rounded-full bg-pine-soft text-primary">
                        <BotIcon className="size-3.5" aria-hidden="true" />
                      </div>
                      <div className="min-w-0 flex-1">
                        {streamingReply ? (
                          <p className="whitespace-pre-wrap text-[15px] leading-7 text-foreground/95">
                            {streamingReply}
                            <span
                              className="ml-0.5 inline-block h-4 w-1.5 animate-pulse bg-primary align-middle"
                              aria-hidden="true"
                            />
                          </p>
                        ) : (
                          <span className="inline-flex items-center gap-2 py-1 text-xs text-muted-foreground">
                            <Spinner />
                            {mode === "stream" ? "等待首字流式返回..." : "等待模型生成完整回复..."}
                          </span>
                        )}
                      </div>
                    </div>
                  )}
                </>
              )}
              <div ref={bottomRef} />
            </div>
          </ScrollArea>

          {streamError && (
            <div className="px-6 pb-2 lg:px-8">
              <Alert variant="destructive" className="py-2">
                <AlertCircleIcon />
                <AlertDescription className="text-xs">{streamError}</AlertDescription>
              </Alert>
            </div>
          )}

          <div className="border-t border-border bg-background/60 p-3 sm:px-6 sm:py-4 lg:px-8">
            <form
              onSubmit={handleSend}
              className="flex w-full flex-col gap-2.5 rounded-xl border border-border bg-card p-3 focus-within:border-primary/50"
            >
              <Textarea
                aria-label="输入对话内容"
                rows={2}
                value={draft}
                disabled={sending}
                placeholder="输入阅读问题，按 Ctrl/⌘ + Enter 发送..."
                className="min-h-[48px] resize-none border-0 bg-transparent p-0 text-sm shadow-none focus-visible:ring-0"
                onChange={(event) => setDraft(event.target.value)}
                onKeyDown={(event) => {
                  if ((event.metaKey || event.ctrlKey) && event.key === "Enter") {
                    event.preventDefault();
                    void handleSend(event);
                  }
                }}
              />

              <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border/70 pt-2">
                <ToggleGroup
                  aria-label="选择聊天传输模式"
                  variant="outline"
                  size="sm"
                  spacing={0}
                  value={[mode]}
                  onValueChange={(next) => {
                    const chosen = next[0] as DeliveryMode | undefined;
                    if (chosen && !sending) setMode(chosen);
                  }}
                >
                  <ToggleGroupItem value="stream" className="h-7 px-2.5 text-xs">
                    SSE 流式
                  </ToggleGroupItem>
                  <ToggleGroupItem value="sync" className="h-7 px-2.5 text-xs">
                    同步落库
                  </ToggleGroupItem>
                </ToggleGroup>

                {sending && mode === "stream" ? (
                  <Button type="button" variant="destructive" size="sm" onClick={handleStop}>
                    <SquareIcon data-icon="inline-start" />
                    停止
                  </Button>
                ) : (
                  <Button type="submit" size="sm" disabled={sending || !draft.trim()}>
                    {sending ? (
                      <Spinner data-icon="inline-start" />
                    ) : (
                      <SendIcon data-icon="inline-start" />
                    )}
                    发送
                  </Button>
                )}
              </div>
            </form>
          </div>
        </section>
      </div>
    </div>
  );
}

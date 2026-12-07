import { useState } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { useForm } from "react-hook-form";
import { z } from "zod";
import {
  AlertCircleIcon,
  BookOpenIcon,
  LockIcon,
  SparklesIcon,
  UserIcon,
  XIcon,
} from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Field, FieldError, FieldGroup, FieldLabel, FieldSeparator } from "@/components/ui/field";
import { InputGroup, InputGroupAddon, InputGroupInput } from "@/components/ui/input-group";
import { Spinner } from "@/components/ui/spinner";
import { toast } from "@/components/ui/toast";
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group";
import { createClient } from "@/shared/api/client";
import { errorMessage, extractFieldErrors } from "@/shared/api/http";
import type { EntryCreate } from "@/shared/api/types";
import { EnvironmentDock } from "@/shared/components/EnvironmentDock";
import { useCurrentScope, useSessionStore } from "@/shared/stores/session";

const authSchema = z.object({
  username: z
    .string()
    .refine((v) => [...v.trim()].length >= 1, "请输入用户名")
    .refine((v) => [...v.trim()].length <= 50, "用户名最多 50 个字符"),
  password: z
    .string()
    .refine((v) => [...v].length >= 8, "密码长度为 8～128 个字符")
    .refine((v) => [...v].length <= 128, "密码长度为 8～128 个字符"),
});

type AuthValues = z.infer<typeof authSchema>;

const SAMPLES: EntryCreate[] = [
  { title: "也许你该找个人聊聊", author: "洛莉·戈特利布", status: "reading" },
  { title: "小王子", author: "安托万·德·圣埃克苏佩里", status: "finished" },
  { title: "把时间当作朋友", author: "李笑来", status: "want" },
  { title: "人类简史", author: "尤瓦尔·赫拉利", status: "want" },
];

export function AuthPage() {
  const scope = useCurrentScope();
  const epoch = useSessionStore((s) => s.epoch);
  const login = useSessionStore((s) => s.login);
  const isCurrent = useSessionStore((s) => s.isCurrent);
  const notice = useSessionStore((s) => s.notice);
  const dismissNotice = useSessionStore((s) => s.dismissNotice);

  const [mode, setMode] = useState<"login" | "register">("login");
  const [busy, setBusy] = useState(false);

  const {
    register: registerField,
    handleSubmit,
    setValue,
    setError,
    formState: { errors },
  } = useForm<AuthValues>({
    resolver: zodResolver(authSchema),
    defaultValues: { username: "", password: "" },
  });

  const client = createClient(scope);

  async function onSubmit(values: AuthValues) {
    setBusy(true);
    try {
      if (mode === "register") {
        await client.register(values);
        if (isCurrent(epoch)) {
          toast.add({ title: "注册成功，请登录", type: "success" });
          setMode("login");
          setValue("password", "");
        }
      } else {
        const result = await client.login(values);
        if (isCurrent(epoch)) {
          login(result.access_token);
        }
      }
    } catch (error) {
      if (!isCurrent(epoch)) return;
      const fieldErrors = extractFieldErrors(error);
      if (fieldErrors.username) setError("username", { message: fieldErrors.username });
      if (fieldErrors.password) setError("password", { message: fieldErrors.password });
      toast.add({ title: errorMessage(error), type: "error" });
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }

  async function seedDemo() {
    setBusy(true);
    const credentials = {
      username: `reader-${crypto.randomUUID().slice(0, 8)}`,
      password: crypto.randomUUID(),
    };
    try {
      await client.register(credentials);
      const result = await client.login(credentials);
      const demoClient = createClient(scope, result.access_token);
      for (const entry of SAMPLES) {
        await demoClient.createEntry(entry);
      }
      if (scope.version === "v2") {
        const tag = await demoClient.createTag("生活与思考");
        const page = await demoClient.entries({ limit: 20 });
        if (!Array.isArray(page) && page.items[0]) {
          await demoClient.attachTag(page.items[0].entry_id, tag.tag_id);
          await demoClient.createNote({
            title: "关于倾听与自我觉察的摘录",
            entry_id: page.items[0].entry_id,
            content:
              "我们常常在讲述他人的故事时，才第一次真正听见自己的情绪。\n\n阅读这本书最大的收获，是学会在情绪涌上来时先停顿三秒，把事实和评判分开看。",
          });
        }
      }
      if (isCurrent(epoch)) login(result.access_token);
    } catch (error) {
      if (isCurrent(epoch)) toast.add({ title: errorMessage(error), type: "error" });
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }

  return (
    <div className="grid min-h-screen grid-cols-1 bg-background text-foreground lg:grid-cols-[440px_1fr]">
      {/* 左侧：深松墨绿藏书扉页 */}
      <aside className="flex flex-col justify-between gap-10 bg-folio px-6 py-8 text-folio-foreground sm:px-10 sm:py-12">
        <div className="flex flex-col gap-10">
          <div className="flex items-center gap-3">
            <div className="flex size-9 items-center justify-center rounded-md border border-folio-border bg-white/5">
              <BookOpenIcon className="size-4" aria-hidden="true" />
            </div>
            <div className="flex flex-col">
              <span className="font-serif text-lg font-semibold tracking-tight">Memory 书架</span>
              <span className="text-xs text-folio-muted">个人藏书与阅读工作台</span>
            </div>
          </div>

          <section aria-labelledby="auth-intro-title" className="flex flex-col gap-4">
            <div className="h-px w-10 bg-brass/80" aria-hidden="true" />
            <h1
              id="auth-intro-title"
              className="font-serif text-3xl leading-snug font-semibold tracking-tight sm:text-4xl"
            >
              把读过的书、批注与对话收进一间安静书斋
            </h1>
            <p className="text-sm leading-7 text-folio-muted">
              以藏书目录整理阅读进度，在双栏手稿台写下长篇书摘，并通过 SSE
              实时流式伴读与调用账本追踪每一次思考。
            </p>
          </section>
        </div>

        <EnvironmentDock tone="folio" />
      </aside>

      {/* 右侧：留白充足的纸白登录画布 */}
      <main className="flex flex-col items-center justify-center px-6 py-10 sm:px-12">
        <div className="flex w-full max-w-sm flex-col gap-6">
          {notice && (
            <Alert variant="destructive" className="py-2.5">
              <AlertCircleIcon />
              <AlertDescription className="flex items-center justify-between gap-3">
                <span>{notice}</span>
                <Button
                  variant="ghost"
                  size="icon-xs"
                  onClick={dismissNotice}
                  aria-label="关闭提示"
                >
                  <XIcon />
                </Button>
              </AlertDescription>
            </Alert>
          )}

          <div className="flex flex-col gap-1.5">
            <h2 className="font-serif text-2xl font-semibold tracking-tight text-foreground">
              {mode === "login" ? "欢迎回到书斋" : "建立你的书斋档案"}
            </h2>
            <p className="text-sm text-muted-foreground">
              当前目标：{scope.version === "v1" ? "v1 内存版" : "v2 数据库版"}（
              {scope.source === "mock" ? "Mock 演示" : "真实接口"}），各象限账号彼此独立。
            </p>
          </div>

          <ToggleGroup
            aria-label="登录或注册"
            variant="outline"
            spacing={0}
            className="w-full"
            value={[mode]}
            onValueChange={(next) => {
              const chosen = next[0] as "login" | "register" | undefined;
              if (chosen) setMode(chosen);
            }}
          >
            <ToggleGroupItem value="login" className="h-9 flex-1">
              登录
            </ToggleGroupItem>
            <ToggleGroupItem value="register" className="h-9 flex-1">
              注册
            </ToggleGroupItem>
          </ToggleGroup>

          <form onSubmit={handleSubmit(onSubmit)} noValidate>
            <FieldGroup>
              <Field data-invalid={Boolean(errors.username) || undefined}>
                <FieldLabel htmlFor="auth-username">用户名</FieldLabel>
                <InputGroup className="h-10 bg-card">
                  <InputGroupAddon align="inline-start">
                    <UserIcon />
                  </InputGroupAddon>
                  <InputGroupInput
                    id="auth-username"
                    placeholder="输入用户名"
                    autoComplete="username"
                    aria-invalid={Boolean(errors.username) || undefined}
                    {...registerField("username")}
                  />
                </InputGroup>
                <FieldError errors={[errors.username]} />
              </Field>

              <Field data-invalid={Boolean(errors.password) || undefined}>
                <FieldLabel htmlFor="auth-password">密码</FieldLabel>
                <InputGroup className="h-10 bg-card">
                  <InputGroupAddon align="inline-start">
                    <LockIcon />
                  </InputGroupAddon>
                  <InputGroupInput
                    id="auth-password"
                    type="password"
                    placeholder="输入至少 8 位密码"
                    autoComplete={mode === "login" ? "current-password" : "new-password"}
                    aria-invalid={Boolean(errors.password) || undefined}
                    {...registerField("password")}
                  />
                </InputGroup>
                <FieldError errors={[errors.password]} />
              </Field>

              <Button type="submit" size="lg" className="h-10 w-full" disabled={busy}>
                {busy && <Spinner data-icon="inline-start" />}
                {mode === "login" ? "登录书架" : "创建账号"}
              </Button>
            </FieldGroup>
          </form>

          {scope.source === "mock" && (
            <div className="flex flex-col gap-3">
              <FieldSeparator>或</FieldSeparator>
              <Button
                variant="outline"
                size="lg"
                className="h-10 w-full bg-card"
                disabled={busy}
                onClick={seedDemo}
              >
                <SparklesIcon data-icon="inline-start" />
                体验示例书架
              </Button>
              <p className="text-center text-xs text-muted-foreground">
                示例账号和内容仅存于当前浏览器内存，刷新页面即清空。
              </p>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}

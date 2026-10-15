import { useEffect, useState } from "react";
import { Alert, Button, Form, Input, Spin } from "antd";
import { ArrowRight, BookMarked, Check, LockKeyhole, UserRound } from "lucide-react";
import { Navigate, useLocation } from "react-router";
import axios from "axios";
import Brand from "@/components/Brand";
import { registerUser } from "@/api/auth";
import { useAuth } from "@/context/auth";
import type { Credentials } from "@/types/api";
import request, { getErrorMessage } from "@/utils/request";

interface AuthValues extends Credentials {
  confirmPassword?: string;
}

export default function Login() {
  const [form] = Form.useForm<AuthValues>();
  const { user, loading, signIn, error: sessionError, retry, signOut } = useAuth();
  const location = useLocation();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [registered, setRegistered] = useState(false);
  const [health, setHealth] = useState<"loading" | "ready" | "offline">("loading");
  const registering = mode === "register";
  const from: unknown = location.state?.from;
  const destination =
    typeof from === "string" &&
    from.startsWith("/") &&
    !from.startsWith("//") &&
    !from.startsWith("/login")
      ? from
      : "/";

  useEffect(() => {
    const controller = new AbortController();
    request
      .get("/health", { signal: controller.signal })
      .then(() => setHealth("ready"))
      .catch((cause: unknown) => {
        if (!axios.isCancel(cause)) setHealth("offline");
      });
    return () => controller.abort();
  }, []);

  const switchMode = (next: "login" | "register") => {
    setMode(next);
    setError(null);
    setRegistered(false);
    form.resetFields();
  };

  const submit = async (values: AuthValues) => {
    setSubmitting(true);
    setError(null);
    const credentials = { username: values.username.trim(), password: values.password };
    try {
      if (registering) {
        await registerUser(credentials);
        setMode("login");
        form.resetFields();
        form.setFieldValue("username", credentials.username);
        setRegistered(true);
      } else {
        await signIn(credentials);
      }
    } catch (cause) {
      setError(getErrorMessage(cause));
    } finally {
      setSubmitting(false);
    }
  };

  if (loading)
    return (
      <div className="page-loading">
        <Spin size="large" />
        <p>正在打开你的书架…</p>
      </div>
    );
  if (user) return <Navigate to={destination} replace />;

  return (
    <div className="auth-page">
      <section className="auth-story" aria-label="一页阅读空间">
        <Brand />
        <div className="auth-story-copy">
          <span className="eyebrow">给阅读，留一个位置</span>
          <h1>
            从想读的一本，
            <br />
            到读过的每一本。
          </h1>
          <p>
            收好那些想读的故事，
            <br />
            也记住每一次翻开书的自己。
          </p>
        </div>
        <div className="illustrated-shelf" aria-hidden="true">
          <div className="shelf-book shelf-one">
            <span>山海之间</span>
            <small>想读</small>
          </div>
          <div className="shelf-book shelf-two">
            <BookMarked size={30} strokeWidth={1} />
            <span>日常的诗意</span>
            <small>在读</small>
          </div>
          <div className="shelf-book shelf-three">
            <span>慢慢，读懂生活</span>
            <small>已读</small>
          </div>
        </div>
        <p className="auth-story-footer">一本书，一段属于你的时间。</p>
      </section>
      <main className="auth-form-panel">
        <div className="auth-mobile-brand">
          <Brand />
        </div>
        <div className="auth-form-wrap">
          <span className="eyebrow">你的私人书架</span>
          <h2>{registering ? "让第一本书，有个归处" : "欢迎回到一页"}</h2>
          <p className="section-description">
            {registering ? "创建账号，开始整理你的阅读生活。" : "登录，接着读你的故事。"}
          </p>
          <div className="auth-tabs" role="group" aria-label="账号操作">
            <button
              type="button"
              className={!registering ? "active" : ""}
              aria-pressed={!registering}
              disabled={submitting}
              onClick={() => switchMode("login")}
            >
              登录
            </button>
            <button
              type="button"
              className={registering ? "active" : ""}
              aria-pressed={registering}
              disabled={submitting}
              onClick={() => switchMode("register")}
            >
              注册
            </button>
          </div>
          {registered && (
            <Alert
              type="success"
              title="注册成功，使用刚才的账号登录吧。"
              showIcon
              className="form-alert"
            />
          )}
          {error && <Alert type="error" title={error} showIcon className="form-alert" />}
          {sessionError && (
            <Alert
              type="warning"
              title={sessionError}
              className="form-alert"
              action={
                <>
                  <Button size="small" onClick={retry}>
                    重试
                  </Button>
                  <Button size="small" onClick={signOut}>
                    重新登录
                  </Button>
                </>
              }
            />
          )}
          <Form
            form={form}
            layout="vertical"
            onFinish={submit}
            requiredMark={false}
            disabled={submitting}
            onValuesChange={() => setError(null)}
          >
            <Form.Item
              label="用户名"
              name="username"
              rules={[
                { required: true, whitespace: true, message: "请输入用户名" },
                {
                  max: 50,
                  transform: (value: string) => value?.trim(),
                  message: "用户名不能超过 50 个字符",
                },
              ]}
            >
              <Input
                size="large"
                prefix={<UserRound size={17} />}
                placeholder="输入用户名"
                autoComplete="username"
                maxLength={50}
              />
            </Form.Item>
            <Form.Item
              label="密码"
              name="password"
              rules={[
                { required: true, message: "请输入密码" },
                ...(registering
                  ? [
                      { min: 8, message: "密码至少需要 8 个字符" },
                      { max: 128, message: "密码不能超过 128 个字符" },
                    ]
                  : []),
              ]}
              extra={registering ? "8–128 个字符，请妥善保存你的密码。" : undefined}
            >
              <Input.Password
                size="large"
                prefix={<LockKeyhole size={17} />}
                placeholder={registering ? "设置至少 8 位密码" : "输入密码"}
                autoComplete={registering ? "new-password" : "current-password"}
                maxLength={128}
              />
            </Form.Item>
            {registering && (
              <Form.Item
                label="确认密码"
                name="confirmPassword"
                dependencies={["password"]}
                rules={[
                  { required: true, message: "请再次输入密码" },
                  ({ getFieldValue }) => ({
                    validator: (_, value: string) =>
                      !value || value === getFieldValue("password")
                        ? Promise.resolve()
                        : Promise.reject(new Error("两次输入的密码不一致")),
                  }),
                ]}
              >
                <Input.Password
                  size="large"
                  prefix={<Check size={17} />}
                  placeholder="再次输入密码"
                  autoComplete="new-password"
                  maxLength={128}
                />
              </Form.Item>
            )}
            <Button
              type="primary"
              size="large"
              htmlType="submit"
              block
              loading={submitting}
              icon={<ArrowRight size={18} />}
              iconPlacement="end"
            >
              {registering ? "创建我的书架" : "进入我的书架"}
            </Button>
          </Form>
          <div className="auth-service">
            <span className={`service-dot ${health}`} />
            {health === "loading"
              ? "正在连接服务…"
              : health === "ready"
                ? "阅读空间已就绪"
                : "服务暂未连接，可在启动后端后尝试登录"}
          </div>
          <p className="auth-note">这是一个临时阅读空间，服务重启后账号与书单将清空。</p>
        </div>
        <span className="auth-bottom">一页 · 好好读书，慢慢生活</span>
      </main>
    </div>
  );
}

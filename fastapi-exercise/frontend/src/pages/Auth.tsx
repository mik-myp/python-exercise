import { useState } from "react";
import { App, Button, Card, Divider, Form, Input, Segmented, Space, Typography } from "antd";
import { LockOutlined, UserOutlined } from "@ant-design/icons";
import { createClient, errorMessage } from "../api/client";
import type { Credentials, EntryCreate } from "../api/types";
import { useSession } from "../session";

const samples: EntryCreate[] = [
  { title: "也许你该找个人聊聊", author: "洛莉·戈特利布", status: "reading" },
  { title: "小王子", author: "安托万·德·圣埃克苏佩里", status: "finished" },
  { title: "把时间当作朋友", author: "李笑来", status: "want" },
  { title: "人类简史", author: "尤瓦尔·赫拉利", status: "want" },
];
export function Auth() {
  const { scope, epoch, login, isCurrent } = useSession();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [busy, setBusy] = useState(false);
  const [form] = Form.useForm<Credentials>();
  const { message } = App.useApp();
  const client = createClient(scope);
  async function submit(values: Credentials) {
    setBusy(true);
    try {
      if (mode === "register") {
        await client.register(values);
        if (isCurrent(epoch)) {
          message.success("注册成功，请登录");
          setMode("login");
          form.setFieldValue("password", "");
        }
      } else {
        const result = await client.login(values);
        if (isCurrent(epoch)) login(result.access_token);
      }
    } catch (error) {
      if (isCurrent(epoch)) message.error(errorMessage(error));
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }
  async function demo() {
    setBusy(true);
    const credentials = {
      username: `reader-${crypto.randomUUID().slice(0, 8)}`,
      password: crypto.randomUUID(),
    };
    try {
      await client.register(credentials);
      const result = await client.login(credentials);
      const demoClient = createClient(scope, result.access_token);
      for (const entry of samples) await demoClient.createEntry(entry);
      if (scope.version === "v2") {
        const tag = await demoClient.createTag("生活与思考");
        const list = await demoClient.entries({ limit: 20 });
        if (!Array.isArray(list) && list.items[0])
          await demoClient.attachTag(list.items[0].entry_id, tag.tag_id);
      }
      if (isCurrent(epoch)) login(result.access_token);
    } catch (error) {
      if (isCurrent(epoch)) message.error(errorMessage(error));
    } finally {
      if (isCurrent(epoch)) setBusy(false);
    }
  }
  return (
    <main className="mx-auto flex w-full max-w-7xl flex-1 items-center justify-center px-4 py-10 sm:px-6 sm:py-16">
      <div className="grid w-full max-w-4xl items-start gap-8 md:grid-cols-2 md:items-center md:gap-16">
        <section aria-labelledby="auth-intro-title" className="min-w-0">
          <Typography.Title id="auth-intro-title" level={1}>
            把阅读记录在一起
          </Typography.Title>
          <Typography.Paragraph type="secondary">
            整理想读、在读和已读的书。数据库版还可以记录评分、阅读日期和个人标签。
          </Typography.Paragraph>
        </section>
        <Card>
          <Space orientation="vertical" size="middle" className="w-full">
            <div>
              <Typography.Title level={3}>
                {mode === "login" ? "欢迎回到书架" : "创建你的书架"}
              </Typography.Title>
              <Typography.Text type="secondary">
                {scope.version === "v1" ? "内存版" : "数据库版"} ·{" "}
                {scope.source === "mock" ? "Mock 演示" : "真实接口"}。各版本的账号相互独立。
              </Typography.Text>
            </div>
            <Segmented
              block
              aria-label="登录或注册"
              value={mode}
              onChange={(value) => setMode(value as "login" | "register")}
              options={[
                { label: "登录", value: "login" },
                { label: "注册", value: "register" },
              ]}
            />
            <Form form={form} layout="vertical" onFinish={submit} requiredMark={false}>
              <Form.Item
                label="用户名"
                name="username"
                rules={[
                  { required: true, whitespace: true, message: "请输入用户名" },
                  { max: 50, message: "用户名最多 50 个字符" },
                ]}
              >
                <Input
                  size="large"
                  prefix={<UserOutlined />}
                  placeholder="输入用户名"
                  autoComplete="username"
                />
              </Form.Item>
              <Form.Item
                label="密码"
                name="password"
                rules={[
                  { required: true, message: "请输入密码" },
                  { min: 8, max: 128, message: "密码长度为 8～128 个字符" },
                ]}
              >
                <Input.Password
                  size="large"
                  prefix={<LockOutlined />}
                  placeholder="输入至少 8 位密码"
                  autoComplete={mode === "login" ? "current-password" : "new-password"}
                />
              </Form.Item>
              <Button type="primary" htmlType="submit" size="large" block loading={busy}>
                {mode === "login" ? "登录书架" : "创建账号"}
              </Button>
            </Form>
            {scope.source === "mock" && (
              <>
                <Divider>或</Divider>
                <Button block size="large" disabled={busy} onClick={demo}>
                  体验示例书架
                </Button>
                <Typography.Text type="secondary">
                  示例账号和内容仅存于当前页面，刷新后清空。
                </Typography.Text>
              </>
            )}
          </Space>
        </Card>
      </div>
    </main>
  );
}

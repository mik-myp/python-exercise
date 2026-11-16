import { BookOutlined, LogoutOutlined } from "@ant-design/icons";
import { Alert, Badge, Button, Flex, Layout, Segmented, Tooltip, Typography, theme } from "antd";
import { useQuery } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import { createClient, scopeKey } from "../api/client";
import type { Source, Version } from "../api/types";
import { useSession } from "../session";

export function Chrome({ username }: { username?: string }) {
  const { scope, changeVersion, changeSource, token, logout } = useSession();
  const navigate = useNavigate();
  const { token: designToken } = theme.useToken();
  const health = useQuery({
    queryKey: ["health", scopeKey(scope)],
    queryFn: ({ signal }) => createClient(scope).health(signal),
    retry: false,
    refetchOnWindowFocus: false,
  });
  const status = health.isPending ? "processing" : health.isError ? "error" : "success";
  const statusText = health.isPending ? "检查中" : health.isError ? "未连接" : "已连接";

  return (
    <Layout.Header
      style={{ borderBottom: `1px solid ${designToken.colorBorderSecondary}` }}
      className="h-auto px-4 py-3 leading-normal sm:px-6"
    >
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4">
        <Flex align="center" gap="small">
          <BookOutlined aria-hidden="true" className="text-xl" />
          <div className="flex flex-col">
            <Typography.Text strong>Memory 书架</Typography.Text>
            <Typography.Text type="secondary">个人阅读记录</Typography.Text>
          </div>
        </Flex>
        <div className="flex flex-wrap items-center gap-x-5 gap-y-3">
          <Flex align="center" gap="small">
            <Typography.Text type="secondary">版本</Typography.Text>
            <Segmented
              aria-label="选择版本"
              value={scope.version}
              onChange={(value) => {
                if (value !== scope.version) {
                  navigate("/");
                  changeVersion(value as Version);
                }
              }}
              options={[
                { label: "v1 内存版", value: "v1" },
                { label: "v2 数据库版", value: "v2" },
              ]}
            />
          </Flex>
          <Flex align="center" gap="small">
            <Typography.Text type="secondary">数据来源</Typography.Text>
            <Segmented
              aria-label="选择数据来源"
              value={scope.source}
              onChange={(value) => {
                if (value !== scope.source) {
                  navigate("/");
                  changeSource(value as Source);
                }
              }}
              options={[
                { label: "Mock 演示", value: "mock" },
                { label: "真实接口", value: "real" },
              ]}
            />
          </Flex>
          <Tooltip
            title={
              health.isError
                ? "服务不可连接"
                : health.isPending
                  ? "正在检查服务"
                  : "健康检查正常，不代表所有接口可用"
            }
          >
            <span>
              <Badge status={status} text={statusText} />
            </span>
          </Tooltip>
          {token && (
            <Button
              type="text"
              icon={<LogoutOutlined />}
              onClick={logout}
              aria-label="退出当前账号"
            >
              <span className="inline-block max-w-28 truncate align-middle">
                {username || "退出"}
              </span>
            </Button>
          )}
        </div>
      </div>
    </Layout.Header>
  );
}

export function ScopeNotice() {
  const { scope } = useSession();
  const description =
    scope.source === "mock"
      ? "正在使用 Mock 演示数据，刷新页面后清空，不代表后端已完成。"
      : `正在连接 ${scope.version} 真实接口。连接失败时不会自动切换至演示数据。`;
  return (
    <div className="mx-auto w-full max-w-7xl px-4 pt-4 sm:px-6">
      <Alert
        type={scope.source === "mock" ? "info" : "warning"}
        showIcon
        title={`${description}${scope.version === "v1" ? " 内存版服务重启后账号和书架会清空。" : ""}`}
      />
    </div>
  );
}

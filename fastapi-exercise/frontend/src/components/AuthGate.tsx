import { Button, Result, Spin } from "antd";
import { Navigate, Outlet, useLocation } from "react-router";
import { useAuth } from "@/context/auth";
import BooksProvider from "@/providers/BooksProvider";

export default function AuthGate() {
  const { user, loading, error, retry, signOut } = useAuth();
  const location = useLocation();
  if (loading)
    return (
      <div className="page-loading">
        <Spin size="large" />
        <p>正在打开你的书架…</p>
      </div>
    );
  if (error)
    return (
      <div className="page-loading">
        <Result
          status="warning"
          title="暂时无法确认登录状态"
          subTitle={error}
          extra={[
            <Button key="retry" type="primary" onClick={retry}>
              重新连接
            </Button>,
            <Button key="login" onClick={signOut}>
              返回登录
            </Button>,
          ]}
        />
      </div>
    );
  if (!user)
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />;
  return (
    <BooksProvider>
      <Outlet />
    </BooksProvider>
  );
}

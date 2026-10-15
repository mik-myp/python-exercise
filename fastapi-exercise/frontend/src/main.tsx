import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import "./index.css";
import { StyleProvider } from "@ant-design/cssinjs";
import { App, ConfigProvider } from "antd";
import zhCN from "antd/locale/zh_CN";
import AuthProvider from "@/providers/AuthProvider";
import { RouterProvider } from "react-router/dom";
import router from "./router";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <StyleProvider layer>
      <ConfigProvider
        locale={zhCN}
        theme={{
          token: {
            colorPrimary: "#3564a4",
            colorText: "#20344b",
            colorBgLayout: "#f3f6fa",
            borderRadius: 9,
            fontFamily: '"PingFang SC", "Microsoft YaHei", system-ui, sans-serif',
            controlHeight: 38,
          },
        }}
      >
        <App>
          <AuthProvider>
            <RouterProvider router={router} />
          </AuthProvider>
        </App>
      </ConfigProvider>
    </StyleProvider>
  </StrictMode>,
);

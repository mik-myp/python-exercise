import React from "react";
import ReactDOM from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { ConfigProvider, App as AntApp } from "antd";
import zhCN from "antd/locale/zh_CN";
import { StyleProvider } from "@ant-design/cssinjs";
import axios from "axios";
import dayjs from "dayjs";
import "dayjs/locale/zh-cn";
import { SessionProvider } from "./session";
import { MemoryApp } from "./pages/MemoryApp";
import { appTheme } from "./theme";
import "./style.css";

dayjs.locale("zh-cn");

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: (count, error) =>
        !(axios.isAxiosError(error) && error.response && error.response.status < 500) && count < 1,
      staleTime: 10_000,
    },
    mutations: { retry: false },
  },
});
async function start() {
  const { worker } = await import("./mock/browser");
  await worker.start({ onUnhandledRequest: "bypass", quiet: true });
  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <StyleProvider layer>
        <ConfigProvider locale={zhCN} theme={appTheme}>
          <AntApp>
            <QueryClientProvider client={queryClient}>
              <BrowserRouter>
                <SessionProvider>
                  <MemoryApp />
                </SessionProvider>
              </BrowserRouter>
            </QueryClientProvider>
          </AntApp>
        </ConfigProvider>
      </StyleProvider>
    </React.StrictMode>,
  );
}
void start();

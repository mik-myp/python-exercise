import type { ThemeConfig } from "antd";

/** The component library owns visual tokens; Tailwind is used for layout. */
export const appTheme: ThemeConfig = {
  token: {
    colorPrimary: "#326c5a",
    colorInfo: "#326c5a",
    borderRadius: 8,
    colorTextSecondary: "#626262",
    colorTextTertiary: "#626262",
    colorTextDescription: "#626262",
    colorTextPlaceholder: "#707070",
    fontFamily:
      'system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", sans-serif',
  },
  components: {
    Layout: { headerBg: "#ffffff" },
  },
};

import LayoutPage from "@/layout";
import Book from "@/pages/Book";
import Home from "@/pages/Home";
import Login from "@/pages/Login";
import AuthGate from "@/components/AuthGate";
import { createBrowserRouter } from "react-router";

const router = createBrowserRouter([
  {
    path: "/login",
    Component: Login,
  },
  {
    Component: AuthGate,
    children: [
      {
        path: "/",
        Component: LayoutPage,
        children: [
          { index: true, Component: Home },
          { path: "book", Component: Book },
          { path: "*", Component: Home },
        ],
      },
    ],
  },
]);

export default router;

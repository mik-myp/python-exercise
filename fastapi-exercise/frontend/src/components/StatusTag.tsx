import { Tag } from "antd";
import { statusLabels } from "../api/types";
import type { Status } from "../api/types";

export function StatusTag({ status }: { status: Status }) {
  return <Tag>{statusLabels[status]}</Tag>;
}

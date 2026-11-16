import {
  Button,
  Descriptions,
  Divider,
  Drawer,
  Empty,
  Flex,
  Popconfirm,
  Select,
  Space,
  Spin,
  Tag as AntTag,
  Typography,
} from "antd";
import { DeleteOutlined, EditOutlined, StarFilled } from "@ant-design/icons";
import type { Entry, Tag } from "../api/types";
import { isV2 } from "../api/types";
import { StatusTag } from "./StatusTag";

export function EntryDetail({
  entry,
  loading,
  error,
  tags,
  onClose,
  onEdit,
  onDelete,
  onAttach,
  onDetach,
}: {
  entry?: Entry;
  loading: boolean;
  error?: string;
  tags: Tag[];
  onClose: () => void;
  onEdit: (entry: Entry) => void;
  onDelete: (entry: Entry) => void;
  onAttach: (entryId: string, tagId: string) => void;
  onDetach: (entryId: string, tagId: string) => void;
}) {
  return (
    <Drawer
      title="阅读记录"
      open={loading || !!entry || !!error}
      onClose={onClose}
      size="min(480px, 100vw)"
    >
      {loading ? (
        <div className="flex min-h-48 items-center justify-center">
          <Spin description="正在读取记录" />
        </div>
      ) : error ? (
        <Empty description={error} />
      ) : (
        entry && (
          <>
            <Flex vertical gap="middle">
              <div>
                <StatusTag status={entry.status} />
                <Typography.Title level={3}>{entry.book.title}</Typography.Title>
                <Typography.Text type="secondary">{entry.book.author}</Typography.Text>
              </div>
              <Space wrap>
                <Button icon={<EditOutlined />} onClick={() => onEdit(entry)}>
                  编辑
                </Button>
                <Popconfirm
                  title="从书架删除这本书？"
                  description="删除后无法恢复这条阅读记录。"
                  okText="删除"
                  cancelText="取消"
                  onConfirm={() => onDelete(entry)}
                >
                  <Button danger icon={<DeleteOutlined />}>
                    删除
                  </Button>
                </Popconfirm>
              </Space>
            </Flex>
            <Divider />
            {isV2(entry) ? (
              <>
                <Descriptions
                  title="阅读信息"
                  column={1}
                  items={[
                    {
                      key: "rating",
                      label: "我的评分",
                      children: entry.rating ? (
                        <>
                          <StarFilled /> {entry.rating} / 5
                        </>
                      ) : (
                        "未评分"
                      ),
                    },
                    { key: "started", label: "开始日期", children: entry.started_at || "未设置" },
                    { key: "finished", label: "结束日期", children: entry.finished_at || "未设置" },
                  ]}
                />
                <Divider />
                <Space orientation="vertical" size="middle" className="w-full">
                  <Typography.Text strong>个人标签</Typography.Text>
                  <Space wrap>
                    {entry.tags.length ? (
                      entry.tags.map((tag) => (
                        <AntTag
                          key={tag.tag_id}
                          closable
                          onClose={(event) => {
                            event.preventDefault();
                            onDetach(entry.entry_id, tag.tag_id);
                          }}
                        >
                          {tag.name}
                        </AntTag>
                      ))
                    ) : (
                      <Typography.Text type="secondary">还没有关联标签</Typography.Text>
                    )}
                  </Space>
                  <Select<string | null>
                    aria-label="关联标签"
                    className="w-full"
                    placeholder="关联一个标签"
                    value={null}
                    onChange={(tagId) => {
                      if (tagId !== null) onAttach(entry.entry_id, tagId);
                    }}
                    options={tags
                      .filter((tag) => !entry.tags.some((t) => t.tag_id === tag.tag_id))
                      .map((tag) => ({ label: tag.name, value: tag.tag_id }))}
                    notFoundContent="没有可关联的标签，请先管理标签"
                  />
                </Space>
              </>
            ) : (
              <Typography.Paragraph type="secondary">
                内存版记录书名、作者和阅读状态。评分、日期与标签在数据库版提供。
              </Typography.Paragraph>
            )}
          </>
        )
      )}
    </Drawer>
  );
}

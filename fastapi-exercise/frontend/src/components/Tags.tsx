import { useState } from "react";
import {
  App,
  Button,
  Empty,
  Form,
  Input,
  Flex,
  Listy,
  Modal,
  Popconfirm,
  Space,
  Tag as AntTag,
  Typography,
} from "antd";
import { DeleteOutlined, EditOutlined, PlusOutlined } from "@ant-design/icons";
import type { Tag } from "../api/types";

export function TagManager({
  open,
  tags,
  onClose,
  onCreate,
  onRename,
  onDelete,
}: {
  open: boolean;
  tags: Tag[];
  onClose: () => void;
  onCreate: (name: string) => Promise<boolean>;
  onRename: (id: string, name: string) => Promise<boolean>;
  onDelete: (id: string) => Promise<void>;
}) {
  const [name, setName] = useState("");
  const [editing, setEditing] = useState<string>();
  const [busy, setBusy] = useState(false);
  const { message } = App.useApp();
  async function save() {
    if (!name.trim() || [...name.trim()].length > 50) {
      message.warning("标签名称需要 1～50 个字符");
      return;
    }
    setBusy(true);
    try {
      const ok = editing ? await onRename(editing, name.trim()) : await onCreate(name.trim());
      if (ok) {
        setName("");
        setEditing(undefined);
      }
    } finally {
      setBusy(false);
    }
  }
  return (
    <Modal title="管理标签" open={open} onCancel={onClose} footer={null} destroyOnHidden>
      <Typography.Paragraph type="secondary">
        给书架里的记录添加个人标签，方便以后查找。
      </Typography.Paragraph>
      <Form onFinish={save}>
        <Space.Compact className="w-full">
          <Input
            aria-label="标签名称"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="输入标签名称"
            maxLength={50}
          />
          <Button
            type="primary"
            htmlType="submit"
            loading={busy}
            icon={editing ? <EditOutlined /> : <PlusOutlined />}
          >
            {editing ? "保存" : "添加"}
          </Button>
          {editing && (
            <Button
              onClick={() => {
                setEditing(undefined);
                setName("");
              }}
            >
              取消
            </Button>
          )}
        </Space.Compact>
      </Form>
      <div className="mt-4">
        {tags.length ? (
          <Listy<Tag>
            items={tags}
            rowKey="tag_id"
            itemRender={(tag) => (
              <Flex align="center" justify="space-between" gap="middle">
                <AntTag>{tag.name}</AntTag>
                <Space>
                  <Button
                    type="text"
                    size="small"
                    icon={<EditOutlined />}
                    aria-label={`重命名${tag.name}`}
                    onClick={() => {
                      setEditing(tag.tag_id);
                      setName(tag.name);
                    }}
                  />
                  <Popconfirm
                    title="删除这个标签？"
                    description="书架记录会保留，标签关联将被移除。"
                    okText="删除"
                    cancelText="取消"
                    onConfirm={() => onDelete(tag.tag_id)}
                  >
                    <Button
                      type="text"
                      danger
                      size="small"
                      icon={<DeleteOutlined />}
                      aria-label={`删除${tag.name}`}
                    />
                  </Popconfirm>
                </Space>
              </Flex>
            )}
          />
        ) : (
          <Empty image={Empty.PRESENTED_IMAGE_SIMPLE} description="还没有标签，先创建一个吧。" />
        )}
      </div>
    </Modal>
  );
}

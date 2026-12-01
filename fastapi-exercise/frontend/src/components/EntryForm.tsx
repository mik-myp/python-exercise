import { useEffect, type KeyboardEvent } from "react";
import { Button, DatePicker, Form, Input, Modal, Select, Space, Typography } from "antd";
import dayjs, { type Dayjs } from "dayjs";
import type { Entry, EntryCreate, EntryUpdate, Status, Version } from "../api/types";
import { isV2 } from "../api/types";

type Values = {
  title: string;
  author: string;
  status: Status;
  rating?: number | null;
  started_at?: Dayjs | null;
  finished_at?: Dayjs | null;
};

function preventDateSubmit(event: KeyboardEvent<HTMLElement>) {
  // 回车只确认日期，避免浏览器顺带提交尚未填完的表单。
  if (event.key === "Enter") event.preventDefault();
}

export function EntryForm({
  open,
  entry,
  version,
  busy,
  onCancel,
  onSave,
}: {
  open: boolean;
  entry?: Entry;
  version: Version;
  busy: boolean;
  onCancel: () => void;
  onSave: (values: EntryCreate | EntryUpdate) => Promise<void>;
}) {
  const [form] = Form.useForm<Values>();
  useEffect(() => {
    if (!open) return;
    form.resetFields();
    form.setFieldsValue(
      entry
        ? {
            title: entry.book.title,
            author: entry.book.author,
            status: entry.status,
            ...(isV2(entry)
              ? {
                  rating: entry.rating,
                  started_at: entry.started_at ? dayjs(entry.started_at) : null,
                  finished_at: entry.finished_at ? dayjs(entry.finished_at) : null,
                }
              : {}),
          }
        : { status: "want", rating: null, started_at: null, finished_at: null },
    );
  }, [entry, form, open]);
  async function submit(values: Values) {
    const base = {
      title: values.title.trim(),
      author: values.author.trim(),
      status: values.status,
    };
    if (version === "v1") {
      if (!entry) {
        await onSave(base);
        return;
      }
      const changed: EntryUpdate = {};
      if (base.title !== entry.book.title) changed.title = base.title;
      if (base.author !== entry.book.author) changed.author = base.author;
      if (base.status !== entry.status) changed.status = base.status;
      await onSave(changed);
      return;
    }
    const details = {
      status: values.status,
      rating: values.rating ?? null,
      started_at: values.started_at?.format("YYYY-MM-DD") ?? null,
      finished_at: values.finished_at?.format("YYYY-MM-DD") ?? null,
    };
    if (!entry) {
      await onSave({ ...base, ...details });
      return;
    }
    if (!isV2(entry)) return;
    const changed: EntryUpdate = {};
    if (details.status !== entry.status) changed.status = details.status;
    if (details.rating !== entry.rating) changed.rating = details.rating;
    if (details.started_at !== entry.started_at) changed.started_at = details.started_at;
    if (details.finished_at !== entry.finished_at) changed.finished_at = details.finished_at;
    await onSave(changed);
  }
  return (
    <Modal
      title={entry ? "编辑阅读记录" : "添加一本书"}
      open={open}
      onCancel={onCancel}
      destroyOnHidden
      footer={null}
      width={520}
    >
      <Form form={form} layout="vertical" onFinish={submit} requiredMark={false}>
        <Form.Item
          name="title"
          label="书名"
          rules={[{ required: true, whitespace: true, message: "请输入书名" }, { max: 200 }]}
        >
          <Input placeholder="这本书叫什么？" disabled={!!entry && version === "v2"} />
        </Form.Item>
        <Form.Item
          name="author"
          label="作者"
          rules={[{ required: true, whitespace: true, message: "请输入作者" }, { max: 100 }]}
        >
          <Input placeholder="作者的名字" disabled={!!entry && version === "v2"} />
        </Form.Item>
        {entry && version === "v2" && (
          <Typography.Paragraph type="secondary">
            数据库版的书名和作者属于共享书目，暂不支持修改。
          </Typography.Paragraph>
        )}
        <Form.Item name="status" label="阅读状态" rules={[{ required: true }]}>
          <Select
            options={[
              { value: "want", label: "想读" },
              { value: "reading", label: "在读" },
              { value: "finished", label: "已读" },
            ]}
          />
        </Form.Item>
        {version === "v2" && (
          <>
            <Form.Item name="rating" label="评分">
              <Select<number | null>
                allowClear
                placeholder="暂不评分"
                options={[1, 2, 3, 4, 5].map((n) => ({ value: n, label: `${n} 分` }))}
              />
            </Form.Item>
            <div className="grid grid-cols-1 gap-x-4 sm:grid-cols-2">
              <Form.Item name="started_at" label="开始日期">
                <DatePicker
                  className="w-full"
                  placeholder="选择日期"
                  onKeyDown={preventDateSubmit}
                />
              </Form.Item>
              <Form.Item
                name="finished_at"
                label="结束日期"
                dependencies={["started_at"]}
                rules={[
                  ({ getFieldValue }) => ({
                    validator(_, value: Dayjs | null) {
                      const start = getFieldValue("started_at") as Dayjs | null;
                      return !start || !value || !start.isAfter(value, "day")
                        ? Promise.resolve()
                        : Promise.reject(new Error("结束日期不能早于开始日期"));
                    },
                  }),
                ]}
              >
                <DatePicker
                  className="w-full"
                  placeholder="选择日期"
                  onKeyDown={preventDateSubmit}
                />
              </Form.Item>
            </div>
          </>
        )}
        <div className="flex justify-end">
          <Space>
            <Button onClick={onCancel}>取消</Button>
            <Button type="primary" htmlType="submit" loading={busy}>
              保存
            </Button>
          </Space>
        </div>
      </Form>
    </Modal>
  );
}

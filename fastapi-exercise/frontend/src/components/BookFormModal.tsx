import { useState } from "react";
import { Alert, Form, Input, Modal, Radio } from "antd";
import type { Book, BookInput } from "@/types/api";
import { bookStatuses } from "@/utils/books";
import { getErrorMessage } from "@/utils/request";

interface Props {
  book?: Book;
  onSave: (input: BookInput) => Promise<void>;
  onClose: () => void;
}

export default function BookFormModal({ book, onSave, onClose }: Props) {
  const [form] = Form.useForm<BookInput>();
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const submit = async (values: BookInput) => {
    setSaving(true);
    setError(null);
    try {
      await onSave({
        title: values.title.trim(),
        author: values.author.trim(),
        status: values.status,
      });
      onClose();
    } catch (cause) {
      setError(getErrorMessage(cause));
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open
      title={book ? "编辑书本" : "添加一本书"}
      okText={book ? "保存修改" : "添加到书架"}
      cancelText="取消"
      confirmLoading={saving}
      onOk={() => form.submit()}
      onCancel={() => {
        if (!saving) onClose();
      }}
      closable={!saving}
      keyboard={!saving}
      cancelButtonProps={{ disabled: saving }}
      destroyOnHidden
    >
      <p className="modal-description">
        {book ? "整理书本信息，记录此刻的阅读状态。" : "先把想读的故事收好，再慢慢翻开。"}
      </p>
      {error && <Alert type="error" title={error} showIcon className="form-alert" />}
      <Form
        form={form}
        layout="vertical"
        onFinish={submit}
        initialValues={
          book
            ? { title: book.title, author: book.author, status: book.status }
            : { status: "want" }
        }
        requiredMark={false}
        disabled={saving}
        preserve={false}
        onValuesChange={() => setError(null)}
      >
        <Form.Item
          name="title"
          label="书名"
          rules={[{ required: true, whitespace: true, message: "请输入书名，不能只包含空格" }]}
        >
          <Input autoFocus placeholder="例如：在细雨中呼喊" />
        </Form.Item>
        <Form.Item
          name="author"
          label="作者"
          rules={[{ required: true, whitespace: true, message: "请输入作者，不能只包含空格" }]}
        >
          <Input placeholder="例如：余华" />
        </Form.Item>
        <Form.Item
          name="status"
          label="阅读状态"
          rules={[{ required: true, message: "请选择阅读状态" }]}
        >
          <Radio.Group
            optionType="button"
            buttonStyle="solid"
            options={bookStatuses.map(({ value, label }) => ({ value, label }))}
          />
        </Form.Item>
      </Form>
    </Modal>
  );
}

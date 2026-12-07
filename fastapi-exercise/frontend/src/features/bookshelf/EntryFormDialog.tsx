import { useEffect } from "react";
import { zodResolver } from "@hookform/resolvers/zod";
import { Controller, useForm } from "react-hook-form";
import { z } from "zod";
import { Button } from "@/components/ui/button";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Field, FieldDescription, FieldError, FieldGroup, FieldLabel } from "@/components/ui/field";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Spinner } from "@/components/ui/spinner";
import { DatePickerField } from "@/shared/components/DatePickerField";
import {
  isV2,
  type Entry,
  type EntryCreate,
  type EntryUpdate,
  type Status,
  type Version,
} from "@/shared/api/types";

const STATUS_ITEMS: { label: string; value: Status }[] = [
  { label: "想读", value: "want" },
  { label: "在读", value: "reading" },
  { label: "已读", value: "finished" },
];

const RATING_ITEMS: { label: string; value: string | null }[] = [
  { label: "暂不评分", value: null },
  { label: "1 分", value: "1" },
  { label: "2 分", value: "2" },
  { label: "3 分", value: "3" },
  { label: "4 分", value: "4" },
  { label: "5 分", value: "5" },
];

const entrySchema = z
  .object({
    title: z
      .string()
      .refine((v) => [...v.trim()].length >= 1, "请输入书名")
      .refine((v) => [...v.trim()].length <= 200, "书名最多 200 个字符"),
    author: z
      .string()
      .refine((v) => [...v.trim()].length >= 1, "请输入作者")
      .refine((v) => [...v.trim()].length <= 100, "作者最多 100 个字符"),
    status: z.enum(["want", "reading", "finished"]),
    rating: z.string().nullable(),
    started_at: z
      .string()
      .refine((v) => !v || /^\d{4}-\d{2}-\d{2}$/.test(v), "日期格式应为 YYYY-MM-DD"),
    finished_at: z
      .string()
      .refine((v) => !v || /^\d{4}-\d{2}-\d{2}$/.test(v), "日期格式应为 YYYY-MM-DD"),
  })
  .refine((data) => !data.started_at || !data.finished_at || data.started_at <= data.finished_at, {
    message: "结束日期不能早于开始日期",
    path: ["finished_at"],
  });

type FormValues = z.infer<typeof entrySchema>;

export function EntryFormDialog({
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
  const {
    register,
    control,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(entrySchema),
    defaultValues: {
      title: "",
      author: "",
      status: "want",
      rating: null,
      started_at: "",
      finished_at: "",
    },
  });

  useEffect(() => {
    if (!open) return;
    if (entry) {
      reset({
        title: entry.book.title,
        author: entry.book.author,
        status: entry.status,
        rating: isV2(entry) && entry.rating !== null ? String(entry.rating) : null,
        started_at: isV2(entry) && entry.started_at ? entry.started_at : "",
        finished_at: isV2(entry) && entry.finished_at ? entry.finished_at : "",
      });
    } else {
      reset({
        title: "",
        author: "",
        status: "want",
        rating: null,
        started_at: "",
        finished_at: "",
      });
    }
  }, [entry, open, reset]);

  async function onSubmit(values: FormValues) {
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
      rating: values.rating ? Number(values.rating) : null,
      started_at: values.started_at || null,
      finished_at: values.finished_at || null,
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
    <Dialog
      open={open}
      onOpenChange={(nextOpen) => {
        if (!nextOpen) onCancel();
      }}
    >
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="font-serif text-lg">
            {entry ? "编辑阅读记录" : "添加一本书"}
          </DialogTitle>
          <DialogDescription>
            {entry && version === "v2"
              ? "数据库版的书名和作者属于共享书目，暂不支持修改。"
              : "记录书名、作者与当前阅读进度。"}
          </DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit(onSubmit)} className="flex flex-col gap-5" noValidate>
          <FieldGroup>
            <Field
              data-invalid={Boolean(errors.title) || undefined}
              data-disabled={(Boolean(entry) && version === "v2") || undefined}
            >
              <FieldLabel htmlFor="entry-title">书名</FieldLabel>
              <Input
                id="entry-title"
                placeholder="这本书叫什么？"
                disabled={Boolean(entry) && version === "v2"}
                aria-invalid={Boolean(errors.title) || undefined}
                {...register("title")}
              />
              <FieldError errors={[errors.title]} />
            </Field>

            <Field
              data-invalid={Boolean(errors.author) || undefined}
              data-disabled={(Boolean(entry) && version === "v2") || undefined}
            >
              <FieldLabel htmlFor="entry-author">作者</FieldLabel>
              <Input
                id="entry-author"
                placeholder="作者的名字"
                disabled={Boolean(entry) && version === "v2"}
                aria-invalid={Boolean(errors.author) || undefined}
                {...register("author")}
              />
              <FieldError errors={[errors.author]} />
            </Field>

            <div className={version === "v2" ? "grid grid-cols-1 gap-4 sm:grid-cols-2" : undefined}>
              <Field data-invalid={Boolean(errors.status) || undefined}>
                <FieldLabel htmlFor="entry-status">阅读状态</FieldLabel>
                <Controller
                  control={control}
                  name="status"
                  render={({ field }) => (
                    <Select
                      items={STATUS_ITEMS}
                      value={field.value}
                      onValueChange={(value) => {
                        if (value) field.onChange(value);
                      }}
                    >
                      <SelectTrigger id="entry-status" className="w-full" aria-label="阅读状态">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent alignItemWithTrigger={false}>
                        <SelectGroup>
                          {STATUS_ITEMS.map((item) => (
                            <SelectItem key={item.value} value={item.value}>
                              {item.label}
                            </SelectItem>
                          ))}
                        </SelectGroup>
                      </SelectContent>
                    </Select>
                  )}
                />
                <FieldError errors={[errors.status]} />
              </Field>

              {version === "v2" && (
                <Field data-invalid={Boolean(errors.rating) || undefined}>
                  <FieldLabel htmlFor="entry-rating">评分</FieldLabel>
                  <Controller
                    control={control}
                    name="rating"
                    render={({ field }) => (
                      <Select
                        items={RATING_ITEMS}
                        value={field.value}
                        onValueChange={(value) => field.onChange(value ?? null)}
                      >
                        <SelectTrigger id="entry-rating" className="w-full" aria-label="评分">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent alignItemWithTrigger={false}>
                          <SelectGroup>
                            {RATING_ITEMS.map((item) => (
                              <SelectItem key={item.value ?? "none"} value={item.value}>
                                {item.label}
                              </SelectItem>
                            ))}
                          </SelectGroup>
                        </SelectContent>
                      </Select>
                    )}
                  />
                  <FieldError errors={[errors.rating]} />
                </Field>
              )}
            </div>

            {version === "v2" && (
              <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                <Field data-invalid={Boolean(errors.started_at) || undefined}>
                  <FieldLabel htmlFor="entry-started-at">开始日期</FieldLabel>
                  <Controller
                    control={control}
                    name="started_at"
                    render={({ field }) => (
                      <DatePickerField
                        id="entry-started-at"
                        label="开始日期"
                        value={field.value}
                        invalid={Boolean(errors.started_at)}
                        onChange={field.onChange}
                      />
                    )}
                  />
                  <FieldDescription className="text-xs">可留空</FieldDescription>
                  <FieldError errors={[errors.started_at]} />
                </Field>

                <Field data-invalid={Boolean(errors.finished_at) || undefined}>
                  <FieldLabel htmlFor="entry-finished-at">结束日期</FieldLabel>
                  <Controller
                    control={control}
                    name="finished_at"
                    render={({ field }) => (
                      <DatePickerField
                        id="entry-finished-at"
                        label="结束日期"
                        value={field.value}
                        invalid={Boolean(errors.finished_at)}
                        onChange={field.onChange}
                      />
                    )}
                  />
                  <FieldDescription className="text-xs">不得早于开始日期</FieldDescription>
                  <FieldError errors={[errors.finished_at]} />
                </Field>
              </div>
            )}
          </FieldGroup>

          <DialogFooter>
            <Button type="button" variant="outline" onClick={onCancel}>
              取消
            </Button>
            <Button type="submit" disabled={busy}>
              {busy && <Spinner data-icon="inline-start" />}
              保存
            </Button>
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  );
}

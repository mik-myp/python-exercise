import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  AlertCircleIcon,
  NotebookPenIcon,
  PencilIcon,
  StarIcon,
  Trash2Icon,
  XIcon,
} from "lucide-react";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Empty,
  EmptyDescription,
  EmptyHeader,
  EmptyMedia,
  EmptyTitle,
} from "@/components/ui/empty";
import {
  Select,
  SelectContent,
  SelectGroup,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Separator } from "@/components/ui/separator";
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
} from "@/components/ui/sheet";
import { Spinner } from "@/components/ui/spinner";
import { isV2, type Entry, type Tag } from "@/shared/api/types";
import { ReadingStatusBadge } from "@/shared/components/StatusBadge";

export function EntryDetailSheet({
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
  const navigate = useNavigate();
  const [confirmOpen, setConfirmOpen] = useState(false);

  const open = loading || Boolean(entry) || Boolean(error);
  const availableTags =
    entry && isV2(entry)
      ? tags.filter((tag) => !entry.tags.some((attached) => attached.tag_id === tag.tag_id))
      : [];

  const attachItems: { label: string; value: string | null }[] = [
    {
      label: availableTags.length ? "关联一个标签" : "没有可关联的标签，请先管理标签",
      value: null,
    },
    ...availableTags.map((tag) => ({ label: tag.name, value: tag.tag_id })),
  ];

  return (
    <Sheet
      open={open}
      onOpenChange={(nextOpen) => {
        if (!nextOpen) onClose();
      }}
    >
      <SheetContent side="right" className="w-full overflow-y-auto sm:max-w-md">
        <SheetHeader className="border-b border-border pb-4">
          <SheetTitle className="font-serif text-lg">阅读记录</SheetTitle>
          <SheetDescription className="sr-only">查看并管理该书的阅读详情与标签</SheetDescription>
        </SheetHeader>

        <div className="flex flex-1 flex-col gap-6 p-4">
          {loading ? (
            <div className="flex min-h-48 items-center justify-center gap-2 text-sm text-muted-foreground">
              <Spinner />
              <span>正在读取记录</span>
            </div>
          ) : error ? (
            <Empty>
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <AlertCircleIcon />
                </EmptyMedia>
                <EmptyTitle>读取失败</EmptyTitle>
                <EmptyDescription>{error}</EmptyDescription>
              </EmptyHeader>
            </Empty>
          ) : (
            entry && (
              <>
                <div className="flex flex-col gap-3">
                  <div>
                    <ReadingStatusBadge status={entry.status} />
                  </div>
                  <div className="flex flex-col gap-1">
                    <h2 className="font-serif text-2xl leading-snug font-semibold text-foreground">
                      {entry.book.title}
                    </h2>
                    <p className="text-sm text-muted-foreground">{entry.book.author}</p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    <Button variant="outline" size="sm" onClick={() => onEdit(entry)}>
                      <PencilIcon data-icon="inline-start" />
                      编辑
                    </Button>

                    {isV2(entry) && (
                      <Button
                        variant="outline"
                        size="sm"
                        onClick={() => navigate(`/notes?entry_id=${entry.entry_id}`)}
                      >
                        <NotebookPenIcon data-icon="inline-start" />
                        关联笔记
                      </Button>
                    )}

                    <AlertDialog open={confirmOpen} onOpenChange={setConfirmOpen}>
                      <AlertDialogTrigger render={<Button variant="destructive" size="sm" />}>
                        <Trash2Icon data-icon="inline-start" />
                        删除
                      </AlertDialogTrigger>
                      <AlertDialogContent>
                        <AlertDialogHeader>
                          <AlertDialogTitle>从书架删除这本书？</AlertDialogTitle>
                          <AlertDialogDescription>
                            删除后无法恢复这条阅读记录；共享书目、标签与已写的读书笔记会保留。
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>取消</AlertDialogCancel>
                          <AlertDialogAction
                            variant="destructive"
                            onClick={() => {
                              setConfirmOpen(false);
                              onDelete(entry);
                            }}
                          >
                            删除
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  </div>
                </div>

                <Separator />

                {isV2(entry) ? (
                  <div className="flex flex-col gap-6">
                    <div className="flex flex-col gap-3">
                      <h3 className="text-sm font-medium text-foreground">阅读信息</h3>
                      <dl className="grid grid-cols-[5rem_1fr] gap-y-2.5 text-sm">
                        <dt className="text-muted-foreground">我的评分</dt>
                        <dd className="flex items-center gap-1.5 font-mono text-foreground tabular-nums">
                          {entry.rating ? (
                            <>
                              <StarIcon
                                className="size-3.5 fill-brass text-brass"
                                aria-hidden="true"
                              />
                              <span>{entry.rating} / 5</span>
                            </>
                          ) : (
                            <span className="font-sans text-muted-foreground">未评分</span>
                          )}
                        </dd>
                        <dt className="text-muted-foreground">开始日期</dt>
                        <dd className="font-mono text-xs text-foreground tabular-nums">
                          {entry.started_at || (
                            <span className="font-sans text-sm text-muted-foreground">未设置</span>
                          )}
                        </dd>
                        <dt className="text-muted-foreground">结束日期</dt>
                        <dd className="font-mono text-xs text-foreground tabular-nums">
                          {entry.finished_at || (
                            <span className="font-sans text-sm text-muted-foreground">未设置</span>
                          )}
                        </dd>
                      </dl>
                    </div>

                    <Separator />

                    <div className="flex flex-col gap-3">
                      <h3 className="text-sm font-medium text-foreground">个人标签</h3>
                      <div className="flex flex-wrap gap-2">
                        {entry.tags.length ? (
                          entry.tags.map((tag) => (
                            <Badge
                              key={tag.tag_id}
                              variant="secondary"
                              data-tag-name={tag.name}
                              className="gap-1 pr-1"
                            >
                              <span>{tag.name}</span>
                              <Button
                                type="button"
                                variant="ghost"
                                size="icon-xs"
                                className="size-4 rounded-full text-muted-foreground hover:bg-background hover:text-foreground"
                                aria-label={`移除标签${tag.name}`}
                                onClick={() => onDetach(entry.entry_id, tag.tag_id)}
                              >
                                <XIcon className="size-3" />
                              </Button>
                            </Badge>
                          ))
                        ) : (
                          <span className="text-sm text-muted-foreground">还没有关联标签</span>
                        )}
                      </div>

                      <Select
                        items={attachItems}
                        value={null}
                        disabled={availableTags.length === 0}
                        onValueChange={(tagId) => {
                          if (tagId) onAttach(entry.entry_id, tagId);
                        }}
                      >
                        <SelectTrigger aria-label="关联标签" className="w-full">
                          <SelectValue />
                        </SelectTrigger>
                        <SelectContent alignItemWithTrigger={false}>
                          <SelectGroup>
                            {attachItems
                              .filter((item) => item.value !== null)
                              .map((item) => (
                                <SelectItem key={item.value!} value={item.value!}>
                                  {item.label}
                                </SelectItem>
                              ))}
                          </SelectGroup>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                ) : (
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    内存版记录书名、作者和阅读状态。评分、日期、标签与读书笔记在数据库版提供。
                  </p>
                )}
              </>
            )
          )}
        </div>
      </SheetContent>
    </Sheet>
  );
}

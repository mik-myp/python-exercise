import { useState, type FormEvent } from "react";
import { PencilIcon, PlusIcon, TagsIcon, Trash2Icon } from "lucide-react";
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
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { Empty, EmptyDescription, EmptyHeader, EmptyMedia } from "@/components/ui/empty";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";
import { toast } from "@/components/ui/toast";
import type { Tag } from "@/shared/api/types";

export function TagManagerDialog({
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
  const [editingId, setEditingId] = useState<string>();
  const [busy, setBusy] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed || [...trimmed].length > 50) {
      toast.add({ title: "标签名称需要 1～50 个字符", type: "warning" });
      return;
    }
    setBusy(true);
    try {
      const ok = editingId ? await onRename(editingId, trimmed) : await onCreate(trimmed);
      if (ok) {
        setName("");
        setEditingId(undefined);
      }
    } finally {
      setBusy(false);
    }
  }

  return (
    <Dialog
      open={open}
      onOpenChange={(nextOpen) => {
        if (!nextOpen) {
          setName("");
          setEditingId(undefined);
          onClose();
        }
      }}
    >
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="font-serif text-lg">管理标签</DialogTitle>
          <DialogDescription>给书架里的记录添加个人标签，方便以后筛选查找。</DialogDescription>
        </DialogHeader>

        <form onSubmit={handleSubmit} className="flex items-center gap-2">
          <Input
            aria-label="标签名称"
            value={name}
            onChange={(event) => setName(event.target.value)}
            placeholder="输入标签名称"
            maxLength={50}
            className="flex-1"
          />
          <Button type="submit" disabled={busy}>
            {busy ? (
              <Spinner data-icon="inline-start" />
            ) : editingId ? (
              <PencilIcon data-icon="inline-start" />
            ) : (
              <PlusIcon data-icon="inline-start" />
            )}
            {editingId ? "保存" : "添加"}
          </Button>
          {editingId && (
            <Button
              type="button"
              variant="outline"
              onClick={() => {
                setEditingId(undefined);
                setName("");
              }}
            >
              取消
            </Button>
          )}
        </form>

        <div className="max-h-72 overflow-y-auto">
          {tags.length ? (
            <ul className="flex flex-col divide-y divide-border rounded-lg border border-border">
              {tags.map((tag) => (
                <li
                  key={tag.tag_id}
                  className="flex items-center justify-between gap-3 px-3 py-2.5"
                >
                  <Badge variant="secondary">{tag.name}</Badge>
                  <div className="flex items-center gap-1">
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      aria-label={`重命名${tag.name}`}
                      onClick={() => {
                        setEditingId(tag.tag_id);
                        setName(tag.name);
                      }}
                    >
                      <PencilIcon />
                    </Button>

                    <AlertDialog>
                      <AlertDialogTrigger
                        render={
                          <Button
                            variant="ghost"
                            size="icon-sm"
                            aria-label={`删除${tag.name}`}
                            className="text-destructive hover:text-destructive"
                          />
                        }
                      >
                        <Trash2Icon />
                      </AlertDialogTrigger>
                      <AlertDialogContent>
                        <AlertDialogHeader>
                          <AlertDialogTitle>删除这个标签？</AlertDialogTitle>
                          <AlertDialogDescription>
                            书架记录会保留，该标签与书架的关联将被移除。
                          </AlertDialogDescription>
                        </AlertDialogHeader>
                        <AlertDialogFooter>
                          <AlertDialogCancel>取消</AlertDialogCancel>
                          <AlertDialogAction
                            variant="destructive"
                            onClick={() => void onDelete(tag.tag_id)}
                          >
                            删除
                          </AlertDialogAction>
                        </AlertDialogFooter>
                      </AlertDialogContent>
                    </AlertDialog>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <Empty className="border border-border py-8">
              <EmptyHeader>
                <EmptyMedia variant="icon">
                  <TagsIcon />
                </EmptyMedia>
                <EmptyDescription>还没有标签，先创建一个吧。</EmptyDescription>
              </EmptyHeader>
            </Empty>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

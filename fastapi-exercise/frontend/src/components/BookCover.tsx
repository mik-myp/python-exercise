import { BookOpen } from "lucide-react";
import type { Book } from "@/types/api";

export default function BookCover({
  book,
  large = false,
}: {
  book: Pick<Book, "title" | "author" | "status">;
  large?: boolean;
}) {
  return (
    <div
      className={`book-cover cover-${book.status}${large ? " cover-large" : ""}`}
      aria-hidden="true"
    >
      <span className="cover-symbol">
        <BookOpen size={large ? 25 : 18} strokeWidth={1.3} />
      </span>
      <span className="cover-title">{book.title}</span>
      <span className="cover-author">{book.author}</span>
    </div>
  );
}

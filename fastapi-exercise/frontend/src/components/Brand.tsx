import { BookOpen } from "lucide-react";

export default function Brand() {
  return (
    <span className="brand">
      <span className="brand-mark">
        <BookOpen size={24} strokeWidth={1.7} />
      </span>
      <span>
        一页<span className="brand-english">READING SPACE</span>
      </span>
    </span>
  );
}

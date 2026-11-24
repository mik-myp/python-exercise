from uuid import uuid4

from app.schemas import EntryStored, ReadingStatus, UserStored


class MemoryStore:
    """进程内字典存储；进程重启即清空，不跨进程共享。"""

    def __init__(self) -> None:
        self._users: dict[str, UserStored] = {}
        # 结构：entries[user_id][entry_id] -> EntryStored
        self._entries: dict[str, dict[str, EntryStored]] = {}

    def clear(self) -> None:
        self._users.clear()
        self._entries.clear()

    # --- 用户操作 ---

    def get_user(self, user_id: str) -> UserStored | None:
        return self._users.get(user_id)

    def find_user_by_username(self, username: str) -> UserStored | None:
        for user in self._users.values():
            if user.username == username:
                return user
        return None

    def create_user(self, username: str, password_hash: str) -> UserStored:
        user = UserStored(id=str(uuid4()), username=username, password_hash=password_hash)
        self._users[user.id] = user
        return user

    # --- 书架记录操作 ---

    def has_duplicate_book(
        self,
        user_id: str,
        title: str,
        author: str,
        *,
        exclude_entry_id: str | None = None,
    ) -> bool:
        user_entries = self._entries.get(user_id, {})
        for entry in user_entries.values():
            if entry.entry_id == exclude_entry_id:
                continue
            if entry.title == title and entry.author == author:
                return True
        return False

    def create_entry(
        self,
        user_id: str,
        title: str,
        author: str,
        status: ReadingStatus,
    ) -> EntryStored:
        user_entries = self._entries.setdefault(user_id, {})
        entry = EntryStored(
            entry_id=str(uuid4()),
            user_id=user_id,
            title=title,
            author=author,
            status=status,
        )
        user_entries[entry.entry_id] = entry
        return entry

    def list_entries(self, user_id: str) -> list[EntryStored]:
        user_entries = self._entries.get(user_id, {})
        return sorted(user_entries.values(), key=lambda item: item.entry_id)

    def get_entry(self, user_id: str, entry_id: str) -> EntryStored | None:
        return self._entries.get(user_id, {}).get(entry_id)

    def save_entry(self, entry: EntryStored) -> EntryStored:
        self._entries.setdefault(entry.user_id, {})[entry.entry_id] = entry
        return entry

    def delete_entry(self, user_id: str, entry_id: str) -> bool:
        user_entries = self._entries.get(user_id, {})
        if entry_id not in user_entries:
            return False
        del user_entries[entry_id]
        return True

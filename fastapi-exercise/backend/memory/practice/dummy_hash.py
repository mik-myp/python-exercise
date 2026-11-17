from pwdlib import PasswordHash

hasher = PasswordHash.recommended()

users = {
    "reader": hasher.hash("demo-password"),
}

dummy_hash = hasher.hash("dummy-password")


def authenticate(username: str, password: str) -> bool:
    user_hash_password = users.get(username)
    if user_hash_password is None:
        hasher.verify(password, dummy_hash)
        return False
    return hasher.verify(password, user_hash_password)


print("正确用户名，正确密码：", authenticate("reader", "demo-password"))
print("正确用户名，错误密码：", authenticate("reader", "wrong-password"))
print("错误用户名，正确密码：", authenticate("missing", "demo-password"))
print(
    "错误用户名，错误密码（dummy_hash 假哈希密码）：",
    authenticate("missing", "dummy-password"),
)

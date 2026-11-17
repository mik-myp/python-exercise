from pwdlib import PasswordHash

hasher = PasswordHash.recommended()


stored_hash_once = hasher.hash("demo-password")

stored_hash_second = hasher.hash("demo-password")

is_valid_once = hasher.verify("demo-password", stored_hash_once)

is_valid_second = hasher.verify("demo-password", stored_hash_second)

is_valid_error = hasher.verify("error-password", stored_hash_once)

print("第一次 hash：", stored_hash_once, is_valid_once)

print("第二次 hash：", stored_hash_second, is_valid_second)

print("错误密码的验证结果：", is_valid_error)

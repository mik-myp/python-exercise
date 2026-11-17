import secrets

import jwt

signing_key = secrets.token_bytes(32)

claims = {"sub": "user-1"}

token = jwt.encode(claims, signing_key, algorithm="HS256")

verified_claims = jwt.decode(token, signing_key, algorithms=["HS256"])

print("编码并签名：", token)
print("验证签名并解码：", verified_claims)


import base64

# 将原令牌拆成三段
header, payload, signature = token.split(".")

# 准备修改后的内容，并转成 JWT 内容段使用的编码格式
new_payload = base64.urlsafe_b64encode(b'{"sub":"user-2"}')
new_payload = new_payload.rstrip(b"=").decode("ascii")

# 保留原来的令牌头和签名，只替换内容
tampered_token = f"{header}.{new_payload}.{signature}"

try:
    jwt.decode(tampered_token, signing_key, algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("修改后的令牌：签名验证失败")


token2 = jwt.encode({"sub": "user-2"}, signing_key, algorithm="HS256")

verified_claims2 = jwt.decode(token2, signing_key, algorithms=["HS256"])


print("原密钥验证新令牌：", verified_claims2)

new_key = secrets.token_bytes(32)


try:
    jwt.decode(token2, new_key, algorithms=["HS256"])
except jwt.InvalidSignatureError:
    print("更换密钥后验证旧令牌：签名验证失败")

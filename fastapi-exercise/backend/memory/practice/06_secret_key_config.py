import os

signing_key = os.getenv("SECRET_KEY")


if not signing_key:
    raise RuntimeError("缺少 SECRET_KEY 环境变量")
else:
    print("「已读取签名密钥配置」：", signing_key)

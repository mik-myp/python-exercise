import secrets
import jwt
from datetime import datetime, timedelta, UTC


signing_key = secrets.token_bytes(32)

now = datetime.now(UTC)


expires_at = now + timedelta(minutes=30)


users = {"user-1": {"id": "user-1", "username": "reader"}}


claims = {"sub": "user-1", "exp": expires_at}

token = jwt.encode(claims, signing_key, algorithm="HS256")


def find_user():

    verified_claims = jwt.decode(
        token,
        signing_key,
        algorithms=["HS256"],
        options={"require": ["sub", "exp"]},
    )

    user_id = verified_claims["sub"]

    user = users.get(user_id)

    if user is None:
        print("「拒绝认证：用户不存在」")
    else:
        print("查找到的用户：", user)


def find_user_with_clear():

    # 清空用户再查找一遍
    users.clear()

    verified_claims = jwt.decode(
        token,
        signing_key,
        algorithms=["HS256"],
        options={"require": ["sub", "exp"]},
    )

    user_id = verified_claims["sub"]

    user = users.get(user_id)

    if user is None:
        print("「拒绝认证：用户不存在」")
    else:
        print("查找到的用户：", user)


find_user()


find_user_with_clear()

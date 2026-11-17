import secrets

import jwt

from datetime import datetime, timedelta, UTC


signing_key = secrets.token_bytes(32)

now = datetime.now(UTC)


# exp 为当前时间加 30 分钟
def exp_30():
    expires_at = now + timedelta(minutes=30)

    claims = {"sub": "user-1", "exp": expires_at}

    token = jwt.encode(claims, signing_key, algorithm="HS256")

    verified_claims = jwt.decode(
        token,
        signing_key,
        algorithms=["HS256"],
        options={"require": ["exp"]},
    )

    print("exp 为当前时间加 30 分钟", verified_claims)


def exp_sub1():
    expires_at = now + timedelta(minutes=-1)

    claims = {"sub": "user-1", "exp": expires_at}

    token = jwt.encode(claims, signing_key, algorithm="HS256")

    try:
        jwt.decode(
            token,
            signing_key,
            algorithms=["HS256"],
            options={"require": ["exp"]},
        )
    except jwt.ExpiredSignatureError as error:
        print("exp 为当前时间减 1 分钟", error)


def exp_none():

    claims = {
        "sub": "user-1",
    }

    token = jwt.encode(claims, signing_key, algorithm="HS256")

    verified_claims_not_require = jwt.decode(
        token,
        signing_key,
        algorithms=["HS256"],
    )

    print("内容只有 sub + 默认方式验证：", verified_claims_not_require)

    try:
        jwt.decode(
            token,
            signing_key,
            algorithms=["HS256"],
            options={"require": ["exp"]},
        )
    except jwt.MissingRequiredClaimError as error:
        print("内容只有 sub + 加上 require 验证", error)


exp_30()

exp_sub1()

exp_none()

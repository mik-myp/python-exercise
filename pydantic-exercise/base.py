from datetime import datetime

from pydantic import BaseModel, ValidationError


class User(BaseModel):
    uid: int
    username: str
    email: str

    verified_at: datetime | None = None

    bio: str = ""
    is_active: bool = True

    full_name: str | None = None


user = User(uid=123, username="mikmyp", email="20")

print("用户信息：", user)

user.bio = "Python Developer"

print("dict 形式：", user.model_dump())

print("json 形式", user.model_dump_json())


# 抛出错误
try:
    error_user = User(uid="123", username=None, email=123)
except ValidationError as e:
    print(e)

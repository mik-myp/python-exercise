from db import engine
from intro_models import BaseNote, IntroBase
from sqlalchemy import inspect

try:
    IntroBase.metadata.create_all(engine, tables=[BaseNote.__table__])
    inspector = inspect(engine)
    print("当前表：", inspector.get_table_names())
finally:
    engine.dispose()

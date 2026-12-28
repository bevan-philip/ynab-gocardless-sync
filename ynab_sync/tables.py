"""The tables of the database. After changing one, generate a migration as the README describes."""

from datetime import date
from typing import Any, ClassVar, override

from sqlalchemy import Dialect, Integer, Text, TypeDecorator, text
from sqlalchemy.orm import DeclarativeBase, Mapped, MappedAsDataclass, mapped_column


# SQLAlchemy's own types for these are not allowed in STRICT tables
class IsoDate(TypeDecorator[date]):
    impl = Text
    cache_ok = True

    @override
    def process_bind_param(self, value: date | None, dialect: Dialect) -> str | None:
        return None if value is None else value.isoformat()

    @override
    def process_result_value(self, value: str | None, dialect: Dialect) -> date | None:
        return None if value is None else date.fromisoformat(value)


class IntegerBool(TypeDecorator[bool]):
    impl = Integer
    cache_ok = True

    @override
    def process_bind_param(self, value: bool | None, dialect: Dialect) -> int | None:
        return None if value is None else int(value)

    @override
    def process_result_value(self, value: int | None, dialect: Dialect) -> bool | None:
        return None if value is None else bool(value)


class Base(MappedAsDataclass, DeclarativeBase, kw_only=True):
    type_annotation_map: ClassVar[dict[Any, Any]] = {bool: IntegerBool, date: IsoDate, str: Text}


class ImportedTransactionRow(Base):
    __tablename__ = "imported_transaction"
    __table_args__ = ({"sqlite_strict": True},)

    ynab_account_id: Mapped[str] = mapped_column(primary_key=True)
    import_id: Mapped[str] = mapped_column(primary_key=True)
    date: Mapped[date]
    amount: Mapped[int]
    payee: Mapped[str]
    bank_id: Mapped[str | None]
    bank_account_id: Mapped[str]
    removed: Mapped[bool]
    replaced: Mapped[bool] = mapped_column(server_default=text("0"))

lazy from io import BytesIO

lazy import pandas as pd

lazy from config.config import config
lazy from models.operator_config import OperatorConfig
lazy from services.redis_service import (
    create_table_record,
    get_table_record,
    get_table_records,
    update_table_record,
)
lazy from utils.minio_connection import MinioStorage


def _id_sort_key(record: dict) -> tuple[int, int | str]:
    value = record.get("id")
    if value in (None, ""):
        return (2, "")
    try:
        return (0, int(value))
    except (TypeError, ValueError):
        return (1, str(value).casefold())


def get_operator(operator_name: str) -> OperatorConfig:
    operator = get_table_record("operator", operator_name, db_backed=False)
    return OperatorConfig(**operator) if operator else None


def update_operator() -> None:
    minio = MinioStorage()
    operator_data = minio.file_download_to_memory(f"{config.s3_base_path}/operator.xlsx")
    if operator_data is None:
        return
    operators = pd.read_excel(BytesIO(operator_data))
    operators = operators.fillna("")
    operators = [OperatorConfig(**row.to_dict()) for _, row in operators.iterrows()]
    for operator in operators:
        existing = get_table_record("operator", operator.operator, db_backed=False)
        if existing:
            update_table_record(
                "operator",
                operator.to_dict(),
                {"operator": operator.operator},
                redis_id="operator",
                db_backed=False,
            )
        else:
            create_table_record("operator", operator.to_dict(), redis_id="operator", db_backed=False)


def get_all_operators() -> list[OperatorConfig]:
    operators = get_table_records("operator", db_backed=False)
    operators = sorted(operators, key=_id_sort_key) if operators else []
    return [OperatorConfig(**operator) for operator in operators]

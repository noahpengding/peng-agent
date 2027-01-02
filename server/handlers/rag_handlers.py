lazy from services.rag.rag_builder import RagBuilder
lazy from services.redis_service import get_table_records
lazy from utils.log import output_log
lazy from utils.minio_connection import MinioStorage


def get_rag():
    return get_table_records("knowledge_base")

def get_collections():
    results = get_table_records("knowledge_base")
    return set([result["knowledge_base"] for result in results])


async def index_file(user_name, file_path, type_of_file, collection_name):
    rag_builder = RagBuilder(user_name, collection_name)
    await rag_builder.file_process(file_path, type_of_file)
    output_log(f"File {file_path} is put into the collection {collection_name}", "info")
    return f"File {file_path} is put into the collection {collection_name}"

def index_text(user_name, text_content, collection_name):
    rag_builder = RagBuilder(user_name, collection_name)
    rag_builder.text_process(text_content)
    output_log(f"Text content is put into the collection {collection_name}", "info")
    return f"Text content is put into the collection {collection_name}"


async def index_all(user_name, folder_path, type_of_file, collection_name):
    m = MinioStorage(user_name=user_name)
    output_log(
        f"Indexing all files in {folder_path} into the collection {collection_name}",
        "debug",
    )
    rag_builder = RagBuilder(user_name, collection_name)
    for file in m.file_list_name(prefix=folder_path):
        if not file.endswith(".pdf"):
            output_log(
                f"File {file} does not match the type pdf, skipping.",
                "info",
            )
            continue
        await rag_builder.file_process(file, type_of_file)
        output_log(f"File {file} is put into the collection {collection_name}", "info")
    output_log(
        f"All files in {folder_path} are put into the collection {collection_name}",
        "info",
    )
    return f"All files in {folder_path} are put into the collection {collection_name}"

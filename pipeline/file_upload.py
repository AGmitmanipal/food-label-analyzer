def upload_file(file) -> str:
    from config import client

    content = file.file.read()
    file.file.seek(0)

    filename = file.filename or "upload"
    content_type = file.content_type or "application/octet-stream"
    upload = client.files.upload(
        file=(filename, content, content_type),
    )
    return upload.id


def delete_file(file_id: str) -> None:
    from config import client

    client.files.delete(file_id)
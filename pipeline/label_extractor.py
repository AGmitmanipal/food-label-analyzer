import json

from config import client, MODEL


def extract_label(file_id: str) -> dict:
    prompt = open("prompts/extraction_prompt.txt", "r", encoding="utf-8").read()

    message = client.beta.messages.create(
        model=MODEL,
        max_tokens=1500,
        betas=["files-api-2025-04-14"],
        messages=[
            {
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {"type": "file", "file_id": file_id},
                    },
                    {"type": "text", "text": prompt},
                ],
            }
        ],
    )

    text = "".join(
        block.text
        for block in message.content
        if getattr(block, "type", None) == "text"
    )

    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("The image could not be analyzed")

    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ValueError("The image could not be analyzed") from exc
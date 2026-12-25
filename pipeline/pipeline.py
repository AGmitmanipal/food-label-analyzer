from pipeline.image_validator import validate_image
from pipeline.file_upload import upload_file, delete_file
from pipeline.label_extractor import extract_label
from pipeline.nutrition_analyzer import analyze_nutrition


def run_pipeline(file):
    validate_image(file)
    file_id = upload_file(file)

    try:
        label = extract_label(file_id)

        result = analyze_nutrition(label)

        return result

    finally:
        delete_file(file_id)
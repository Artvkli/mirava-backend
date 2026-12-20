"""Document the common errors produced by DRF for these public routes."""


def add_errors(result, generator, request, public):
    for path, operations in result["paths"].items():
        for method, operation in operations.items():
            responses = operation["responses"]
            if "{slug}" in path:
                responses["404"] = {"description": "No published item has this slug."}
            if method == "post" or operation.get("parameters"):
                responses["400"] = {
                    "description": "Invalid input. JSON keys identify fields or non_field_errors. Malformed JSON returns detail."
                }
            if method == "post":
                responses["415"] = {"description": "Send a JSON request body."}
                responses["429"] = {"description": "Too many requests. Wait before retrying."}
    return result

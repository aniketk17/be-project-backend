from flask import current_app, request


def get_user_id():
    """
    Resolve user_id from request or fallback to default in development.
    """

    if current_app.config.get("USE_DEFAULT_USER", False):
        return current_app.config.get("DEFAULT_USER_ID")

    if request.is_json:
        data = request.get_json(silent=True) or {}
        if data.get("user_id"):
            return data.get("user_id")

    if "user_id" in request.form:
        return request.form.get("user_id")

    if "X-User-ID" in request.headers:
        return request.headers.get("X-User-ID")

    if "user_id" in request.args:
        return request.args.get("user_id")

    return None
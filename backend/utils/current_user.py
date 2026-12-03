# Pirate Market - who is making this request
# Added by Aniya Hopson 12/2/26
# Every controller should get the user from here. It reads the Flask session, which the
# server signs with SECRET_KEY, so a user can't change it. The old code read X-User-Id and
# X-User-Role headers, which anyone can type in, so anyone could act as any user or as admin.

from flask import session


def get_session_user():
    """Returns {"id": <user id>, "role": <role>} for the logged-in user, or None if nobody is."""
    user_id = session.get("user_id")
    if not user_id:
        return None
    return {"id": int(user_id), "role": session.get("role", "user")}
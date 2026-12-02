import os
import logging

logger = logging.getLogger(__name__)

def get_response(message, result, status_code):
    _ = {
        "message": message,
        "result": result,
        "status_code": status_code
    }
    return _

def super_admin_create():
    from models import db
    from models.user import User
    from models.type import Type

    all_type = Type.query.filter_by(title="ALL").first()
    if not all_type:
        all_type = Type("ALL", "All courses are available to view.")
        db.session.add(all_type)
        db.session.commit()
        logger.info("Created ALL type")

    # Super admin ma'lumotlari environment orqali beriladi.
    # SUPER_ADMIN_PASSWORD berilmasa, super admin avtomatik yaratilmaydi.
    password = os.getenv("SUPER_ADMIN_PASSWORD")
    if not password:
        return None

    username = os.getenv("SUPER_ADMIN_USERNAME", "akbarov504")
    phone_number = os.getenv("SUPER_ADMIN_PHONE", "+998909380018")
    full_name = os.getenv("SUPER_ADMIN_FULL_NAME", "Akbarov Akbar")

    found_user = User.query.filter_by(username=username).first()
    if not found_user:
        super_admin = User(full_name, phone_number, username, password, "ADMIN", 9999, all_type.id)
        db.session.add(super_admin)
        db.session.commit()
        logger.info("Created super admin %s", username)

    return None

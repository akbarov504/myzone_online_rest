from models import db
from flask import Blueprint
from utils.utils import get_response
from utils.decorators import role_required
from flask_bcrypt import generate_password_hash
from flask_jwt_extended import get_jwt_identity
from flask_restful import Api, Resource, reqparse

from models.user import User
from models.course import Course
from models.lesson import Lesson
from models.course_save import CourseSave
from models.course_module import CourseModule
from models.support_ticket import SupportTicket
from models.lesson_student import LessonStudent
from models.meeting_lesson import MeetingLesson
from models.support_message import SupportMessage
from models.notification_user import NotificationUser
from models.module_test_progress import ModuleTestProgress
from models.lesson_test_progress import LessonTestProgress
from models.user_payment import UserPayment

user_create_parse = reqparse.RequestParser()
user_create_parse.add_argument("full_name", type=str, required=True, help="Full Name cannot be blank")
user_create_parse.add_argument("phone_number", type=str, required=True, help="Phone Number cannot be blank")
user_create_parse.add_argument("username", type=str, required=True, help="Username cannot be blank")
user_create_parse.add_argument("password", type=str, required=True, help="Password cannot be blank")
user_create_parse.add_argument("role", type=str, required=True, help="Role cannot be blank")
user_create_parse.add_argument("active_term", type=int, required=True, help="Active Term cannot be blank")
user_create_parse.add_argument("type_id", type=int, required=True, help="Type ID cannot be blank")
user_create_parse.add_argument("access", type=bool)
user_create_parse.add_argument("open_lesson_count", type=int)
user_create_parse.add_argument("discount", type=float)

user_update_parse = reqparse.RequestParser()
user_update_parse.add_argument("full_name", type=str)
user_update_parse.add_argument("phone_number", type=str)
user_update_parse.add_argument("username", type=str)
user_update_parse.add_argument("password", type=str)
user_update_parse.add_argument("role", type=str)
user_update_parse.add_argument("active_term", type=int)
user_update_parse.add_argument("type_id", type=int)
user_update_parse.add_argument("is_active", type=bool)
user_update_parse.add_argument("open_lesson_count", type=int)

VALID_ROLES = ("ADMIN", "TEACHER", "STUDENT", "SUPPORT", "OPERATOR")
STAFF_ROLES = ("ADMIN", "OPERATOR")

def _current_user():
    return User.query.filter_by(username=get_jwt_identity()).first()

user_bp = Blueprint("user", __name__, url_prefix="/api/user")
api = Api(user_bp)

class UserResource(Resource):    

    @role_required(["ADMIN", "TEACHER", "STUDENT", "SUPPORT", "OPERATOR"])
    def get(self, user_id):
        """User Get API
        Path - /api/user/<user_id>
        Method - GET
        ---
        consumes: application/json
        parameters:
            - in: header
              name: Authorization
              type: string
              required: true
              description: Bearer token for authentication

            - name: user_id
              in: path
              type: integer
              required: true
              description: Enter User ID
        responses:
            200:
                description: Return a User
            404:
                description: User not found
        """
        user = User.query.filter_by(id=user_id).first()
        if not user:
            return get_response("User not found", None, 404), 404

        current_user = _current_user()
        if current_user.role == "STUDENT" and current_user.id != user.id:
            return get_response("Permission denied", None, 403), 403
        
        open_lesson_count = 1
        found_lesson_test_progress = LessonTestProgress.query.filter_by(student_id=user.id, is_completed=False).first()

        if found_lesson_test_progress is not None:
            open_lesson_count = found_lesson_test_progress.lesson_id - 1

        result = User.to_dict(user)
        result["open_lesson_count"] = open_lesson_count
        
        return get_response("User successfully found", result, 200), 200

    @role_required(["ADMIN", "OPERATOR"])
    def delete(self, user_id):
        """User Delete API
        Path - /api/user/<user_id>
        Method - DELETE
        ---
        consumes: application/json
        parameters:
            - in: header
              name: Authorization
              type: string
              required: true
              description: Bearer token for authentication
              
            - name: user_id
              in: path
              type: integer
              required: true
              description: Enter User ID
        responses:
            200:
                description: Delete a User
            404:
                description: User not found
        """
        user = User.query.filter_by(id=user_id).first()
        if not user:
            return get_response("User not found", None, 404), 404
        
        course_save_list = CourseSave.query.filter_by(user_id=user.id).all()
        for course_save in course_save_list:
            db.session.delete(course_save)

        lesson_student_list = LessonStudent.query.filter_by(student_id=user.id).all()
        for lesson_student in lesson_student_list:
            db.session.delete(lesson_student)

        lesson_test_progress_list = LessonTestProgress.query.filter_by(student_id=user.id).all()
        for lesson_test_progress in lesson_test_progress_list:
            db.session.delete(lesson_test_progress)
        
        meeting_lesson_list = MeetingLesson.query.filter_by(teacher_id=user.id).all()
        for meeting_lesson in meeting_lesson_list:
            db.session.delete(meeting_lesson)

        support_message_list = SupportMessage.query.filter_by(sender_id=user.id).all()
        for support_message in support_message_list:
            db.session.delete(support_message)

        support_ticket_list = SupportTicket.query.filter_by(student_id=user.id).all()
        for support_ticket in support_ticket_list:
            db.session.delete(support_ticket)
        
        notification_user_list = NotificationUser.query.filter_by(user_id=user.id).all()
        for notification_user in notification_user_list:
            db.session.delete(notification_user)
        
        db.session.delete(user)
        db.session.commit()
        return get_response("Successfully deleted user", None, 200), 200
    
    @role_required(["ADMIN", "TEACHER", "STUDENT", "SUPPORT", "OPERATOR"])
    def patch(self, user_id):
        """User Update API
        Path - /api/user/<user_id>
        Method - PATCH
        ---
        consumes: application/json
        parameters:
            - in: header
              name: Authorization
              type: string
              required: true
              description: Bearer token for authentication

            - name: user_id
              in: path
              type: integer
              required: true
              description: Enter User ID

            - name: body
              in: body
              required: true
              schema:
                type: object
                properties:
                    full_name: 
                        type: string
                    phone_number:
                        type: string
                    username:
                        type: string
                    password:
                        type: string
                    role:
                        type: string
                    active_term:
                        type: integer
                    type_id:
                        type: integer
                    is_active:
                        type: boolean
                    open_lesson_count:
                        type: integer
        responses:
            200:
                description: Successfully updated user
            404:
                description: User not found
        """
        found_user = User.query.filter_by(id=user_id).first()
        if not found_user:
            return get_response("User not found", None, 404), 404

        current_user = _current_user()
        is_staff = current_user.role in STAFF_ROLES
        if not is_staff and current_user.id != found_user.id:
            return get_response("Permission denied", None, 403), 403
        
        data = user_update_parse.parse_args()
        full_name = data.get('full_name', None)
        phone_number = data.get('phone_number', None)
        username = data.get('username', None)
        password = data.get('password', None)
        role = data.get('role', None)
        active_term = data.get('active_term', None)
        type_id = data.get('type_id', None)
        is_active = data.get('is_active', None)
        open_lesson_count = data.get('open_lesson_count', None)

        # Oddiy user faqat o'z profilini (ism, telefon, username, parol) o'zgartira oladi
        if not is_staff and any(v is not None for v in (role, active_term, type_id, is_active, open_lesson_count)):
            return get_response("Permission denied", None, 403), 403

        if role is not None:
            if role not in VALID_ROLES:
                return get_response("Invalid role", None, 400), 400
            if (role == "ADMIN" or found_user.role == "ADMIN") and current_user.role != "ADMIN":
                return get_response("Permission denied", None, 403), 403

        if phone_number is not None and phone_number != found_user.phone_number:
            if User.query.filter(User.phone_number == phone_number, User.id != found_user.id).first():
                return get_response("Phone Number already exists", None, 400), 400
        if username is not None and username != found_user.username:
            if User.query.filter(User.username == username, User.id != found_user.id).first():
                return get_response("Username already exists", None, 400), 400

        if full_name is not None:
            found_user.full_name = full_name
        if phone_number is not None:
            found_user.phone_number = phone_number
        if username is not None:
            found_user.username = username
        if password is not None:
            found_user.password = generate_password_hash(password).decode("utf-8")
        if role is not None:
            found_user.role = role
        if active_term is not None:
            found_user.active_term = active_term
        if type_id is not None:
            found_user.type_id = type_id
        if is_active is not None:
            found_user.is_active = is_active
        if open_lesson_count is not None:
            found_lesson_test_progress = LessonTestProgress.query.filter_by(student_id=found_user.id, is_completed=False).first()
            if found_lesson_test_progress is not None:
                if open_lesson_count > found_lesson_test_progress.lesson_id - 1:
                    lesson_test_progress_list = LessonTestProgress.query.filter_by(student_id=found_user.id).all()
                    for lesson_test_progress in lesson_test_progress_list:
                        db.session.delete(lesson_test_progress)
                    
                    for i in range(2, open_lesson_count + 1):
                        if i == 38:
                            continue
                        else:
                            lesson = Lesson.query.filter_by(id=i, is_active=True).first()
                            if lesson is None:
                                continue

                            new_lesson_test_progress = LessonTestProgress(found_user.id, lesson.id, True, 9)
                            db.session.add(new_lesson_test_progress)
                        
                    new_lesson_test_progress_last = LessonTestProgress(found_user.id, open_lesson_count + 1, False, 0)
                    db.session.add(new_lesson_test_progress_last)

                    if open_lesson_count + 1 > 24:
                        new_module_test_progress = ModuleTestProgress(found_user.id, 6, True, 30)
                        db.session.add(new_module_test_progress) 

        db.session.commit()
        return get_response("Successfully updated user", None, 200), 200

class UserListCreateResource(Resource):
    decorators = [role_required(["ADMIN", "SUPPORT", "TEACHER", "OPERATOR"])]

    def get(self):
        """Student List API
        Path - /api/user
        Method - GET
        ---
        consumes: application/json
        parameters:
            - in: header
              name: Authorization
              type: string
              required: true
              description: Bearer token for authentication

        responses:
            200:
                description: Return Student List
        """
        user_list = User.query.order_by(User.created_at.desc()).all()
        result_user_list = [User.to_dict(user) for user in user_list]
        return get_response("Student List", result_user_list, 200), 200

    def post(self):
        """User Create API
        Path - /api/user
        Method - POST
        ---
        consumes: application/json
        parameters:
            - in: header
              name: Authorization
              type: string
              required: true
              description: Bearer token for authentication

            - name: body
              in: body
              required: true
              schema:
                type: object
                properties:
                    full_name: 
                        type: string
                    phone_number:
                        type: string
                    username:
                        type: string
                    password:
                        type: string
                    role:
                        type: string
                    active_term:
                        type: integer
                    type_id:
                        type: integer
                    access:
                        type: boolean
                    open_lesson_count:
                        type: integer
                required: [full_name, phone_number, username, password, role, active_term, type_id]
        responses:
            200:
                description: Return New User ID
            400:
                description: (Full Name, Phone Number, Username, Password, Role, Active Term or Type ID is Blank) or (Phone Number already taken or Username already taken)
        """
        data = user_create_parse.parse_args()
        full_name = data['full_name']
        phone_number = data['phone_number']
        username = data['username']
        password = data['password']
        role = data['role']
        active_term = data['active_term']
        type_id = data['type_id']
        access = data['access']
        open_lesson_count = data['open_lesson_count']
        discount = data.get('discount') or 0

        if role not in VALID_ROLES:
            return get_response("Invalid role", None, 400), 400

        # ADMIN rolini faqat ADMIN bera oladi; STUDENT dan boshqa rollarni ADMIN yoki OPERATOR
        current_user = _current_user()
        if role == "ADMIN" and current_user.role != "ADMIN":
            return get_response("Permission denied", None, 403), 403
        if role != "STUDENT" and current_user.role not in STAFF_ROLES:
            return get_response("Permission denied", None, 403), 403

        user = User.query.filter_by(phone_number=phone_number).first()
        if user:
            return get_response("Phone Number already exists", None, 400), 400
        
        user = User.query.filter_by(username=username).first()
        if user:
            return get_response("Username already exists", None, 400), 400
    
        new_user = User(full_name, phone_number, username, password, role, active_term, type_id)
        db.session.add(new_user)
        db.session.commit()

        if role == "STUDENT":
            base_price = 2_000_000
            calculated_price = base_price - (base_price * discount / 100)

            new_user_payment = UserPayment(
                user_id=new_user.id,
                full_name=new_user.full_name,
                phone_number=new_user.phone_number,
                username=new_user.username,
                role=new_user.role,
                active_term=new_user.active_term,
                type_id=new_user.type_id,
                is_active=new_user.is_active,
                profile_image=new_user.profile_image,
                discount=discount,
                course_price=calculated_price,
            )
            db.session.add(new_user_payment)
            db.session.commit()

            if access is not False:
                course_list = Course.query.filter_by(type_id=type_id, is_active=True).all()
                for course in course_list:
                    course_module = CourseModule.query.filter_by(course_id=course.id, order=1, is_active=True).first()
                    for i in range(2, 42):
                        if i == 38:
                            continue
                        else:
                            lesson = Lesson.query.filter_by(id=i, is_active=True).first()
                            if lesson is None:
                                continue

                            new_lesson_test_progress = LessonTestProgress(new_user.id, lesson.id, True, 9)
                            db.session.add(new_lesson_test_progress)
                    
                    new_lesson_test_progress_last = LessonTestProgress(new_user.id, 42, False, 0)
                    db.session.add(new_lesson_test_progress_last)

                    new_module_test_progress = ModuleTestProgress(new_user.id, 6, True, 30)
                    db.session.add(new_module_test_progress)
                    
                db.session.commit()
                return get_response("Successfully created user", new_user.id, 200), 200

            if access is False and open_lesson_count > 1:
                course_list = Course.query.filter_by(type_id=type_id, is_active=True).all()
                for course in course_list:
                    course_module = CourseModule.query.filter_by(course_id=course.id, order=1, is_active=True).first()
                    for i in range(2, open_lesson_count + 1):
                        if i == 38:
                            continue
                        else:
                            lesson = Lesson.query.filter_by(id=i, is_active=True).first()
                            if lesson is None:
                                continue

                            new_lesson_test_progress = LessonTestProgress(new_user.id, lesson.id, True, 9)
                            db.session.add(new_lesson_test_progress)
                    
                    new_lesson_test_progress_last = LessonTestProgress(new_user.id, open_lesson_count + 1, False, 0)
                    db.session.add(new_lesson_test_progress_last)
                    
                db.session.commit()
                return get_response("Successfully created user", new_user.id, 200), 200

            course_list = Course.query.filter_by(type_id=type_id, is_active=True).all()
            for course in course_list:
                course_module = CourseModule.query.filter_by(course_id=course.id, order=1, is_active=True).first()
                lesson = Lesson.query.filter_by(course_module_id=course_module.id, order=1, is_active=True).first()

                new_lesson_test_progress = LessonTestProgress(new_user.id, lesson.id, False, 0)
                db.session.add(new_lesson_test_progress)
                
            db.session.commit()

        return get_response("Successfully created user", new_user.id, 200), 200

class UserDetailResource(Resource):    
    @role_required(["ADMIN", "SUPPORT"])
    def get(self, user_id):
        """User Get Detail API
        Path - /api/user/detail/<user_id>
        Method - GET
        ---
        consumes: application/json
        parameters:
            - in: header
              name: Authorization
              type: string
              required: true
              description: Bearer token for authentication

            - name: user_id
              in: path
              type: integer
              required: true
              description: Enter User ID
        responses:
            200:
                description: Return a User
            404:
                description: User not found or Course not found
        """
        user = User.query.filter_by(id=user_id).first()
        if not user:
            return get_response("User not found", None, 404), 404

        found_course = Course.query.filter_by(type_id=user.type_id, is_active=True).first()
        if not found_course:
            return get_response("Course not found", None, 404), 404

        list_module_test_progress = ModuleTestProgress.query.filter_by(student_id=user.id, is_completed=True).all()
        list_lesson_test_progress = LessonTestProgress.query.filter_by(student_id=user.id).all()
        
        result = {
            "user": User.to_dict(user),
            "course": {
                "id": found_course.id,
                "title": found_course.title,
                "description": found_course.description
            },
            "module_test_progress": [ModuleTestProgress.to_dict(module_test_progress) for module_test_progress in list_module_test_progress],
            "lesson_test_progress": [LessonTestProgress.to_dict(lesson_test_progress) for lesson_test_progress in list_lesson_test_progress]
        }
        return get_response("User successfully found", result, 200), 200

api.add_resource(UserResource, "/<user_id>")
api.add_resource(UserListCreateResource, "/")
api.add_resource(UserDetailResource, "/detail/<user_id>")

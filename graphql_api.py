from typing import Annotated

import strawberry
from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from strawberry.dataloader import DataLoader
from strawberry.fastapi import BaseContext, GraphQLRouter
from strawberry.types import Info
from strawberry.extensions import QueryDepthLimiter

import services
from db import get_db
from models import Course, Enrollment, Student


class Context(BaseContext):
    def __init__(self, db: Session):
        super().__init__()
        self.db = db
        self.course_loader = DataLoader(load_fn=self.load_courses)
        self.student_loader = DataLoader(load_fn=self.load_students)
        self.enrollments_by_student_loader = DataLoader(
            load_fn=self.load_enrollments_by_student
        )

    async def load_courses(self, keys: list[str]) -> list[Course | None]:
        stmt = select(Course).where(Course.id.in_(keys))
        rows = {c.id: c for c in self.db.scalars(stmt).all()}
        return [rows.get(k) for k in keys]

    async def load_students(self, keys: list[int]) -> list[Student | None]:
        stmt = select(Student).where(Student.id.in_(keys))
        rows = {s.id: s for s in self.db.scalars(stmt).all()}
        return [rows.get(k) for k in keys]

    async def load_enrollments_by_student(
        self, keys: list[int]
    ) -> list[list[Enrollment]]:
        stmt = select(Enrollment).where(Enrollment.student_id.in_(keys))
        grouped: dict[int, list[Enrollment]] = {k: [] for k in keys}
        for e in self.db.scalars(stmt).all():
            grouped[e.student_id].append(e)
        return [grouped[k] for k in keys]


def get_context(db: Annotated[Session, Depends(get_db)]) -> Context:
    return Context(db)


@strawberry.type(name="Course")
class CourseType:
    id: strawberry.ID
    title: str
    description: str
    credits: int
    is_effective: bool
    likes: int
    level: str


@strawberry.type(name="Enrollment")
class EnrollmentType:
    id: strawberry.ID
    course_id: strawberry.ID
    student_id: int

    @strawberry.field
    async def course(self, info: Info) -> CourseType | None:
        return await info.context.course_loader.load(self.course_id)

    @strawberry.field
    async def student(self, info: Info) -> "StudentType | None":
        return await info.context.student_loader.load(self.student_id)


@strawberry.type(name="Student")
class StudentType:
    id: int
    name: str
    email: str

    @strawberry.field
    async def enrollments(self, info: Info) -> list[EnrollmentType]:
        return await info.context.enrollments_by_student_loader.load(self.id)


@strawberry.type
class Query:
    @strawberry.field
    def courses(
        self, info: Info, is_effective: bool | None = None, limit: int = 20
    ) -> list[CourseType]:
        stmt = select(Course).order_by(Course.likes.desc(), Course.id).limit(limit)
        if is_effective is not None:
            stmt = stmt.where(Course.is_effective == is_effective)
        return info.context.db.scalars(stmt).all()

    @strawberry.field
    def course(self, info: Info, id: strawberry.ID) -> CourseType | None:
        return info.context.db.get(Course, id)

    @strawberry.field
    def student(self, info: Info, id: int) -> StudentType | None:
        return info.context.db.get(Student, id)


@strawberry.type
class UserError:
    code: str
    message: str


@strawberry.type
class EnrollResult:
    enrollment: EnrollmentType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


@strawberry.type
class LikeResult:
    course: CourseType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


@strawberry.input
class EnrollInput:
    course_id: strawberry.ID
    student_id: int


@strawberry.type
class Mutation:
    @strawberry.mutation
    def enroll(self, info: Info, input: EnrollInput) -> EnrollResult:
        try:
            enrollment = services.enroll(info.context.db, input.course_id, input.student_id)
        except services.ServiceError as exc:
            return EnrollResult(user_errors=[UserError(code=exc.code, message=exc.message)])
        return EnrollResult(enrollment=enrollment)

    @strawberry.mutation
    def like_course(self, info: Info, course_id: strawberry.ID) -> LikeResult:
        try:
            course = services.like_course(info.context.db, course_id)
        except services.ServiceError as exc:
            return LikeResult(user_errors=[UserError(code=exc.code, message=exc.message)])
        return LikeResult(course=course)




schema = strawberry.Schema(
    query=Query,
    mutation=Mutation,
)
graphql_app = GraphQLRouter(schema, context_getter=get_context)
from typing import Annotated

import strawberry
from fastapi import Depends
from sqlalchemy import select
from sqlalchemy.orm import Session
from strawberry.fastapi import BaseContext, GraphQLRouter
from strawberry.types import Info

from db import get_db
from models import Course, Enrollment, Student


class Context(BaseContext):
    def __init__(self, db: Session):
        super().__init__()
        self.db = db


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
        return info.context.db.get(Course, self.course_id)

    @strawberry.field
    async def student(self, info: Info) -> "StudentType | None":
        return info.context.db.get(Student, self.student_id)


@strawberry.type(name="Student")
class StudentType:
    id: int
    name: str
    email: str

    @strawberry.field
    async def enrollments(self, info: Info) -> list[EnrollmentType]:
        stmt = select(Enrollment).where(Enrollment.student_id == self.id)
        return info.context.db.scalars(stmt).all()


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


schema = strawberry.Schema(query=Query)
graphql_app = GraphQLRouter(schema, context_getter=get_context)
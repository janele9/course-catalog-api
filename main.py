from typing import Annotated
import json
import re

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

import counter
import problem
import services
from db import get_db
from graphql_api import graphql_app
from models import Course, Enrollment, Student
from schemas import (
    CourseOut, CourseStats, EnrollmentDetail, EnrollmentIn,
    EnrollmentOut, StudentIn, StudentOut,
)

app = FastAPI(title="Course Catalog API")

problem.install(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

SessionDep = Annotated[Session, Depends(get_db)]

app.include_router(graphql_app, prefix="/graphql")

@app.middleware("http")
async def count_sql(request: Request, call_next):
    counter.counter.count = 0
    response = await call_next(request)
    response.headers["X-SQL-Queries"] = str(counter.counter.count)
    return response

@app.middleware("http")
async def graphql_protection(request: Request, call_next):
    if request.url.path == "/graphql" and request.method == "POST":
        body = await request.body()
        if body:
            try:
                data = json.loads(body)
                query_text = data.get("query", "")
                
                # 1. Защита от слишком больших запросов
                if len(query_text) > 2000:
                    return JSONResponse({"errors": [{"message": "Query is too long"}]}, status_code=400)
                
                # 2. Защита от глубокой вложенности (считаем только в тексте запроса)
                if query_text.count("{") > 5:
                    return JSONResponse({"errors": [{"message": "Query is too deep"}]}, status_code=400)
                
                # 3. Защита от большого количества алиасов
                aliases = re.findall(r'\b[a-zA-Z0-9_]+\s*:', query_text)
                if len(aliases) > 10:
                    return JSONResponse({"errors": [{"message": "Too many aliases"}]}, status_code=400)
            except json.JSONDecodeError:
                pass
    
    return await call_next(request)


def pagination(page: int = 1, page_size: int = 20):
    return {"offset": (page - 1) * page_size, "limit": page_size}


@app.get("/")
def read_root():
    return {"message": "Course Catalog API is running"}


@app.get("/courses", response_model=list[CourseOut])
def list_courses(
    db: SessionDep,
    is_effective: bool | None = None,
    level: str | None = None,
    sort: str = "popular",
    p: dict = Depends(pagination),
):
    stmt = select(Course)
    if is_effective is not None:
        stmt = stmt.where(Course.is_effective == is_effective)
    if level is not None:
        stmt = stmt.where(Course.level == level)
    if sort == "title":
        stmt = stmt.order_by(Course.title)
    else:
        stmt = stmt.order_by(Course.likes.desc(), Course.id)
    stmt = stmt.limit(p["limit"]).offset(p["offset"])
    return db.scalars(stmt).all()


@app.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, db: SessionDep):
    course = db.get(Course, course_id)
    if course is None:
        raise services.ServiceError("COURSE_NOT_FOUND", "Course not found")
    return course


@app.post("/courses/{course_id}/like", response_model=CourseOut)
def like_course(course_id: str, db: SessionDep):
    return services.like_course(db, course_id)


@app.post("/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentIn, db: SessionDep):
    return services.create_student(db, data.name, data.email)


@app.post("/enrollments", response_model=EnrollmentOut, status_code=201)
def create_enrollment(data: EnrollmentIn, db: SessionDep):
    return services.enroll(db, data.course_id, data.student_id)


@app.get("/enrollments", response_model=list[EnrollmentDetail])
def list_enrollments(db: SessionDep):
    stmt = (
        select(
            Enrollment.id,
            Enrollment.course_id,
            Course.title.label("course_title"),
            Enrollment.student_id,
            Student.name.label("student_name"),
            Enrollment.enrolled_at,
        )
        .join(Enrollment.course)
        .join(Enrollment.student)
        .order_by(Enrollment.id)
    )
    return db.execute(stmt).all()


@app.get("/stats/courses", response_model=list[CourseStats])
def course_stats(db: SessionDep):
    stmt = (
        select(
            Course.id.label("course_id"),
            func.count(Enrollment.id).label("enrolled"),
        )
        .outerjoin(Course.enrollments)
        .group_by(Course.id)
        .order_by(func.count(Enrollment.id).desc(), Course.id)
    )
    return db.execute(stmt).all()
from fastapi import APIRouter, Request, Response

from app.domain.models import Status, Task, TaskIn, TaskPatch

router = APIRouter()


@router.get("/tasks", response_model=list[Task])
def list_tasks(request: Request, status: Status | None = None) -> list[Task]:
    return request.app.state.tasks.list_tasks(status)


@router.post("/tasks", response_model=Task, status_code=201)
def create_task(body: TaskIn, request: Request) -> Task:
    return request.app.state.tasks.create(body)


@router.patch("/tasks/{task_id}", response_model=Task)
def update_task(task_id: str, body: TaskPatch, request: Request) -> Task:
    return request.app.state.tasks.update(task_id, body)


@router.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: str, request: Request) -> Response:
    request.app.state.tasks.delete(task_id)
    return Response(status_code=204)

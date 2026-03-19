from fastapi import APIRouter

router = APIRouter(
    prefix="/users",
    tags=["users"],
    responses={404: {"description": "Not found"}},
)

fake_users_db = {
    "rick": {"username": "rick"},
    "morty": {"username": "morty"},
}


@router.get("/")
async def read_users():
    return [{"username": user} for user in fake_users_db]


@router.get("/me")
async def read_user_me():
    return {"username": "currentuser"}


@router.get("/{username}")
async def read_user(username: str):
    if username not in fake_users_db:
        return {"username": username}
    return fake_users_db[username]

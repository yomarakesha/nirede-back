from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile, status
from pydantic import BaseModel

from app.deps import AdminUser, CurrentUser, SellerUser
from app.storage import Storage, get_storage, save_image, save_video

admin_router = APIRouter(prefix="/admin/uploads", tags=["admin: uploads"])
# Uploads from the app. Images: any signed-in user (the logo and photos of "Добавить магазин"
# go up before approval). Video: sellers only. The path keeps its old /seller prefix.
app_router = APIRouter(prefix="/seller/uploads", tags=["seller"])

StorageDep = Annotated[Storage, Depends(get_storage)]


class UploadOut(BaseModel):
    path: str
    url: str


async def _upload(file: UploadFile, storage: Storage) -> UploadOut:
    path = await save_image(file, storage)
    return UploadOut(path=path, url=storage.url(path))


async def _upload_video(file: UploadFile, storage: Storage) -> UploadOut:
    path = await save_video(file, storage)
    return UploadOut(path=path, url=storage.url(path))


@admin_router.post("", status_code=status.HTTP_201_CREATED)
async def admin_upload(file: UploadFile, _: AdminUser, storage: StorageDep) -> UploadOut:
    return await _upload(file, storage)


@app_router.post("", status_code=status.HTTP_201_CREATED)
async def seller_upload(file: UploadFile, _: CurrentUser, storage: StorageDep) -> UploadOut:
    return await _upload(file, storage)


@admin_router.post("/video", status_code=status.HTTP_201_CREATED)
async def admin_upload_video(file: UploadFile, _: AdminUser, storage: StorageDep) -> UploadOut:
    """MP4, WebM or MOV up to 50 MB, for the shop gallery (`photos`)."""
    return await _upload_video(file, storage)


@app_router.post("/video", status_code=status.HTTP_201_CREATED)
async def seller_upload_video(file: UploadFile, _: SellerUser, storage: StorageDep) -> UploadOut:
    """MP4, WebM or MOV up to 50 MB, for the shop gallery (`photos`)."""
    return await _upload_video(file, storage)

import os
import shutil

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import get_db
from app.deps import get_current_user
from app.models import User, Dataset
from app.schemas import DatasetListItem, DatasetDetail
from app.storage import save_upload_file, validate_extension
from app.tasks import process_dataset_task, generate_insights_task

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("", response_model=DatasetDetail, status_code=201)
async def upload_dataset(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    if current_user.plan == "free":
        count_result = await db.execute(
            select(func.count()).select_from(Dataset).where(Dataset.user_id == current_user.id)
        )
        if count_result.scalar_one() >= settings.max_free_datasets:
            raise HTTPException(
                status_code=403,
                detail=f"Free plan allows up to {settings.max_free_datasets} datasets. Upgrade to add more.",
            )

    try:
        validate_extension(file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    dataset = Dataset(
        user_id=current_user.id,
        name=os.path.splitext(file.filename)[0],
        original_filename=file.filename,
        storage_path="",  # set below once we know the dataset id
        status="pending",
    )
    db.add(dataset)
    await db.flush()  # assigns dataset.id without committing yet

    try:
        path = await save_upload_file(dataset.id, file)
    except ValueError as e:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(e))

    dataset.storage_path = path
    await db.commit()
    await db.refresh(dataset)

    process_dataset_task.delay(dataset.id)

    return DatasetDetail.model_validate(dataset)


@router.get("", response_model=list[DatasetListItem])
async def list_datasets(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Dataset).where(Dataset.user_id == current_user.id).order_by(Dataset.created_at.desc())
    )
    return result.scalars().all()


@router.get("/{dataset_id}", response_model=DatasetDetail)
async def get_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    dataset = await _get_owned_dataset(dataset_id, current_user, db)
    return DatasetDetail.model_validate(dataset)


@router.delete("/{dataset_id}", status_code=204)
async def delete_dataset(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    dataset = await _get_owned_dataset(dataset_id, current_user, db)
    dataset_dir = os.path.dirname(dataset.storage_path) if dataset.storage_path else None
    await db.delete(dataset)
    await db.commit()
    if dataset_dir and os.path.isdir(dataset_dir):
        shutil.rmtree(dataset_dir, ignore_errors=True)


@router.post("/{dataset_id}/insights", response_model=DatasetDetail)
async def generate_insights_endpoint(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    dataset = await _get_owned_dataset(dataset_id, current_user, db)
    if dataset.status != "ready":
        raise HTTPException(status_code=409, detail="Dataset isn't finished processing yet.")

    dataset.insights_status = "generating"
    await db.commit()
    await db.refresh(dataset)

    generate_insights_task.delay(dataset.id)

    return DatasetDetail.model_validate(dataset)


async def _get_owned_dataset(dataset_id: str, current_user: User, db: AsyncSession) -> Dataset:
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if dataset is None or dataset.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Dataset not found.")
    return dataset

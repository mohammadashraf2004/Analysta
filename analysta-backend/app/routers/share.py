import secrets
import string

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.deps import get_current_user
from app.models import User, Dataset
from app.schemas import ShareOut, DatasetDetail

router = APIRouter(tags=["share"])


def _generate_code(length: int = 6) -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(alphabet) for _ in range(length))


@router.post("/datasets/{dataset_id}/share", response_model=ShareOut)
async def create_share_link(
    dataset_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Dataset).where(Dataset.id == dataset_id))
    dataset = result.scalar_one_or_none()
    if dataset is None or dataset.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Dataset not found.")

    if not dataset.share_code:
        # Guard against the rare collision; retry a few times.
        for _ in range(5):
            code = _generate_code()
            existing = await db.execute(select(Dataset).where(Dataset.share_code == code))
            if not existing.scalar_one_or_none():
                dataset.share_code = code
                break
        else:
            raise HTTPException(status_code=500, detail="Could not generate a unique share code, try again.")
        await db.commit()

    return ShareOut(share_code=dataset.share_code)


@router.get("/share/{code}", response_model=DatasetDetail)
async def get_shared_dataset(code: str, db: AsyncSession = Depends(get_db)):
    """Public endpoint — no auth. Anyone with the code can view a read-only analysis."""
    result = await db.execute(select(Dataset).where(Dataset.share_code == code.upper()))
    dataset = result.scalar_one_or_none()
    if dataset is None:
        raise HTTPException(status_code=404, detail="No shared analysis found for that code.")
    return DatasetDetail.model_validate(dataset)

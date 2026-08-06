from app.celery_app import celery_app
from app.database import SessionLocalSync
from app.models import Dataset
from app.profiling import load_dataframe, profile_dataset
from app.ai_insights import generate_insights


@celery_app.task(name="app.tasks.process_dataset_task", bind=True, max_retries=1)
def process_dataset_task(self, dataset_id: str):
    """
    Runs off the request path: loads the uploaded file, profiles every column,
    and writes the result back onto the Dataset row. Uses a sync SQLAlchemy
    session since Celery workers aren't async.
    """
    db = SessionLocalSync()
    try:
        dataset = db.get(Dataset, dataset_id)
        if dataset is None:
            return

        dataset.status = "processing"
        db.commit()

        try:
            df = load_dataframe(dataset.storage_path)
            if df.empty or len(df.columns) == 0:
                raise ValueError("No data rows found in that file.")

            profile = profile_dataset(df)
            dataset.row_count = profile["row_count"]
            dataset.col_count = len(profile["columns"])
            dataset.profile = profile
            dataset.status = "ready"
            dataset.error_message = None
        except Exception as e:
            dataset.status = "failed"
            dataset.error_message = str(e)[:500]

        db.commit()
    finally:
        db.close()


@celery_app.task(name="app.tasks.generate_insights_task", bind=True, max_retries=1)
def generate_insights_task(self, dataset_id: str):
    """
    Calls the Claude API with the dataset's statistical summary and stores
    the resulting narrative insights.
    """
    db = SessionLocalSync()
    try:
        dataset = db.get(Dataset, dataset_id)
        if dataset is None or not dataset.profile:
            return

        dataset.insights_status = "generating"
        db.commit()

        try:
            insights = generate_insights(dataset.profile)
            dataset.insights = insights
            dataset.insights_status = "ready"
        except Exception as e:
            dataset.insights_status = "failed"
            dataset.error_message = str(e)[:500]

        db.commit()
    finally:
        db.close()

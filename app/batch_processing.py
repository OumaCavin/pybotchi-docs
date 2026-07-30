# =============================================================================
# PyBotchi - Batch Processing
# Author: Cavin Otieno
# =============================================================================

import os
import logging
from typing import List, Optional, Dict, Any, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
import asyncio
import uuid

from fastapi import UploadFile

logger = logging.getLogger(__name__)


# =============================================================================
# Batch Status
# =============================================================================

class BatchStatus(str, Enum):
    """Status of a batch operation."""

    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"  # Some items failed


# =============================================================================
# Batch Item
# =============================================================================

@dataclass
class BatchItem:
    """A single item in a batch operation."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    data: Any = None
    status: BatchStatus = BatchStatus.PENDING
    result: Any = None
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "status": self.status.value if isinstance(self.status, BatchStatus) else self.status,
            "result": self.result,
            "error": self.error,
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }


# =============================================================================
# Batch Job
# =============================================================================

@dataclass
class BatchJob:
    """A batch processing job."""

    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    items: List[BatchItem] = field(default_factory=list)
    status: BatchStatus = BatchStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    # Configuration
    max_workers: int = 4
    timeout_per_item: int = 300  # seconds

    def to_dict(self) -> Dict:
        """Convert to dictionary."""
        return {
            "id": self.id,
            "status": self.status.value if isinstance(self.status, BatchStatus) else self.status,
            "total_items": len(self.items),
            "completed_items": sum(1 for i in self.items if i.status == BatchStatus.COMPLETED),
            "failed_items": sum(1 for i in self.items if i.status == BatchStatus.FAILED),
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }

    def get_results(self) -> List[Dict]:
        """Get results for all items."""
        return [item.to_dict() for item in self.items]


# =============================================================================
# Batch Processor
# =============================================================================

class BatchProcessor:
    """
    Processes batch operations with concurrency control.
    Supports file uploads, data processing, and custom operations.
    """

    def __init__(self):
        self.jobs: Dict[str, BatchJob] = {}
        self.executor: Optional[ThreadPoolExecutor] = None

    def initialize(self, max_workers: int = 4):
        """Initialize the batch processor."""
        self.executor = ThreadPoolExecutor(max_workers=max_workers)
        logger.info(f"Batch processor initialized with {max_workers} workers")

    def shutdown(self):
        """Shutdown the batch processor."""
        if self.executor:
            self.executor.shutdown(wait=True)
            logger.info("Batch processor shutdown")

    def create_job(
        self,
        items_data: List[Any],
        max_workers: int = 4
    ) -> BatchJob:
        """
        Create a new batch job.

        Args:
            items_data: List of data items to process
            max_workers: Maximum concurrent workers

        Returns:
            The created BatchJob
        """
        job = BatchJob(
            items=[BatchItem(data=data) for data in items_data],
            max_workers=max_workers
        )
        self.jobs[job.id] = job
        logger.info(f"Created batch job {job.id} with {len(items_data)} items")
        return job

    async def process_job(
        self,
        job_id: str,
        processor: Callable,
        on_progress: Optional[Callable] = None
    ) -> BatchJob:
        """
        Process a batch job.

        Args:
            job_id: The job ID
            processor: Async function to process each item
            on_progress: Optional callback for progress updates

        Returns:
            The completed BatchJob
        """
        job = self.jobs.get(job_id)
        if not job:
            raise ValueError(f"Job {job_id} not found")

        job.status = BatchStatus.PROCESSING
        job.started_at = datetime.now(timezone.utc)

        loop = asyncio.get_event_loop()
        completed = 0
        total = len(job.items)

        # Process items concurrently
        futures = []
        for item in job.items:
            item.status = BatchStatus.PROCESSING
            item.started_at = datetime.now(timezone.utc)

            future = loop.run_in_executor(
                self.executor,
                self._process_item_sync,
                item,
                processor
            )
            futures.append((item.id, future))

        # Wait for all to complete
        for item_id, future in futures:
            try:
                await future
                completed += 1

                if on_progress:
                    await on_progress(job_id, completed, total)

            except Exception as e:
                logger.error(f"Error processing item {item_id}: {e}")

        # Update job status
        job.completed_at = datetime.now(timezone.utc)
        failed_count = sum(1 for i in job.items if i.status == BatchStatus.FAILED)

        if failed_count == 0:
            job.status = BatchStatus.COMPLETED
        elif failed_count == len(job.items):
            job.status = BatchStatus.FAILED
        else:
            job.status = BatchStatus.PARTIAL

        logger.info(f"Batch job {job_id} completed with status {job.status.value}")
        return job

    def _process_item_sync(self, item: BatchItem, processor: Callable):
        """Process a single item synchronously."""
        try:
            # Run async processor in event loop
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            try:
                if asyncio.iscoroutinefunction(processor):
                    item.result = loop.run_until_complete(processor(item.data))
                else:
                    item.result = processor(item.data)
                item.status = BatchStatus.COMPLETED
            finally:
                loop.close()

        except Exception as e:
            item.status = BatchStatus.FAILED
            item.error = str(e)
            logger.error(f"Item {item.id} failed: {e}")

        item.completed_at = datetime.now(timezone.utc)

    def get_job(self, job_id: str) -> Optional[BatchJob]:
        """Get a job by ID."""
        return self.jobs.get(job_id)

    def get_job_status(self, job_id: str) -> Optional[Dict]:
        """Get job status summary."""
        job = self.jobs.get(job_id)
        if not job:
            return None

        return {
            "id": job.id,
            "status": job.status.value if isinstance(job.status, BatchStatus) else job.status,
            "total": len(job.items),
            "completed": sum(1 for i in job.items if i.status == BatchStatus.COMPLETED),
            "failed": sum(1 for i in job.items if i.status == BatchStatus.FAILED),
            "pending": sum(1 for i in job.items if i.status == BatchStatus.PENDING),
            "processing": sum(1 for i in job.items if i.status == BatchStatus.PROCESSING)
        }

    def cancel_job(self, job_id: str) -> bool:
        """Cancel a pending job."""
        job = self.jobs.get(job_id)
        if not job:
            return False

        if job.status == BatchStatus.PROCESSING:
            # Can't cancel mid-processing easily
            return False

        for item in job.items:
            if item.status == BatchStatus.PENDING:
                item.status = BatchStatus.FAILED
                item.error = "Cancelled by user"

        job.status = BatchStatus.FAILED
        return True

    def cleanup_old_jobs(self, max_age_hours: int = 24):
        """Remove old completed jobs."""
        now = datetime.now(timezone.utc)
        to_remove = []

        for job_id, job in self.jobs.items():
            age = (now - job.created_at).total_seconds() / 3600
            if age > max_age_hours and job.status in [
                BatchStatus.COMPLETED,
                BatchStatus.FAILED
            ]:
                to_remove.append(job_id)

        for job_id in to_remove:
            del self.jobs[job_id]

        if to_remove:
            logger.info(f"Cleaned up {len(to_remove)} old jobs")


# =============================================================================
# File Batch Processor
# =============================================================================

class FileBatchProcessor:
    """
    Specialized batch processor for file uploads.
    Handles multiple files concurrently.
    """

    def __init__(self, max_workers: int = 4):
        self.processor = BatchProcessor()
        self.processor.initialize(max_workers)

    def create_file_job(self, files: List[UploadFile]) -> BatchJob:
        """Create a batch job from file uploads."""
        # Store file info for processing
        file_data = []
        for f in files:
            file_data.append({
                "filename": f.filename,
                "content_type": f.content_type,
                "size": f.size
            })

        return self.processor.create_job(file_data)

    async def process_files(
        self,
        files: List[UploadFile],
        processor: Callable,
        on_progress: Optional[Callable] = None
    ) -> BatchJob:
        """
        Process multiple files concurrently.

        Args:
            files: List of uploaded files
            processor: Async function to process each file
            on_progress: Optional progress callback

        Returns:
            Completed BatchJob with results
        """
        job = self.create_file_job(files)
        return await self.processor.process_job(job.id, processor, on_progress)


# =============================================================================
# Global Batch Processor Instance
# =============================================================================

_batch_processor: Optional[BatchProcessor] = None


def get_batch_processor() -> BatchProcessor:
    """Get or create the global batch processor."""
    global _batch_processor

    if _batch_processor is None:
        _batch_processor = BatchProcessor()
        _batch_processor.initialize()

    return _batch_processor


def shutdown_batch_processor():
    """Shutdown the global batch processor."""
    global _batch_processor

    if _batch_processor:
        _batch_processor.shutdown()
        _batch_processor = None

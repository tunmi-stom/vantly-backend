import asyncio
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, update
from typing import Dict, Set
from app.core.config import settings
from app.core.logging import logger
from app.core.database.db_config import engine
from app.models.research_execution_model import ResearchExecution
from app.models.user import User
from app.models.research_models import ResearchRequestModel
from app.utils.enums import ExecutionStatus, Subs
class ResearchExecutionManager:
    def __init__(self, session_factory: sessionmaker):
        # Database session factory
        self.session_factory = session_factory

        # Manager state
        self.is_running: bool = False

        # Execution tracking
        self.active_executions: Dict[int, Set[int]] = {}
        self.worker_tasks: Dict[int, asyncio.Task] = {}

        # Subscription concurrency limits
        self.subscription_limits = {
            "FREE": 1,       # Proposed starting value
            "PREMIUM": 3,
            "PRO": 5         # Future implementation
        }

        # Initialise Scheduler Task for schedule_execution() function
        self.scheduler_task = None
        
    async def start(self):
        # Check whether manager is running
        if self.is_running:
            logger.warning("Research Execution Manager already running.")
            return
        
        # Handle the incomplete/pending/failed executions
        await self.recover_executions()
            
        # Set is_running to True after all conditios have been met
        self.is_running = True
        
        # Create the scheduler task
        try:
            self.scheduler_task = asyncio.create_task(
                self.schedule_execution(), 
                name="scheduler_task"
            )
        except:
            self.is_running = False
            self.scheduler_task = None
            logger.critical("Error Initializing Scheduler Task")
            raise
        
    async def shutdown(self):
        # Set is_running to False
        self.is_running = False

    async def recover_executions(self):
        with self.session_factory() as session:
            # Running Tasks
            running_tasks_statement = select(ResearchExecution).where(
                ResearchExecution.status == ExecutionStatus.RUNNING.value
            )
            all_running_tasks = session.scalars(running_tasks_statement).all()
            
            # Pending Tasks
            pending_tasks_statement = select(ResearchExecution).where(
                ResearchExecution.status == ExecutionStatus.PENDING.value
            )
            all_pending_tasks = session.scalars(pending_tasks_statement).all()
            
            # Failed Tasks
            failed_tasks_statement = select(ResearchExecution).where(
                ResearchExecution.status == ExecutionStatus.FAILED.value
            )
            all_failed_tasks = session.scalars(failed_tasks_statement).all()
            
            for running in all_running_tasks:
                pass
            for pending in all_pending_tasks:
                pass
            for failed in all_failed_tasks:
                pass
            
            # (
            # [running.id for running in all_running_tasks],
            # [pending.id for pending in all_pending_tasks],
            # [failed.id for failed in all_failed_tasks]
            # )
        return 

    async def enqueue_execution(self, execution_id: int, user_id: int):
        pass

    async def schedule_execution(self):
        while self.is_running:
            with self.session_factory() as session:
                all_pending: list[ResearchExecution] = session.scalars(
                    # STATEMENT
                    # Retrieve data by ordering the executions by the created_at col
                    # and id as a tie-breaker
                    select(ResearchExecution).where(
                        ResearchExecution.status == ExecutionStatus.PENDING.value
                        ).order_by(
                            ResearchExecution.created_at.asc(),
                            ResearchExecution.id.asc()
                            )
                ).all()
            
                for pending in all_pending:
                    research_request_id = pending.research_request_id
                    research_request: ResearchRequestModel = session.scalars(
                        # Statement
                        select(ResearchRequestModel).where(
                        ResearchRequestModel.id == research_request_id
                        )
                    ).first()
                    user_id = research_request.user_id
                    user: User = session.scalars(
                        # Statement
                        select(User).where(
                            User.id == user_id
                        )
                    ).first()
                    
                    # Check the user's subscription
                    match user.subscription:
                        case Subs.FREE.value:
                            if self.can_execute(user_id, self.subscription_limits["FREE"]):
                                if self.claim_execution(pending.id):
                                    # Set original set as  default value for set of executions
                                    self.active_executions.setdefault(user_id, set())
                                    self.active_executions.get(user_id).add(pending.id)
                                    task = asyncio.create_task(self.execute(pending.id, user_id))
                                    self.worker_tasks.update({pending.id: task})
                            else:
                                logger.error("Subscription Limits reached.")
                                continue
                        case Subs.PREMIUM.value:
                            if self.can_execute(user_id, self.subscription_limits["PREMIUM"]):
                                if self.claim_execution(pending.id):
                                    # Set original set as  default value for set of executions
                                    self.active_executions.setdefault(user_id, set())
                                    self.active_executions.get(user_id).add(pending.id)
                                    task = asyncio.create_task(self.execute(pending.id, user_id))
                                    self.worker_tasks.update({pending.id: task})
                            else:
                                logger.error("Subscription Limits reached.")
                                continue
                        # case Subs.PRO.value:
                        #     pass
                        
    
    async def execute(self, execution_id: int, user_id: int):
        pass

    async def update_execution_status(self, execution_id: int, status: str):
        pass

    async def update_execution_stage(self, execution_id: int, stage: str):
        pass

    async def cancel_execution(self, execution_id: int, user_id: int):
        pass

    async def handle_execution_failure(self, execution_id: int, error: Exception):
        pass
    
    @property
    def can_execute(self, user_id: int, subscription_limit: int) -> bool:
        """
        Property to check if a scheduled execution is eligible to take place
        """
        number_of_executions = len(self.active_executions.get(user_id, set()))
        return number_of_executions < subscription_limit
    
    def claim_execution(self, execution_id: int) -> bool:
        """
        Setting Pending statuses to Running
        """
        with self.session_factory() as session:
            update_stmt = update(ResearchExecution).where(
                ResearchExecution.id == execution_id,
                ResearchExecution.status == ExecutionStatus.PENDING.value
            ).values(status=ExecutionStatus.RUNNING.value)
            try:
                result = session.execute(update_stmt)
                session.commit()
            except:
                session.rollback()
                logger.exception("Claiming failed.")
                raise
        
        # Retrun true if a row was changed/modified
        is_claimed = result.rowcount != 0
        return is_claimed
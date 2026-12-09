import asyncio
from datetime import datetime, timezone
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, update
from typing import Dict, Set
from app.core.logging import logger
from app.models.research_execution_model import ResearchExecution
from app.models.user import User
from app.models.research_models import ResearchRequestModel, ResearchPlanModel
from app.utils.enums import ExecutionStatus, Subs, ExecutionCurrentStage
from app.services.ai.workers import ai_planning_response

class ResearchExecutionManager:
    def __init__(self, session_factory: sessionmaker):
        # Database session factory
        self.session_factory: sessionmaker = session_factory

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
        self.scheduler_task: asyncio.Task | None = None
        
    async def start(self):
        # Check whether manager is running
        if self.is_running:
            logger.warning("Research Execution Manager already running.")
            return
        
        # Handle the incomplete/execution_idled executions
        await self.recover_executions()
            
        # Set is_running to True after all conditios have been met
        self.is_running = True
        
        # Create the scheduler task
        try:
            self.scheduler_task = asyncio.create_task(
                self.schedule_execution(), 
                name="scheduler_task"
            )
        except Exception as e:
            self.is_running = False
            self.scheduler_task: asyncio.Task | None = None 
            logger.critical("Error Initializing Scheduler Task: %s", e)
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
            
        for runnng in all_running_tasks:
            pass
        for pending in all_pending_tasks:
            pass
        for failed in all_failed_tasks:
            pass
            
            # (
            # [running.id for running in all_running_tasks],
            # [execution_id for execution_id all_pending_tasks],
            # [failed.id for failed in all_failed_tasks]
            # )
        return 

    async def enqueue_execution(self, execution_id: int, user_id: int):
        pass

    async def schedule_execution(self):
        while self.is_running:
            with self.session_factory() as session:
                results = session.execute(
                    # STATEMENT
                    select(
                            ResearchExecution.id, 
                            User.subscription, 
                            ResearchExecution.created_at, 
                            ResearchRequestModel.user_id
                        ).join(
                            ResearchRequestModel,
                            ResearchExecution.research_request_id == ResearchRequestModel.id, 
                        ).join(
                            User,
                            ResearchRequestModel.user_id == User.id,
                        ).where(
                            ResearchExecution.status == ExecutionStatus.PENDING.value
                        ).order_by(
                            ResearchExecution.created_at.asc(),
                            ResearchExecution.id.asc()
                            )
                ).all()

            for execution_id, subscription, created_at, user_id in results:
                # Check the user's subscription
                match subscription:
                    case Subs.FREE.value:
                        if self.can_execute(user_id, self.subscription_limits["FREE"]):
                            if self.claim_execution(execution_id):
                                # Set original set as  default value for set of executions
                                self.active_executions.setdefault(user_id, set()).add(execution_id)
                                try:
                                    task = asyncio.create_task(self.execute(execution_id, user_id))
                                    self.worker_tasks.update({execution_id: task})
                                except Exception as e:
                                    self.unclaim_execution(execution_id)
                                    self.active_executions.get(user_id, set()).remove(execution_id)
                                    if len(self.active_executions.get(user_id, set())) == 0:
                                        self.active_executions.pop(user_id, set())
                                    logger.exception("Failed to create worker task: %s", e)
                        else:
                            logger.error("Subscription Limits reached.")
                            continue
                    case Subs.PREMIUM.value:
                        if self.can_execute(user_id, self.subscription_limits["PREMIUM"]):
                            if self.claim_execution(execution_id):
                                # Set original set as default value for set of executions
                                self.active_executions.setdefault(user_id, set()).add(execution_id)
                                try:
                                    task = asyncio.create_task(self.execute(execution_id, user_id))
                                    self.worker_tasks.update({execution_id: task})
                                except Exception as e:
                                    self.unclaim_execution(execution_id)
                                    self.active_executions.get(user_id, set()).remove(execution_id)
                                    if len(self.active_executions.get(user_id, set())) == 0:
                                        self.active_executions.pop(user_id, set())
                                    logger.exception("Failed to create worker task: %s", e)
                        else:
                            logger.error("Subscription Limits reached.")
                            continue
                    # case Subs.PRO.value:
                    #     pass
            await asyncio.sleep(3)
                    
    async def cleanup_execution(self, execution_id: int, user_id: int):
        # Remove the finished executions from the active ones
        user_execs = self.active_executions.get(user_id, set())
        if execution_id in user_execs:
            user_execs.remove(execution_id)
        self.worker_tasks.pop(execution_id, asyncio.Task())
            
        # Remove the user_id key-value pair if its set is empty
        if len(user_execs) == 0:
            self.active_executions.pop(user_id, set())
        
    async def execute(self, execution_id: int, user_id: int):
        # Open the database session and retrieve the database execution data and user model
        try:
            with self.session_factory() as session:
                execution: ResearchExecution = session.scalars(
                    # Statement
                    select(ResearchExecution).where(
                        ResearchExecution.id == execution_id,
                    )
                ).one()
                
                if execution.status != ExecutionStatus.RUNNING.value:
                    logger.info("Can only execute running executions.")
                    return
                
                # Preserve started_at if it exsits
                if execution.started_at is None:
                    execution.started_at = datetime.now(timezone.utc)
                    
                # Preserve current_stage if it exsits
                if execution.current_stage is None:
                    execution.current_stage = ExecutionCurrentStage.PLANNING.value
                
                user: User = session.scalars(
                    # Statement
                    select(User).where(
                        User.id == user_id
                    )
                ).one()
                
                research_request: ResearchRequestModel = session.scalars(
                    # Statement
                    select(ResearchRequestModel).where(
                        ResearchRequestModel.id == execution.research_request_id,
                        ResearchRequestModel.user_id == user_id
                    )
                ).one()
                
                # Capturing the session variables
                status = execution.status
                current_stage = execution.current_stage
                # Others:
                research_request_id = research_request.id
                notification_interval = execution.notification_interval
                user_subscription = user.subscription
                original_query = research_request.original_query
                
                # Commit all changes to the database
                session.commit()
                
            # ===================================================
            # MAIN EXECUTIONS BASED ON CURRENT STAGE AND STATUS
            # ===================================================
            match status:
                case ExecutionStatus.RUNNING.value:
                    still_running = True
                    while still_running:    
                        match current_stage:
                            case ExecutionCurrentStage.PLANNING.value:
                                with self.session_factory() as session:
                                    # Get the Research Plan
                                    research_plan: ResearchPlanModel = session.scalars(
                                        # Statement
                                        select(ResearchPlanModel).where(
                                            ResearchPlanModel.research_request_id == research_request_id,
                                        )
                                    ).one_or_none()
                                    
                                    new_plan_created = False
                                    
                                if research_plan is None:
                                    # AI Responses (research_questions, search_queries, research_objective)
                                    ai_response_data = await ai_planning_response()
                                    research_plan = ResearchPlanModel(
                                        research_request_id=research_request_id,
                                        research_objective=ai_response_data["objective"],
                                        research_questions=[question for question in ai_response_data["questions"]],
                                        search_queries=[query for query in ai_response_data["queries"]]
                                    )
                                    
                                    new_plan_created = True
                                    
                                with self.session_factory() as session:
                                    if new_plan_created:
                                        # Add the object to the Database
                                        session.add(research_plan)
                                    
                                    execution = session.scalars(
                                        # Statement
                                        select(ResearchExecution).where(
                                            ResearchExecution.id == execution_id
                                        )
                                    ).one_or_none()
                                    
                                    if execution is None:
                                        logger.critical("Execution not found.")
                                        raise ValueError(f"Research Execution ID: {execution_id} doesn't exist")
                                    
                                    # Then, change the current status to Source discovery
                                    execution.current_stage = ExecutionCurrentStage.SOURCE_DISCOVERY.value
                                    # Commit them into the database
                                    session.commit()
                                    
                                    current_stage = execution.current_stage
                                            
                                logger.info("Advanced execution stage of id: %s to Source discovery.", execution_id)
                                        
                            case ExecutionCurrentStage.SOURCE_DISCOVERY.value:
                                pass
                                # logger.info("Advanced execution stage of id: %s to Evidence Analysis.", execution_id)
                            case ExecutionCurrentStage.EVIDENCE_ANALYSIS.value:
                                pass
                                # logger.info("Switched execution stage of id: %s to Insight Synthesis.", execution_id)
                            case ExecutionCurrentStage.INSIGHT_SYNTHESIS.value:
                                pass
                                # logger.info("Switched execution stage of id: %s to Report Generation.", execution_id)
                            case ExecutionCurrentStage.REPORT_GENERATION.value:
                                pass
                                # logger.info("Execution status of id: %s is done.", execution_id)
                                # # Set the still_running to False
                                # still_running = False
                case _:
                    logger.info("Execution cannot start if execution status isn't running.")
                
        except Exception as err:
            await self.handle_execution_failure(execution_id, err)
            logger.exception("Execution Failed: %s", err)

        finally:
            await self.cleanup_execution(execution_id, user_id)
            logger.info("Execution Finished. Execution ID: %s", execution_id)

    async def update_execution_status(self, execution_id: int, status: str):
        pass

    async def update_execution_stage(self, execution_id: int, stage: str):
        pass

    async def cancel_execution(self, execution_id: int, user_id: int):
        pass

    async def handle_execution_failure(self, execution_id: int, error: Exception):
        pass
    
    def can_execute(self, user_id: int, subscription_limit: int) -> bool:
        """
        Property to check if a scheduled execution is eligible to take place
        """
        number_of_executions = len(self.active_executions.get(user_id, set()))
        if number_of_executions < subscription_limit:
            return True
        
        return False
    
    def claim_execution(self, execution_id: int) -> bool:
        """
        Setting `pending` statuses to `running`
        """
        with self.session_factory() as session:
            update_stmt = update(ResearchExecution).where(
                ResearchExecution.id == execution_id,
                ResearchExecution.status == ExecutionStatus.PENDING.value
            ).values(status=ExecutionStatus.RUNNING.value)
            try:
                result = session.execute(update_stmt)
                session.commit()
            except Exception as e:
                session.rollback()
                logger.exception("Claiming failed. Error: %s", e)
                raise
        
        # Retrun true if a row was changed/modified
        is_claimed = result.rowcount == 1
        return is_claimed
    
    def unclaim_execution(self, execution_id: int) -> bool:
        """
        Setting `running` statuses to `pending`
        """
        with self.session_factory() as session:
            update_stmt = update(ResearchExecution).where(
                ResearchExecution.id == execution_id,
                ResearchExecution.status == ExecutionStatus.RUNNING.value
            ).values(status=ExecutionStatus.PENDING.value)
            try:
                result = session.execute(update_stmt)
                session.commit()
            except Exception as e:
                session.rollback()
                logger.exception("Unclaiming failed. Error: %s", e)
                raise
        
        # Retrun true if a row was changed/modified
        unclaim = result.rowcount == 1
        return unclaim
    
"""
工单系统API路由
处理客服工单的创建、分配、流转等
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
import logging
import uuid

from app.database.database import get_db
from app.models.models import User, Ticket, Feedback
from app.models.schemas import (
    TicketCreate, TicketUpdate, TicketResponse, TicketDetailResponse,
    TicketStatus, TicketPriority,
    FeedbackCreate, FeedbackResponse,
    PaginatedResponse, TicketStats
)
from app.core.security import get_current_active_user, get_current_admin_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/tickets", tags=["Tickets"])


@router.post("/", response_model=TicketResponse, status_code=status.HTTP_201_CREATED)
async def create_ticket(
    ticket_data: TicketCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    创建工单
    
    Args:
        ticket_data: 工单创建数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        创建的工单信息
    """
    try:
        new_ticket = Ticket(
            user_id=str(current_user.id),
            kb_id=ticket_data.kb_id,
            conversation_id=ticket_data.conversation_id,
            title=ticket_data.title,
            description=ticket_data.description,
            category=ticket_data.category,
            priority=ticket_data.priority,
            status=TicketStatus.OPEN
        )
        
        db.add(new_ticket)
        db.commit()
        db.refresh(new_ticket)
        
        logger.info(f"工单创建成功: {new_ticket.id} by {current_user.username}")
        return new_ticket
        
    except Exception as e:
        db.rollback()
        logger.error(f"工单创建失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="工单创建失败"
        )


@router.get("/", response_model=PaginatedResponse)
async def list_tickets(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    status_filter: Optional[TicketStatus] = Query(None, description="状态筛选"),
    priority_filter: Optional[TicketPriority] = Query(None, description="优先级筛选"),
    category: Optional[str] = Query(None, description="分类筛选"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取工单列表
    
    Args:
        page: 页码
        page_size: 每页数量
        status_filter: 状态筛选
        priority_filter: 优先级筛选
        category: 分类筛选
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        工单分页列表
    """
    try:
        # 构建查询
        query = db.query(Ticket)
        
        # 普通用户只能看到自己的工单
        if current_user.role != "admin":
            query = query.filter(Ticket.user_id == str(current_user.id))
        
        # 状态筛选
        if status_filter:
            query = query.filter(Ticket.status == status_filter)
        
        # 优先级筛选
        if priority_filter:
            query = query.filter(Ticket.priority == priority_filter)
        
        # 分类筛选
        if category:
            query = query.filter(Ticket.category == category)
        
        # 排序
        query = query.order_by(Ticket.created_at.desc())
        
        # 计算总数
        total = query.count()
        
        # 分页
        offset = (page - 1) * page_size
        items = query.offset(offset).limit(page_size).all()
        
        return PaginatedResponse(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=(total + page_size - 1) // page_size
        )
        
    except Exception as e:
        logger.error(f"工单列表获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="工单列表获取失败"
        )


@router.get("/{ticket_id}", response_model=TicketDetailResponse)
async def get_ticket(
    ticket_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    获取工单详情
    
    Args:
        ticket_id: 工单ID
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        工单详情
    """
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工单不存在"
            )
        
        # 检查权限
        if ticket.user_id != str(current_user.id) and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权访问此工单"
            )
        
        # 获取反馈列表
        feedbacks = db.query(Feedback).filter(
            Feedback.ticket_id == ticket_id
        ).order_by(Feedback.created_at.asc()).all()
        
        # 构建详情响应
        ticket_detail = TicketDetailResponse(
            **ticket.__dict__,
            feedbacks=feedbacks
        )
        
        return ticket_detail
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"工单详情获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="工单详情获取失败"
        )


@router.put("/{ticket_id}", response_model=TicketResponse)
async def update_ticket(
    ticket_id: str,
    ticket_data: TicketUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    更新工单
    
    Args:
        ticket_id: 工单ID
        ticket_data: 更新数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        更新后的工单信息
    """
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工单不存在"
            )
        
        # 检查权限
        if ticket.user_id != str(current_user.id) and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权修改此工单"
            )
        
        # 更新字段
        update_data = ticket_data.dict(exclude_unset=True)
        for key, value in update_data.items():
            setattr(ticket, key, value)
        
        ticket.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(ticket)
        
        logger.info(f"工单更新成功: {ticket.id} by {current_user.username}")
        return ticket
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"工单更新失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="工单更新失败"
        )


@router.post("/{ticket_id}/assign")
async def assign_ticket(
    ticket_id: str,
    assignee_id: str,
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    分配工单（管理员）
    
    Args:
        ticket_id: 工单ID
        assignee_id: 被分配人ID
        current_user: 当前用户（管理员）
        db: 数据库会话
        
    Returns:
        分配成功消息
    """
    try:
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工单不存在"
            )
        
        # 验证被分配人
        assignee = db.query(User).filter(User.id == assignee_id).first()
        if not assignee:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="被分配人不存在"
            )
        
        ticket.assigned_to = assignee_id
        ticket.status = TicketStatus.ASSIGNED
        ticket.updated_at = datetime.utcnow()
        
        db.commit()
        
        logger.info(f"工单分配成功: {ticket_id} to {assignee.username}")
        return {"message": "工单分配成功"}
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"工单分配失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="工单分配失败"
        )


@router.post("/{ticket_id}/feedback", response_model=FeedbackResponse, status_code=status.HTTP_201_CREATED)
async def add_feedback(
    ticket_id: str,
    feedback_data: FeedbackCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db)
):
    """
    添加工单反馈
    
    Args:
        ticket_id: 工单ID
        feedback_data: 反馈数据
        current_user: 当前用户
        db: 数据库会话
        
    Returns:
        创建的反馈信息
    """
    try:
        # 验证工单
        ticket = db.query(Ticket).filter(Ticket.id == ticket_id).first()
        
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="工单不存在"
            )
        
        # 检查权限
        if ticket.user_id != str(current_user.id) and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="无权对此工单添加反馈"
            )
        
        # 创建反馈
        new_feedback = Feedback(
            ticket_id=ticket_id,
            user_id=str(current_user.id),
            content=feedback_data.content,
            rating=feedback_data.rating,
            is_internal=feedback_data.is_internal or False
        )
        
        db.add(new_feedback)
        
        # 如果有评分，更新工单状态
        if feedback_data.rating:
            ticket.status = TicketStatus.CLOSED
            ticket.resolved_at = datetime.utcnow()
        
        ticket.updated_at = datetime.utcnow()
        
        db.commit()
        db.refresh(new_feedback)
        
        logger.info(f"工单反馈添加成功: {new_feedback.id} for ticket {ticket_id}")
        return new_feedback
        
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        logger.error(f"工单反馈添加失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="工单反馈添加失败"
        )


@router.get("/stats/overview", response_model=TicketStats)
async def get_ticket_stats(
    current_user: User = Depends(get_current_admin_user),
    db: Session = Depends(get_db)
):
    """
    获取工单统计信息（管理员）
    
    Args:
        current_user: 当前用户（管理员）
        db: 数据库会话
        
    Returns:
        工单统计信息
    """
    try:
        # 总工单数
        total_tickets = db.query(Ticket).count()
        
        # 按状态统计
        open_tickets = db.query(Ticket).filter(Ticket.status == TicketStatus.OPEN).count()
        in_progress_tickets = db.query(Ticket).filter(
            Ticket.status == TicketStatus.IN_PROGRESS
        ).count()
        resolved_tickets = db.query(Ticket).filter(
            Ticket.status == TicketStatus.CLOSED
        ).count()
        
        # 按优先级统计
        high_priority = db.query(Ticket).filter(
            Ticket.priority == TicketPriority.HIGH
        ).count()
        
        # 平均解决时间（简化计算）
        resolved_with_time = db.query(Ticket).filter(
            Ticket.resolved_at.isnot(None)
        ).all()
        
        avg_resolution_time = 0
        if resolved_with_time:
            total_hours = sum([
                (t.resolved_at - t.created_at).total_seconds() / 3600
                for t in resolved_with_time
            ])
            avg_resolution_time = total_hours / len(resolved_with_time)
        
        return TicketStats(
            total_tickets=total_tickets,
            open_tickets=open_tickets,
            in_progress_tickets=in_progress_tickets,
            resolved_tickets=resolved_tickets,
            high_priority_tickets=high_priority,
            avg_resolution_hours=round(avg_resolution_time, 2)
        )
        
    except Exception as e:
        logger.error(f"工单统计获取失败: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="工单统计获取失败"
        )
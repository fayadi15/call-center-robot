"""
Ticket routes for AI Ticket Bot
"""
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import PlainTextResponse
from typing import Optional

from ..models import Ticket, TicketCreate, TicketListResponse
from ..database import (
    create_ticket, get_ticket_by_id, get_all_tickets,
    update_ticket_status, export_tickets_csv, log_event
)
from ..ticket_generator import generate_ticket_summary

router = APIRouter(prefix="/tickets", tags=["tickets"])


@router.get("", response_model=TicketListResponse)
async def list_tickets(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page")
):
    """
    Get a paginated list of all tickets.
    
    - **page**: Page number (default: 1)
    - **per_page**: Number of items per page (default: 20, max: 100)
    
    Returns a list of tickets with pagination metadata.
    """
    tickets, total = get_all_tickets(page, per_page)
    
    return TicketListResponse(
        tickets=tickets,
        total=total,
        page=page,
        per_page=per_page
    )


@router.get("/export/csv")
async def export_csv():
    """
    Export all tickets as a CSV file.
    
    Returns a downloadable CSV file containing all tickets.
    """
    csv_content = export_tickets_csv()
    
    return PlainTextResponse(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=tickets.csv"}
    )


@router.get("/{ticket_id}", response_model=Ticket)
async def get_ticket(ticket_id: int):
    """
    Get a specific ticket by its ID.
    
    - **ticket_id**: The ticket ID to retrieve
    
    Returns the ticket details.
    """
    ticket = get_ticket_by_id(ticket_id)
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    return ticket


@router.get("/{ticket_id}/summary")
async def get_ticket_summary(ticket_id: int):
    """
    Get a human-readable summary of a ticket.
    
    - **ticket_id**: The ticket ID to summarize
    
    Returns a formatted text summary of the ticket.
    """
    ticket = get_ticket_by_id(ticket_id)
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    summary = generate_ticket_summary(ticket)
    
    return {"ticket_id": ticket_id, "summary": summary}


@router.post("", response_model=Ticket)
async def create_new_ticket(ticket_data: TicketCreate):
    """
    Manually create a new ticket.
    
    - **ticket_data**: The ticket information
    
    Returns the created ticket with its ID.
    """
    try:
        ticket = create_ticket(ticket_data)
        log_event(None, "manual_ticket_created", {"ticket_id": ticket.id})
        return ticket
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Error creating ticket: {str(e)}")


@router.patch("/{ticket_id}/status")
async def update_status(ticket_id: int, status: str = Query(..., description="New status")):
    """
    Update the status of a ticket.
    
    - **ticket_id**: The ticket ID to update
    - **status**: The new status (e.g., 'open', 'in_progress', 'resolved', 'closed')
    
    Returns the updated ticket.
    """
    valid_statuses = ["open", "in_progress", "resolved", "closed"]
    
    if status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
        )
    
    ticket = update_ticket_status(ticket_id, status)
    
    if not ticket:
        raise HTTPException(status_code=404, detail="Ticket not found")
    
    log_event(None, "ticket_status_updated", {"ticket_id": ticket_id, "new_status": status})
    
    return ticket

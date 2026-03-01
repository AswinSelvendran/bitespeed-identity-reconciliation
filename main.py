from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import Optional, List
import database
import models
from models import LinkPrecedence

app = FastAPI()

database.Base.metadata.create_all(bind=database.engine)

class IdentifyRequest(BaseModel):
    email: Optional[str] = None
    phoneNumber: Optional[str] = None
    # Note: Using str for phoneNumber since some examples show string, 
    # but the prompt requirement also shows number. We accept standard strings.

class ContactResponse(BaseModel):
    primaryContatctId: int
    emails: List[str]
    phoneNumbers: List[str]
    secondaryContactIds: List[int]

class IdentifyResponse(BaseModel):
    contact: ContactResponse

@app.get("/")
def read_root():
    return {"status": "ok", "message": "Bitespeed Identity API is running"}

@app.post("/identify", response_model=IdentifyResponse)
def identify(request: IdentifyRequest, db: Session = Depends(database.get_db)):
    if not request.email and not request.phoneNumber:
        raise HTTPException(status_code=400, detail="Either email or phoneNumber must be provided")

    email = request.email
    phoneNumber = str(request.phoneNumber) if request.phoneNumber is not None else None

    # Find all direct matches
    conditions = []
    if email:
        conditions.append(models.Contact.email == email)
    if phoneNumber:
        conditions.append(models.Contact.phoneNumber == phoneNumber)
    
    matches = db.query(models.Contact).filter(or_(*conditions)).all()

    # If no matches found, create new primary contact
    if not matches:
        new_contact = models.Contact(
            email=email,
            phoneNumber=phoneNumber,
            linkPrecedence=LinkPrecedence.PRIMARY
        )
        db.add(new_contact)
        db.commit()
        db.refresh(new_contact)
        
        emails = [email] if email else []
        phoneNumbers = [phoneNumber] if phoneNumber else []
        
        return {
            "contact": {
                "primaryContatctId": new_contact.id,
                "emails": emails,
                "phoneNumbers": phoneNumbers,
                "secondaryContactIds": []
            }
        }

    # If matches found, we need to gather the entire group
    # 1. Find all root primary contacts for all matches
    def get_primary(contact: models.Contact) -> models.Contact:
        curr = contact
        while curr.linkPrecedence == LinkPrecedence.SECONDARY and curr.linkedId is not None:
            # Fetch the parent
            parent = db.query(models.Contact).filter(models.Contact.id == curr.linkedId).first()
            if not parent:
                break
            curr = parent
        return curr

    primaries = set()
    for m in matches:
        p = get_primary(m)
        primaries.add(p)

    # Convert to list and sort by createdAt to find the oldest
    primaries = sorted(list(primaries), key=lambda x: x.createdAt)
    
    # The oldest is the true primary block
    true_primary = primaries[0]

    # Convert all other primaries to secondary and link to true_primary
    for p in primaries[1:]:
        if p.id != true_primary.id:
            p.linkPrecedence = LinkPrecedence.SECONDARY
            p.linkedId = true_primary.id
            db.add(p)
    
    db.commit()

    # Now reload the full group: True Primary + all contacts whose resolved primary is True Primary
    # Since we linked all roots to true_primary, all elements in the network should eventually resolve to true_primary.
    # To find all nodes in the network easily, we can find all who have linkedId = true_primary.id
    # Wait, we might have secondary of secondary. Let's just do a breadth-first search or fetch all rows where linkedId == true_primary.id
    
    # A simpler way: we know all IDs that are linked to this primary directly or indirectly.
    # Let's collect all nodes dynamically.
    group_ids = {true_primary.id}
    queue = [true_primary.id]
    
    while queue:
        curr_id = queue.pop(0)
        children = db.query(models.Contact).filter(models.Contact.linkedId == curr_id).all()
        for child in children:
            if child.id not in group_ids:
                group_ids.add(child.id)
                queue.append(child.id)
                
    # Also fetch the actual objects
    all_contacts = db.query(models.Contact).filter(models.Contact.id.in_(group_ids)).order_by(models.Contact.createdAt).all()
    
    # Check if we need to add a new secondary contact (the incoming info is new to the group)
    emails_in_group = set(c.email for c in all_contacts if c.email)
    phones_in_group = set(c.phoneNumber for c in all_contacts if c.phoneNumber)
    
    is_new_email = email and email not in emails_in_group
    is_new_phone = phoneNumber and phoneNumber not in phones_in_group
    
    if (email or phoneNumber) and (is_new_email or is_new_phone):
        # But wait, we ONLY create a NEW secondary if the request has eighter email or phone common, but contains NEW info.
        # Since we found matches, it IS common.
        # Wait, if I provided email="a", phone=None, and "a" exists, is_new_email is False, is_new_phone is False. No new record.
        # If I provide email="b" (new), phone="1" (exists). is_new_email is True, so we create a new secondary.
        
        # We should create a new secondary contact!
        new_secondary = models.Contact(
            email=email,
            phoneNumber=phoneNumber,
            linkedId=true_primary.id,
            linkPrecedence=LinkPrecedence.SECONDARY
        )
        db.add(new_secondary)
        db.commit()
        db.refresh(new_secondary)
        all_contacts.append(new_secondary)

    # Format response
    final_emails = []
    final_phones = []
    secondary_ids = []
    
    # Primary first
    if true_primary.email:
        final_emails.append(true_primary.email)
    if true_primary.phoneNumber:
        final_phones.append(true_primary.phoneNumber)
        
    for c in all_contacts:
        if c.id != true_primary.id:
            secondary_ids.append(c.id)
        if c.email and c.email not in final_emails:
            final_emails.append(c.email)
        if c.phoneNumber and c.phoneNumber not in final_phones:
            final_phones.append(c.phoneNumber)
            
    return {
        "contact": {
            "primaryContatctId": true_primary.id,
            "emails": final_emails,
            "phoneNumbers": final_phones,
            "secondaryContactIds": secondary_ids
        }
    }

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload
from typing import List
from backend import models, schemas, database

router = APIRouter()

def get_db():
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()

@router.get("/", response_model=List[schemas.Checkin])
def list_checkins(db: Session = Depends(get_db)):
    return db.query(models.Checkin)\
        .options(joinedload(models.Checkin.questions),
                 joinedload(models.Checkin.users).joinedload(models.CheckinUser.user))\
        .all()

@router.get("/{checkin_id}", response_model=schemas.Checkin)
def get_checkin(checkin_id: int, db: Session = Depends(get_db)):
    checkin = db.query(models.Checkin)\
        .options(joinedload(models.Checkin.questions),
                 joinedload(models.Checkin.users).joinedload(models.CheckinUser.user))\
        .filter(models.Checkin.id == checkin_id).first()
    if not checkin:
        raise HTTPException(status_code=404, detail="Checkin not found")
    return checkin

# @router.post("/", response_model=schemas.Checkin)
# def create_checkin(checkin: schemas.CheckinCreate, db: Session = Depends(get_db)):
#     db_checkin = models.Checkin(
#         name=checkin.name,
#         channel_id=checkin.channel_id,
#         guild_id=checkin.guild_id, 
#         schedule_time=checkin.schedule_time,
#         post_time=checkin.post_time
#     )
#     db.add(db_checkin)
#     db.commit()
#     db.refresh(db_checkin)

#     # Assign users
#     for user_id in checkin.user_ids:
#         cu = models.CheckinUser(user_id=user_id, checkin_id=db_checkin.id)
#         db.add(cu)
#     db.commit()

#     db.refresh(db_checkin)
#     return db.query(models.Checkin)\
#         .options(joinedload(models.Checkin.users).joinedload(models.CheckinUser.user),
#                  joinedload(models.Checkin.questions))\
#         .filter(models.Checkin.id == db_checkin.id).first()


@router.post("/", response_model=schemas.Checkin)
def create_checkin(checkin: schemas.CheckinCreate, db: Session = Depends(get_db)):
    db_checkin = models.Checkin(
        name=checkin.name,
        channel_id=checkin.channel_id,
        guild_id=checkin.guild_id,
        schedule_time=checkin.schedule_time,
        post_time=checkin.post_time
    )
    db.add(db_checkin)
    db.commit()
    db.refresh(db_checkin)

    # Handle users dynamically
    for user_data in checkin.users:
        # Check if user already exists by discord_id
        db_user = db.query(models.User).filter(models.User.discord_id == user_data.discord_id).first()
        if not db_user:
            db_user = models.User(
                discord_id=user_data.discord_id,
                username=user_data.username,
                display_name=user_data.display_name,
                avatar_url=user_data.avatar_url,
            )
            db.add(db_user)
            db.commit()
            db.refresh(db_user)

        # Create CheckinUser link
        cu = models.CheckinUser(user_id=db_user.id, checkin_id=db_checkin.id)
        db.add(cu)

    db.commit()
    db.refresh(db_checkin)

    return db.query(models.Checkin)\
        .options(joinedload(models.Checkin.users).joinedload(models.CheckinUser.user),
                 joinedload(models.Checkin.questions))\
        .filter(models.Checkin.id == db_checkin.id).first()



# @router.put("/{checkin_id}", response_model=schemas.Checkin)
# def update_checkin(checkin_id: int, checkin: schemas.CheckinCreate, db: Session = Depends(get_db)):
  
#     db_checkin = db.query(models.Checkin).filter(models.Checkin.id == checkin_id).first()
#     if not db_checkin:
#         raise HTTPException(status_code=404, detail="Checkin not found")

#     db_checkin.name = checkin.name
#     db_checkin.channel_id = checkin.channel_id
#     db_checkin.guild_id = checkin.guild_id
#     db_checkin.schedule_time = checkin.schedule_time
#     db_checkin.post_time = checkin.post_time

#     # Remove old users
#     db.query(models.CheckinUser).filter(models.CheckinUser.checkin_id == checkin_id).delete()
#     db.flush()

#     # Assign new users (validate they exist)
#     for user_id in checkin.user_ids:
#         user_exists = db.query(models.User).filter(models.User.id == user_id).first()
#         if not user_exists:
#             raise HTTPException(status_code=400, detail=f"User with ID {user_id} does not exist")
#         db.add(models.CheckinUser(user_id=user_id, checkin_id=checkin_id))



#     db.commit()
#     db.refresh(db_checkin)

#     # Return the updated checkin with users and questions
#     updated_checkin = db.query(models.Checkin)\
#         .options(
#             joinedload(models.Checkin.users).joinedload(models.CheckinUser.user),
#             joinedload(models.Checkin.questions)
#         )\
#         .filter(models.Checkin.id == checkin_id)\
#         .first()

#     return updated_checkin




@router.put("/{checkin_id}", response_model=schemas.Checkin)
def update_checkin(checkin_id: int, checkin: schemas.CheckinCreate, db: Session = Depends(get_db)):
    db_checkin = db.query(models.Checkin).filter(models.Checkin.id == checkin_id).first()
    if not db_checkin:
        raise HTTPException(status_code=404, detail="Checkin not found")

    # Update checkin fields
    db_checkin.name = checkin.name
    db_checkin.channel_id = checkin.channel_id
    db_checkin.guild_id = checkin.guild_id
    db_checkin.schedule_time = checkin.schedule_time
    db_checkin.post_time = checkin.post_time

    # Remove old users
    db.query(models.CheckinUser).filter(models.CheckinUser.checkin_id == checkin_id).delete()
    db.flush()

    # Upsert new users from payload
    for user_data in checkin.users:
        db_user = db.query(models.User).filter(models.User.discord_id == user_data.discord_id).first()
        if not db_user:
            db_user = models.User(
                discord_id=user_data.discord_id,
                username=user_data.username,
                display_name=user_data.display_name,
                avatar_url=user_data.avatar_url,
            )
            db.add(db_user)
            db.commit()
            db.refresh(db_user)

        # Re-create CheckinUser link
        db.add(models.CheckinUser(user_id=db_user.id, checkin_id=checkin_id))

    db.commit()
    db.refresh(db_checkin)

    # Return updated checkin with users + questions loaded
    updated_checkin = db.query(models.Checkin)\
        .options(
            joinedload(models.Checkin.users).joinedload(models.CheckinUser.user),
            joinedload(models.Checkin.questions)
        )\
        .filter(models.Checkin.id == checkin_id)\
        .first()

    return updated_checkin


@router.delete("/{checkin_id}")
def delete_checkin(checkin_id: int, db: Session = Depends(get_db)):
    db_checkin = db.query(models.Checkin).filter(models.Checkin.id == checkin_id).first()
    if not db_checkin:
        raise HTTPException(status_code=404, detail="Checkin not found")
    db.delete(db_checkin)
    db.commit()
    return {"ok": True}



@router.get("/{checkin_id}/full", response_model=schemas.Checkin)
def get_checkin_full(checkin_id: int, db: Session = Depends(get_db)):
  
    checkin = db.query(models.Checkin)\
        .options(
            joinedload(models.Checkin.users).joinedload(models.CheckinUser.user),
            joinedload(models.Checkin.questions)
        )\
        .filter(models.Checkin.id == checkin_id)\
        .first()

    if not checkin:
        raise HTTPException(status_code=404, detail="Checkin not found")

    return checkin


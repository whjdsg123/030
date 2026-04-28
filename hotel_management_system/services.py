from datetime import datetime, date, timedelta
from typing import List, Optional, Dict, Any, Tuple
from difflib import SequenceMatcher
import hashlib
import re

from .models import (
    Guest, Room, Reservation, CheckIn, CheckOut, ServiceRequest,
    GuestHistory, MembershipLevel, PreAuthorization, BillingRecord,
    Recognition, RecognitionReview, MeetingRoom, MeetingReservation,
    Notification, TodoItem,
    ReservationStatus, RoomStatus, RoomType, MembershipTier,
    ServiceStatus, PaymentMethod, RecognitionStatus, MeetingRoomType,
    NotificationType, NotificationChannel
)
from .database import db


class GuestService:
    def __init__(self):
        self.db = db
    
    def create_guest(self, name: str, id_card: str, phone: str, email: str = "", address: str = "") -> Guest:
        existing = self.db.find('guests', id_card=id_card)
        if existing:
            return existing[0]
        
        guest = Guest(
            name=name,
            id_card=id_card,
            phone=phone,
            email=email,
            address=address
        )
        self.db.save('guests', guest)
        return guest
    
    def get_guest_by_id(self, guest_id: str) -> Optional[Guest]:
        return self.db.get('guests', guest_id)
    
    def get_guest_by_id_card(self, id_card: str) -> Optional[Guest]:
        guests = self.db.find('guests', id_card=id_card)
        return guests[0] if guests else None
    
    def update_guest(self, guest_id: str, **updates) -> bool:
        return self.db.update('guests', guest_id, updates)
    
    def get_all_guests(self) -> List[Guest]:
        return self.db.get_all('guests')
    
    def search_guests(self, keyword: str) -> List[Guest]:
        results = []
        for guest in self.db.get_all('guests'):
            if keyword.lower() in guest.name.lower() or \
               keyword in guest.phone or \
               keyword in guest.id_card:
                results.append(guest)
        return results


class RoomService:
    def __init__(self):
        self.db = db
    
    def create_room(self, room_number: str, floor: int, room_type: str, 
                    price_per_night: float, capacity: int, features: List[str] = None) -> Room:
        existing = self.db.find('rooms', room_number=room_number)
        if existing:
            return existing[0]
        
        room = Room(
            room_number=room_number,
            floor=floor,
            room_type=room_type,
            price_per_night=price_per_night,
            status=RoomStatus.AVAILABLE.value,
            capacity=capacity,
            features=features or []
        )
        self.db.save('rooms', room)
        return room
    
    def get_room_by_id(self, room_id: str) -> Optional[Room]:
        return self.db.get('rooms', room_id)
    
    def get_room_by_number(self, room_number: str) -> Optional[Room]:
        rooms = self.db.find('rooms', room_number=room_number)
        return rooms[0] if rooms else None
    
    def update_room_status(self, room_id: str, status: str) -> bool:
        return self.db.update('rooms', room_id, {'status': status})
    
    def get_available_rooms(self, room_type: str = None) -> List[Room]:
        rooms = self.db.find('rooms', status=RoomStatus.AVAILABLE.value)
        if room_type:
            rooms = [r for r in rooms if r.room_type == room_type]
        return rooms
    
    def get_all_rooms(self) -> List[Room]:
        return self.db.get_all('rooms')
    
    def get_rooms_by_status(self, status: str) -> List[Room]:
        return self.db.find('rooms', status=status)


class ReservationService:
    def __init__(self):
        self.db = db
        self.guest_service = GuestService()
        self.room_service = RoomService()
    
    def create_reservation(self, guest: Guest, room_type: str, 
                           check_in_date: date, check_out_date: date,
                           number_of_guests: int = 1, special_requests: str = "",
                           deposit_paid: float = 0.0) -> Reservation:
        nights = (check_out_date - check_in_date).days
        if nights <= 0:
            raise ValueError("Check-out date must be after check-in date")
        
        available_rooms = self.room_service.get_available_rooms(room_type)
        if not available_rooms:
            raise ValueError(f"No available rooms of type {room_type}")
        
        room = available_rooms[0]
        total_amount = room.price_per_night * nights
        
        reservation = Reservation(
            guest_id=guest.guest_id,
            room_id=room.room_id,
            check_in_date=check_in_date,
            check_out_date=check_out_date,
            number_of_guests=number_of_guests,
            room_type=room_type,
            special_requests=special_requests,
            status=ReservationStatus.CONFIRMED.value,
            total_amount=total_amount,
            deposit_paid=deposit_paid
        )
        
        self.db.save('reservations', reservation)
        self.room_service.update_room_status(room.room_id, RoomStatus.RESERVED.value)
        
        return reservation
    
    def get_reservation_by_id(self, reservation_id: str) -> Optional[Reservation]:
        return self.db.get('reservations', reservation_id)
    
    def get_reservations_by_guest(self, guest_id: str) -> List[Reservation]:
        return self.db.find('reservations', guest_id=guest_id)
    
    def update_reservation_status(self, reservation_id: str, status: str) -> bool:
        return self.db.update('reservations', reservation_id, {'status': status})
    
    def cancel_reservation(self, reservation_id: str) -> bool:
        reservation = self.get_reservation_by_id(reservation_id)
        if not reservation:
            return False
        
        if reservation.status not in [ReservationStatus.PENDING.value, ReservationStatus.CONFIRMED.value]:
            return False
        
        self.update_reservation_status(reservation_id, ReservationStatus.CANCELLED.value)
        
        if reservation.room_id:
            self.room_service.update_room_status(reservation.room_id, RoomStatus.AVAILABLE.value)
        
        return True
    
    def get_upcoming_reservations(self, days: int = 7) -> List[Reservation]:
        today = date.today()
        future_date = today + timedelta(days=days)
        
        results = []
        for reservation in self.db.get_all('reservations'):
            if reservation.status == ReservationStatus.CONFIRMED.value:
                if reservation.check_in_date and today <= reservation.check_in_date <= future_date:
                    results.append(reservation)
        return results
    
    def get_all_reservations(self) -> List[Reservation]:
        return self.db.get_all('reservations')


class CheckInService:
    def __init__(self):
        self.db = db
        self.reservation_service = ReservationService()
        self.room_service = RoomService()
    
    def check_in(self, reservation_id: str, check_in_notes: str = "") -> CheckIn:
        reservation = self.reservation_service.get_reservation_by_id(reservation_id)
        if not reservation:
            raise ValueError("Reservation not found")
        
        if reservation.status != ReservationStatus.CONFIRMED.value:
            raise ValueError(f"Cannot check in: reservation status is {reservation.status}")
        
        if not reservation.room_id:
            raise ValueError("No room assigned to this reservation")
        
        room = self.room_service.get_room_by_id(reservation.room_id)
        if not room:
            raise ValueError("Room not found")
        
        check_in = CheckIn(
            reservation_id=reservation_id,
            guest_id=reservation.guest_id,
            room_id=reservation.room_id,
            check_in_notes=check_in_notes
        )
        
        if reservation.check_out_date:
            check_in.expected_check_out_time = datetime.combine(
                reservation.check_out_date, datetime.min.time()
            )
        
        self.db.save('check_ins', check_in)
        
        self.reservation_service.update_reservation_status(reservation_id, ReservationStatus.CHECKED_IN.value)
        self.room_service.update_room_status(room.room_id, RoomStatus.OCCUPIED.value)
        
        return check_in
    
    def get_check_in_by_id(self, check_in_id: str) -> Optional[CheckIn]:
        return self.db.get('check_ins', check_in_id)
    
    def get_check_in_by_reservation(self, reservation_id: str) -> Optional[CheckIn]:
        check_ins = self.db.find('check_ins', reservation_id=reservation_id)
        return check_ins[0] if check_ins else None
    
    def get_active_check_ins(self) -> List[CheckIn]:
        results = []
        checked_in_reservations = self.db.find('reservations', status=ReservationStatus.CHECKED_IN.value)
        reservation_ids = [r.reservation_id for r in checked_in_reservations]
        
        for check_in in self.db.get_all('check_ins'):
            if check_in.reservation_id in reservation_ids:
                results.append(check_in)
        return results


class CheckOutService:
    def __init__(self):
        self.db = db
        self.check_in_service = CheckInService()
        self.reservation_service = ReservationService()
        self.room_service = RoomService()
        self.billing_service = None
        self.guest_history_service = None
    
    def set_billing_service(self, service):
        self.billing_service = service
    
    def set_guest_history_service(self, service):
        self.guest_history_service = service
    
    def check_out(self, check_in_id: str, payment_method: str, 
                  check_out_notes: str = "") -> CheckOut:
        check_in = self.check_in_service.get_check_in_by_id(check_in_id)
        if not check_in:
            raise ValueError("Check-in record not found")
        
        reservation = self.reservation_service.get_reservation_by_id(check_in.reservation_id)
        if not reservation:
            raise ValueError("Reservation not found")
        
        if reservation.status != ReservationStatus.CHECKED_IN.value:
            raise ValueError(f"Cannot check out: reservation status is {reservation.status}")
        
        if self.billing_service:
            total_charges = self.billing_service.calculate_total_bill(reservation.guest_id, check_in_id)
        else:
            total_charges = reservation.total_amount - reservation.deposit_paid
        
        check_out = CheckOut(
            check_in_id=check_in_id,
            guest_id=check_in.guest_id,
            room_id=check_in.room_id,
            total_charges=total_charges,
            payment_method=payment_method,
            payment_amount=total_charges,
            check_out_notes=check_out_notes
        )
        
        self.db.save('check_outs', check_out)
        
        self.reservation_service.update_reservation_status(check_in.reservation_id, ReservationStatus.CHECKED_OUT.value)
        self.room_service.update_room_status(check_in.room_id, RoomStatus.DIRTY.value)
        
        if self.guest_history_service:
            guest = GuestService().get_guest_by_id(check_in.guest_id)
            room = self.room_service.get_room_by_id(check_in.room_id)
            self.guest_history_service.create_history(
                guest=guest,
                stay_id=check_in.check_in_id,
                check_in_date=reservation.check_in_date,
                check_out_date=reservation.check_out_date,
                room_number=room.room_number if room else "",
                total_amount=total_charges
            )
        
        return check_out


class ServiceRequestService:
    def __init__(self):
        self.db = db
    
    def create_service_request(self, guest_id: str, room_id: str,
                                service_type: str, description: str,
                                priority: str = "普通") -> ServiceRequest:
        request = ServiceRequest(
            guest_id=guest_id,
            room_id=room_id,
            service_type=service_type,
            description=description,
            status=ServiceStatus.PENDING.value,
            priority=priority
        )
        self.db.save('service_requests', request)
        return request
    
    def get_request_by_id(self, request_id: str) -> Optional[ServiceRequest]:
        return self.db.get('service_requests', request_id)
    
    def get_requests_by_guest(self, guest_id: str) -> List[ServiceRequest]:
        return self.db.find('service_requests', guest_id=guest_id)
    
    def get_pending_requests(self) -> List[ServiceRequest]:
        return self.db.find('service_requests', status=ServiceStatus.PENDING.value)
    
    def assign_request(self, request_id: str, staff_id: str) -> bool:
        request = self.get_request_by_id(request_id)
        if not request or request.status != ServiceStatus.PENDING.value:
            return False
        
        return self.db.update('service_requests', request_id, {
            'assigned_staff': staff_id,
            'status': ServiceStatus.IN_PROGRESS.value,
            'start_time': datetime.now()
        })
    
    def complete_request(self, request_id: str, notes: str = "") -> bool:
        request = self.get_request_by_id(request_id)
        if not request or request.status != ServiceStatus.IN_PROGRESS.value:
            return False
        
        return self.db.update('service_requests', request_id, {
            'status': ServiceStatus.COMPLETED.value,
            'completion_time': datetime.now(),
            'notes': notes
        })
    
    def get_all_requests(self) -> List[ServiceRequest]:
        return self.db.get_all('service_requests')


class GuestHistoryService:
    def __init__(self):
        self.db = db
        self.guest_service = GuestService()
    
    def create_history(self, guest: Guest, stay_id: str,
                       check_in_date: date, check_out_date: date,
                       room_number: str, total_amount: float,
                       services_used: List[str] = None,
                       special_requests: str = "",
                       feedback: str = "", rating: int = 0) -> GuestHistory:
        history = GuestHistory(
            guest_id=guest.guest_id,
            stay_id=stay_id,
            check_in_date=check_in_date,
            check_out_date=check_out_date,
            room_number=room_number,
            total_amount=total_amount,
            services_used=services_used or [],
            special_requests=special_requests,
            feedback=feedback,
            rating=rating
        )
        
        self.db.save('guest_histories', history)
        
        guest.total_stays += 1
        guest.total_spent += total_amount
        self.db.save('guests', guest)
        
        return history
    
    def get_history_by_guest(self, guest_id: str) -> List[GuestHistory]:
        return self.db.find('guest_histories', guest_id=guest_id)
    
    def get_guest_history_summary(self, guest_id: str) -> Dict[str, Any]:
        histories = self.get_history_by_guest(guest_id)
        if not histories:
            return {"total_stays": 0, "total_spent": 0.0, "average_rating": 0}
        
        total_stays = len(histories)
        total_spent = sum(h.total_amount for h in histories)
        ratings = [h.rating for h in histories if h.rating > 0]
        avg_rating = sum(ratings) / len(ratings) if ratings else 0
        
        return {
            "total_stays": total_stays,
            "total_spent": total_spent,
            "average_rating": round(avg_rating, 2)
        }


class MembershipService:
    def __init__(self):
        self.db = db
        self._initialize_default_levels()
    
    def _initialize_default_levels(self):
        if not self.db.get_all('membership_levels'):
            default_levels = [
                MembershipLevel(
                    tier_name=MembershipTier.BRONZE.value,
                    min_stays=0,
                    min_spent=0.0,
                    discount_percentage=0.0,
                    pre_auth_multiplier=1.5,
                    benefits=["基础服务"]
                ),
                MembershipLevel(
                    tier_name=MembershipTier.SILVER.value,
                    min_stays=5,
                    min_spent=5000.0,
                    discount_percentage=5.0,
                    pre_auth_multiplier=1.3,
                    benefits=["延迟退房", "迎宾水果"]
                ),
                MembershipLevel(
                    tier_name=MembershipTier.GOLD.value,
                    min_stays=15,
                    min_spent=20000.0,
                    discount_percentage=10.0,
                    pre_auth_multiplier=1.2,
                    benefits=["免费升级房型", "行政酒廊权限"]
                ),
                MembershipLevel(
                    tier_name=MembershipTier.PLATINUM.value,
                    min_stays=30,
                    min_spent=50000.0,
                    discount_percentage=15.0,
                    pre_auth_multiplier=1.1,
                    benefits=["机场接送", "专属管家"]
                ),
                MembershipLevel(
                    tier_name=MembershipTier.DIAMOND.value,
                    min_stays=50,
                    min_spent=100000.0,
                    discount_percentage=20.0,
                    pre_auth_multiplier=1.0,
                    benefits=["总统套房折扣", "私人宴会厅优先"]
                )
            ]
            
            for level in default_levels:
                self.db.save('membership_levels', level)
    
    def get_all_levels(self) -> List[MembershipLevel]:
        return sorted(self.db.get_all('membership_levels'), key=lambda x: x.min_stays)
    
    def get_level_by_tier(self, tier_name: str) -> Optional[MembershipLevel]:
        levels = self.db.find('membership_levels', tier_name=tier_name)
        return levels[0] if levels else None
    
    def determine_membership_level(self, guest: Guest) -> str:
        levels = self.get_all_levels()
        for level in reversed(levels):
            if guest.total_stays >= level.min_stays or guest.total_spent >= level.min_spent:
                return level.tier_name
        return MembershipTier.BRONZE.value
    
    def update_guest_membership(self, guest_id: str) -> bool:
        guest = GuestService().get_guest_by_id(guest_id)
        if not guest:
            return False
        
        new_level = self.determine_membership_level(guest)
        if guest.membership_level != new_level:
            return self.db.update('guests', guest_id, {'membership_level': new_level})
        return False


class PreAuthorizationService:
    def __init__(self):
        self.db = db
        self.membership_service = MembershipService()
    
    def create_pre_auth(self, guest_id: str, reservation_id: str,
                        expected_amount: float, payment_method: str,
                        card_last_four: str = "") -> PreAuthorization:
        guest = GuestService().get_guest_by_id(guest_id)
        if not guest:
            raise ValueError("Guest not found")
        
        member_level = None
        if guest.membership_level:
            member_level = self.membership_service.get_level_by_tier(guest.membership_level)
        
        multiplier = member_level.pre_auth_multiplier if member_level else 1.5
        frozen_amount = expected_amount * multiplier
        
        pre_auth = PreAuthorization(
            guest_id=guest_id,
            reservation_id=reservation_id,
            authorized_amount=expected_amount,
            frozen_amount=frozen_amount,
            used_amount=0.0,
            remaining_amount=frozen_amount,
            payment_method=payment_method,
            card_last_four=card_last_four
        )
        
        self.db.save('pre_authorizations', pre_auth)
        return pre_auth
    
    def get_pre_auth_by_id(self, auth_id: str) -> Optional[PreAuthorization]:
        return self.db.get('pre_authorizations', auth_id)
    
    def get_pre_auth_by_reservation(self, reservation_id: str) -> Optional[PreAuthorization]:
        auths = self.db.find('pre_authorizations', reservation_id=reservation_id)
        active_auths = [a for a in auths if a.status == "ACTIVE"]
        return active_auths[0] if active_auths else None
    
    def can_charge(self, auth_id: str, amount: float) -> Tuple[bool, str]:
        pre_auth = self.get_pre_auth_by_id(auth_id)
        if not pre_auth:
            return False, "Pre-authorization not found"
        
        if pre_auth.status != "ACTIVE":
            return False, "Pre-authorization is not active"
        
        if pre_auth.remaining_amount < amount:
            return False, f"Insufficient remaining amount. Available: {pre_auth.remaining_amount}, Requested: {amount}"
        
        return True, "OK"
    
    def charge_amount(self, auth_id: str, amount: float, description: str) -> bool:
        can_charge, message = self.can_charge(auth_id, amount)
        if not can_charge:
            raise ValueError(message)
        
        pre_auth = self.get_pre_auth_by_id(auth_id)
        pre_auth.used_amount += amount
        pre_auth.remaining_amount -= amount
        
        self.db.save('pre_authorizations', pre_auth)
        return True
    
    def release_pre_auth(self, auth_id: str) -> bool:
        pre_auth = self.get_pre_auth_by_id(auth_id)
        if not pre_auth:
            return False
        
        return self.db.update('pre_authorizations', auth_id, {
            'status': 'RELEASED',
            'release_time': datetime.now()
        })


class BillingService:
    def __init__(self):
        self.db = db
        self.pre_auth_service = PreAuthorizationService()
    
    def add_charge(self, guest_id: str, item_type: str, description: str,
                   amount: float, quantity: int = 1,
                   reservation_id: str = None, check_in_id: str = None,
                   use_pre_auth: bool = True) -> BillingRecord:
        total_amount = amount * quantity
        
        if use_pre_auth and reservation_id:
            pre_auth = self.pre_auth_service.get_pre_auth_by_reservation(reservation_id)
            if pre_auth:
                can_charge, message = self.pre_auth_service.can_charge(pre_auth.auth_id, total_amount)
                if not can_charge:
                    raise ValueError(f"Cannot charge: {message}")
                
                self.pre_auth_service.charge_amount(pre_auth.auth_id, total_amount, description)
        
        record = BillingRecord(
            guest_id=guest_id,
            reservation_id=reservation_id,
            check_in_id=check_in_id,
            item_type=item_type,
            description=description,
            amount=amount,
            quantity=quantity,
            total_amount=total_amount
        )
        
        self.db.save('billing_records', record)
        return record
    
    def get_bill_by_guest(self, guest_id: str, check_in_id: str = None) -> List[BillingRecord]:
        records = self.db.find('billing_records', guest_id=guest_id)
        if check_in_id:
            records = [r for r in records if r.check_in_id == check_in_id]
        return records
    
    def calculate_total_bill(self, guest_id: str, check_in_id: str = None) -> float:
        records = self.get_bill_by_guest(guest_id, check_in_id)
        return sum(r.total_amount for r in records if not r.is_paid)
    
    def mark_as_paid(self, bill_id: str, payment_method: str) -> bool:
        return self.db.update('billing_records', bill_id, {
            'is_paid': True,
            'payment_method': payment_method,
            'transaction_time': datetime.now()
        })
    
    def get_all_bills(self) -> List[BillingRecord]:
        return self.db.get_all('billing_records')


class RecognitionService:
    def __init__(self):
        self.db = db
    
    def _calculate_similarity(self, text1: str, text2: str) -> float:
        return SequenceMatcher(None, text1.lower(), text2.lower()).ratio()
    
    def _generate_content_hash(self, content: str) -> str:
        normalized = re.sub(r'\s+', '', content.lower())
        return hashlib.md5(normalized.encode()).hexdigest()
    
    def check_duplicate(self, guest_name: str, guest_phone: str, content: str) -> Tuple[bool, List[str]]:
        duplicates = []
        content_hash = self._generate_content_hash(content)
        
        all_recognitions = self.db.get_all('recognitions')
        
        for rec in all_recognitions:
            if rec.status == RecognitionStatus.DUPLICATE.value:
                continue
            
            phone_match = guest_phone and rec.guest_phone == guest_phone
            name_match = guest_name and rec.guest_name.lower() == guest_name.lower()
            
            if phone_match or name_match:
                similarity = self._calculate_similarity(content, rec.content)
                rec_hash = self._generate_content_hash(rec.content)
                
                if similarity > 0.8 or content_hash == rec_hash:
                    duplicates.append(f"可能与 {rec.guest_name} 的表扬信重复 (相似度: {similarity:.2f})")
        
        return len(duplicates) > 0, duplicates
    
    def submit_recognition(self, guest_name: str, guest_phone: str,
                           submitted_by: str, content: str,
                           related_staff: List[str] = None) -> Recognition:
        is_duplicate, duplicate_notes = self.check_duplicate(guest_name, guest_phone, content)
        
        recognition = Recognition(
            guest_name=guest_name,
            guest_phone=guest_phone,
            submitted_by=submitted_by,
            content=content,
            related_staff=related_staff or [],
            status=RecognitionStatus.PENDING_REVIEW.value if not is_duplicate else RecognitionStatus.DUPLICATE.value,
            duplicate_check_result="\n".join(duplicate_notes) if duplicate_notes else None
        )
        
        self.db.save('recognitions', recognition)
        return recognition
    
    def get_recognition_by_id(self, recognition_id: str) -> Optional[Recognition]:
        return self.db.get('recognitions', recognition_id)
    
    def get_pending_reviews(self) -> List[Recognition]:
        return self.db.find('recognitions', status=RecognitionStatus.PENDING_REVIEW.value)
    
    def review_recognition(self, recognition_id: str, reviewer_id: str,
                           decision: str, comments: str = "") -> RecognitionReview:
        recognition = self.get_recognition_by_id(recognition_id)
        if not recognition:
            raise ValueError("Recognition not found")
        
        if recognition.status != RecognitionStatus.PENDING_REVIEW.value:
            raise ValueError("This recognition is not pending review")
        
        review = RecognitionReview(
            recognition_id=recognition_id,
            reviewer_id=reviewer_id,
            decision=decision,
            review_comments=comments
        )
        
        self.db.save('recognition_reviews', review)
        
        new_status = RecognitionStatus.APPROVED.value if decision == "APPROVED" else RecognitionStatus.REJECTED.value
        self.db.update('recognitions', recognition_id, {
            'status': new_status,
            'review_notes': comments
        })
        
        return review
    
    def get_all_recognitions(self) -> List[Recognition]:
        return self.db.get_all('recognitions')


class MeetingRoomService:
    def __init__(self):
        self.db = db
    
    def create_meeting_room(self, room_name: str, room_type: str, floor: int,
                            capacity: int, price_per_hour: float,
                            features: List[str] = None) -> MeetingRoom:
        room = MeetingRoom(
            room_name=room_name,
            room_type=room_type,
            floor=floor,
            capacity=capacity,
            price_per_hour=price_per_hour,
            features=features or [],
            status="AVAILABLE"
        )
        self.db.save('meeting_rooms', room)
        return room
    
    def get_meeting_room_by_id(self, room_id: str) -> Optional[MeetingRoom]:
        return self.db.get('meeting_rooms', room_id)
    
    def get_available_rooms(self, start_time: datetime, end_time: datetime,
                             room_type: str = None) -> List[MeetingRoom]:
        all_rooms = self.db.get_all('meeting_rooms')
        available_rooms = []
        
        for room in all_rooms:
            if room.status != "AVAILABLE":
                continue
            
            if room_type and room.room_type != room_type:
                continue
            
            if self._is_room_available(room.room_id, start_time, end_time):
                available_rooms.append(room)
        
        return available_rooms
    
    def _is_room_available(self, room_id: str, start_time: datetime, end_time: datetime) -> bool:
        reservations = self.db.find('meeting_reservations', meeting_room_id=room_id)
        active_reservations = [r for r in reservations if r.status in ['PENDING', 'CONFIRMED', 'IN_USE']]
        
        for res in active_reservations:
            if res.start_time and res.end_time:
                if not (end_time <= res.start_time or start_time >= res.end_time):
                    return False
        
        return True
    
    def _get_priority_by_level(self, customer_level: str) -> int:
        priorities = {
            "普通": 1,
            "白银": 2,
            "黄金": 3,
            "白金": 4,
            "钻石": 5
        }
        return priorities.get(customer_level, 1)
    
    def reserve_meeting_room(self, room_id: str, customer_name: str, customer_phone: str,
                              customer_level: str, purpose: str, expected_attendees: int,
                              start_time: datetime, end_time: datetime,
                              setup_needed: bool = False) -> MeetingReservation:
        room = self.get_meeting_room_by_id(room_id)
        if not room:
            raise ValueError("Meeting room not found")
        
        if room.capacity < expected_attendees:
            raise ValueError(f"Room capacity {room.capacity} is less than expected attendees {expected_attendees}")
        
        if not self._is_room_available(room_id, start_time, end_time):
            conflicting_res = [r for r in self.db.find('meeting_reservations', meeting_room_id=room_id)
                              if r.status in ['PENDING', 'CONFIRMED', 'IN_USE']]
            
            for res in conflicting_res:
                if res.start_time and res.end_time:
                    if not (end_time <= res.start_time or start_time >= res.end_time):
                        current_priority = self._get_priority_by_level(customer_level)
                        existing_priority = self._get_priority_by_level(res.customer_level)
                        
                        if current_priority <= existing_priority:
                            raise ValueError(f"Room is already reserved by {res.customer_name} (级别: {res.customer_level})")
        
        duration_hours = (end_time - start_time).total_seconds() / 3600
        total_amount = room.price_per_hour * duration_hours
        
        reservation = MeetingReservation(
            meeting_room_id=room_id,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_level=customer_level,
            purpose=purpose,
            expected_attendees=expected_attendees,
            start_time=start_time,
            end_time=end_time,
            setup_needed=setup_needed,
            total_amount=total_amount,
            status="CONFIRMED",
            qr_code=hashlib.md5(f"{room_id}{start_time.isoformat()}".encode()).hexdigest()[:16]
        )
        
        self.db.save('meeting_reservations', reservation)
        return reservation
    
    def get_reservation_by_id(self, reservation_id: str) -> Optional[MeetingReservation]:
        return self.db.get('meeting_reservations', reservation_id)
    
    def check_in_meeting(self, reservation_id: str, qr_code: str) -> bool:
        reservation = self.get_reservation_by_id(reservation_id)
        if not reservation:
            raise ValueError("Reservation not found")
        
        if reservation.qr_code != qr_code:
            raise ValueError("Invalid QR code")
        
        if reservation.status != "CONFIRMED":
            raise ValueError(f"Cannot check in: reservation status is {reservation.status}")
        
        return self.db.update('meeting_reservations', reservation_id, {
            'status': 'IN_USE',
            'check_in_time': datetime.now()
        })
    
    def check_out_meeting(self, reservation_id: str) -> bool:
        reservation = self.get_reservation_by_id(reservation_id)
        if not reservation:
            raise ValueError("Reservation not found")
        
        if reservation.status != "IN_USE":
            raise ValueError(f"Cannot check out: reservation status is {reservation.status}")
        
        check_out_time = datetime.now()
        actual_duration = 0.0
        
        if reservation.check_in_time:
            actual_duration = (check_out_time - reservation.check_in_time).total_seconds() / 3600
        
        return self.db.update('meeting_reservations', reservation_id, {
            'status': 'COMPLETED',
            'check_out_time': check_out_time,
            'actual_duration_hours': round(actual_duration, 2)
        })
    
    def get_all_meeting_rooms(self) -> List[MeetingRoom]:
        return self.db.get_all('meeting_rooms')
    
    def get_all_reservations(self) -> List[MeetingReservation]:
        return self.db.get_all('meeting_reservations')


class NotificationService:
    def __init__(self):
        self.db = db
    
    def create_notification(self, recipient_id: str, recipient_type: str,
                            notification_type: str, title: str, content: str,
                            channel: str = NotificationChannel.IN_APP.value,
                            scheduled_time: datetime = None) -> Notification:
        notification = Notification(
            recipient_id=recipient_id,
            recipient_type=recipient_type,
            notification_type=notification_type,
            title=title,
            content=content,
            channel=channel,
            scheduled_time=scheduled_time
        )
        
        self.db.save('notifications', notification)
        return notification
    
    def get_notification_by_id(self, notification_id: str) -> Optional[Notification]:
        return self.db.get('notifications', notification_id)
    
    def get_unread_notifications(self, recipient_id: str) -> List[Notification]:
        return [n for n in self.db.find('notifications', recipient_id=recipient_id)
                if not n.is_read]
    
    def mark_as_read(self, notification_id: str) -> bool:
        return self.db.update('notifications', notification_id, {
            'is_read': True,
            'read_time': datetime.now()
        })
    
    def create_todo(self, title: str, description: str, assigned_to: str = None,
                    priority: str = "normal", due_time: datetime = None,
                    related_guest_id: str = None, related_room_id: str = None) -> TodoItem:
        todo = TodoItem(
            title=title,
            description=description,
            assigned_to=assigned_to,
            priority=priority,
            due_time=due_time,
            related_guest_id=related_guest_id,
            related_room_id=related_room_id
        )
        
        self.db.save('todo_items', todo)
        return todo
    
    def get_pending_todos(self, assigned_to: str = None) -> List[TodoItem]:
        todos = [t for t in self.db.get_all('todo_items') if not t.is_completed]
        if assigned_to:
            todos = [t for t in todos if t.assigned_to == assigned_to]
        return todos
    
    def complete_todo(self, todo_id: str) -> bool:
        return self.db.update('todo_items', todo_id, {
            'is_completed': True,
            'completed_time': datetime.now()
        })
    
    def send_check_out_reminder(self, guest_id: str, check_out_time: datetime) -> Notification:
        hours_remaining = (check_out_time - datetime.now()).total_seconds() / 3600
        
        return self.create_notification(
            recipient_id=guest_id,
            recipient_type="guest",
            notification_type=NotificationType.CHECK_OUT_REMINDER.value,
            title="退房提醒",
            content=f"您的退房时间是 {check_out_time.strftime('%Y-%m-%d %H:%M')}，还剩约 {hours_remaining:.1f} 小时。",
            scheduled_time=datetime.now()
        )
    
    def send_wake_up_call(self, guest_id: str, wake_up_time: datetime) -> Notification:
        return self.create_notification(
            recipient_id=guest_id,
            recipient_type="guest",
            notification_type=NotificationType.WAKE_UP_CALL.value,
            title="叫醒服务",
            content=f"这是您预定的叫醒服务，时间：{wake_up_time.strftime('%Y-%m-%d %H:%M')}",
            scheduled_time=wake_up_time,
            channel=NotificationChannel.SMS.value
        )
    
    def send_lost_item_notification(self, guest_id: str, item_description: str) -> Notification:
        return self.create_notification(
            recipient_id=guest_id,
            recipient_type="guest",
            notification_type=NotificationType.LOST_ITEM.value,
            title="遗失物品通知",
            content=f"我们在酒店发现了您的物品：{item_description}。请联系前台领取。",
            scheduled_time=datetime.now(),
            channel=NotificationChannel.EMAIL.value
        )
    
    def get_all_notifications(self) -> List[Notification]:
        return self.db.get_all('notifications')
    
    def get_all_todos(self) -> List[TodoItem]:
        return self.db.get_all('todo_items')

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
        self.pre_auth_service = PreAuthorizationService()
        self.membership_service = MembershipService()
    
    def check_in(self, reservation_id: str, check_in_notes: str = "",
                  payment_method: str = None, card_last_four: str = "",
                  auto_create_pre_auth: bool = True) -> Tuple[CheckIn, Optional[PreAuthorization]]:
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
        
        pre_auth = None
        if auto_create_pre_auth:
            existing_pre_auth = self.pre_auth_service.get_pre_auth_by_reservation(reservation_id)
            if not existing_pre_auth:
                if payment_method is None:
                    payment_method = PaymentMethod.CREDIT_CARD.value
                
                expected_amount = reservation.total_amount
                
                pre_auth = self.pre_auth_service.create_pre_auth(
                    guest_id=reservation.guest_id,
                    reservation_id=reservation_id,
                    expected_amount=expected_amount,
                    payment_method=payment_method,
                    card_last_four=card_last_four
                )
        
        return check_in, pre_auth
    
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
        self.membership_service = MembershipService()
        self.pre_auth_service = PreAuthorizationService()
    
    def set_billing_service(self, service):
        self.billing_service = service
    
    def set_guest_history_service(self, service):
        self.guest_history_service = service
    
    def _release_pre_auth(self, reservation_id: str):
        pre_auth = self.pre_auth_service.get_pre_auth_by_reservation(reservation_id)
        if pre_auth and pre_auth.status == "ACTIVE":
            self.pre_auth_service.release_pre_auth(pre_auth.auth_id)
            return True
        return False
    
    def _update_membership_level(self, guest_id: str) -> Dict[str, Any]:
        result = {
            "updated": False,
            "old_level": None,
            "new_level": None
        }
        
        guest = GuestService().get_guest_by_id(guest_id)
        if not guest:
            return result
        
        result["old_level"] = guest.membership_level
        
        if self.membership_service.update_guest_membership(guest_id):
            updated_guest = GuestService().get_guest_by_id(guest_id)
            result["updated"] = True
            result["new_level"] = updated_guest.membership_level if updated_guest else None
        
        return result
    
    def check_out(self, check_in_id: str, payment_method: str, 
                  check_out_notes: str = "") -> Tuple[CheckOut, Dict[str, Any]]:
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
        
        pre_auth_released = self._release_pre_auth(check_in.reservation_id)
        
        membership_update = self._update_membership_level(check_in.guest_id)
        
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
        
        result_info = {
            "pre_auth_released": pre_auth_released,
            "membership_update": membership_update
        }
        
        return check_out, result_info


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
        self.check_in_service = CheckInService()
        self.reservation_service = ReservationService()
    
    def _get_reservation_from_check_in(self, check_in_id: str) -> Optional[str]:
        check_in = self.check_in_service.get_check_in_by_id(check_in_id)
        if check_in:
            return check_in.reservation_id
        return None
    
    def add_charge(self, guest_id: str, item_type: str, description: str,
                   amount: float, quantity: int = 1,
                   reservation_id: str = None, check_in_id: str = None,
                   force_pre_auth_check: bool = True,
                   allow_without_pre_auth: bool = False) -> BillingRecord:
        total_amount = amount * quantity
        
        if check_in_id and not reservation_id:
            reservation_id = self._get_reservation_from_check_in(check_in_id)
        
        pre_auth = None
        if reservation_id:
            pre_auth = self.pre_auth_service.get_pre_auth_by_reservation(reservation_id)
        
        if force_pre_auth_check:
            if not pre_auth and not allow_without_pre_auth:
                raise ValueError(f"无法添加消费：客人 {guest_id} 没有有效的预授权记录。"
                                f"\n请先创建预授权或设置 allow_without_pre_auth=True。")
            
            if pre_auth:
                can_charge, message = self.pre_auth_service.can_charge(pre_auth.auth_id, total_amount)
                if not can_charge:
                    remaining = pre_auth.remaining_amount
                    raise ValueError(f"预授权额度不足，禁止挂账！"
                                    f"\n当前剩余额度: ¥{remaining:.2f}"
                                    f"\n本次消费金额: ¥{total_amount:.2f}"
                                    f"\n差额: ¥{(total_amount - remaining):.2f}"
                                    f"\n请联系客人补充授权或选择其他支付方式。")
                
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
    
    def check_guest_authorization_status(self, guest_id: str, reservation_id: str = None) -> Dict[str, Any]:
        pre_auth = None
        if reservation_id:
            pre_auth = self.pre_auth_service.get_pre_auth_by_reservation(reservation_id)
        
        if not pre_auth:
            return {
                "has_pre_auth": False,
                "authorized_amount": 0.0,
                "used_amount": 0.0,
                "remaining_amount": 0.0,
                "status": "NO_PRE_AUTH"
            }
        
        return {
            "has_pre_auth": True,
            "authorized_amount": pre_auth.authorized_amount,
            "used_amount": pre_auth.used_amount,
            "remaining_amount": pre_auth.remaining_amount,
            "status": pre_auth.status,
            "member_multiplier": pre_auth.frozen_amount / pre_auth.authorized_amount if pre_auth.authorized_amount > 0 else 1.5
        }
    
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
                           related_staff: List[str] = None,
                           allow_duplicate: bool = False,
                           force_submit_reason: str = "") -> Recognition:
        is_duplicate, duplicate_notes = self.check_duplicate(guest_name, guest_phone, content)
        
        if is_duplicate and not allow_duplicate:
            error_msg = f"检测到重复的表扬信提交！\n"
            error_msg += f"客人: {guest_name}\n"
            error_msg += f"重复原因:\n" + "\n".join(duplicate_notes)
            error_msg += "\n\n如需强制提交，请使用 allow_duplicate=True 并提供理由。"
            raise ValueError(error_msg)
        
        recognition = Recognition(
            guest_name=guest_name,
            guest_phone=guest_phone,
            submitted_by=submitted_by,
            content=content,
            related_staff=related_staff or [],
            status=RecognitionStatus.PENDING_REVIEW.value if not is_duplicate else RecognitionStatus.DUPLICATE.value,
            duplicate_check_result="\n".join(duplicate_notes) if duplicate_notes else (force_submit_reason if force_submit_reason else None)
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


class PermissionService:
    def __init__(self):
        self.db = db
    
    def create_permission(self, name: str, code: str, description: str = "", 
                          module: str = "") -> Permission:
        existing = self.db.find('permissions', code=code)
        if existing:
            return existing[0]
        
        permission = Permission(
            name=name,
            code=code,
            description=description,
            module=module
        )
        self.db.save('permissions', permission)
        return permission
    
    def get_permission_by_id(self, permission_id: str) -> Optional[Permission]:
        return self.db.get('permissions', permission_id)
    
    def get_permission_by_code(self, code: str) -> Optional[Permission]:
        permissions = self.db.find('permissions', code=code)
        return permissions[0] if permissions else None
    
    def get_all_permissions(self) -> List[Permission]:
        return self.db.get_all('permissions')
    
    def get_permissions_by_module(self, module: str) -> List[Permission]:
        return self.db.find('permissions', module=module)


class RoleService:
    def __init__(self):
        self.db = db
    
    def create_role(self, name: str, code: str, description: str = "",
                    level: int = 0, is_system: bool = False) -> Role:
        existing = self.db.find('roles', code=code)
        if existing:
            return existing[0]
        
        role = Role(
            name=name,
            code=code,
            description=description,
            level=level,
            is_system=is_system
        )
        self.db.save('roles', role)
        return role
    
    def get_role_by_id(self, role_id: str) -> Optional[Role]:
        return self.db.get('roles', role_id)
    
    def get_role_by_code(self, code: str) -> Optional[Role]:
        roles = self.db.find('roles', code=code)
        return roles[0] if roles else None
    
    def get_all_roles(self) -> List[Role]:
        return sorted(self.db.get_all('roles'), key=lambda x: x.level)
    
    def add_permission_to_role(self, role_id: str, permission_id: str) -> bool:
        existing = self.db.find('role_permissions', role_id=role_id, permission_id=permission_id)
        if existing:
            return True
        
        role_perm = RolePermission(
            role_id=role_id,
            permission_id=permission_id
        )
        self.db.save('role_permissions', role_perm)
        return True
    
    def remove_permission_from_role(self, role_id: str, permission_id: str) -> bool:
        rp_list = self.db.find('role_permissions', role_id=role_id, permission_id=permission_id)
        for rp in rp_list:
            self.db.delete('role_permissions', rp.id)
        return len(rp_list) > 0
    
    def get_role_permissions(self, role_id: str) -> List[Permission]:
        rp_list = self.db.find('role_permissions', role_id=role_id)
        permission_ids = [rp.permission_id for rp in rp_list]
        permissions = []
        for pid in permission_ids:
            perm = self.db.get('permissions', pid)
            if perm:
                permissions.append(perm)
        return permissions


class UserService:
    def __init__(self):
        self.db = db
        self.role_service = RoleService()
    
    def _hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()
    
    def create_user(self, username: str, password: str, name: str,
                    email: str = "", phone: str = "", department: str = "",
                    position: str = "") -> User:
        existing = self.db.find('users', username=username)
        if existing:
            raise ValueError(f"用户名 {username} 已存在")
        
        user = User(
            username=username,
            password_hash=self._hash_password(password),
            name=name,
            email=email,
            phone=phone,
            department=department,
            position=position,
            status=UserStatus.ACTIVE.value
        )
        self.db.save('users', user)
        return user
    
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        return self.db.get('users', user_id)
    
    def get_user_by_username(self, username: str) -> Optional[User]:
        users = self.db.find('users', username=username)
        return users[0] if users else None
    
    def authenticate(self, username: str, password: str) -> Optional[User]:
        user = self.get_user_by_username(username)
        if not user:
            return None
        
        if user.status != UserStatus.ACTIVE.value:
            return None
        
        password_hash = self._hash_password(password)
        if user.password_hash == password_hash:
            self.db.update('users', user.user_id, {'last_login_at': datetime.now()})
            return user
        return None
    
    def change_password(self, user_id: str, old_password: str, new_password: str) -> bool:
        user = self.get_user_by_id(user_id)
        if not user:
            return False
        
        old_hash = self._hash_password(old_password)
        if user.password_hash != old_hash:
            return False
        
        new_hash = self._hash_password(new_password)
        return self.db.update('users', user_id, {
            'password_hash': new_hash,
            'updated_at': datetime.now()
        })
    
    def update_user_status(self, user_id: str, status: str) -> bool:
        return self.db.update('users', user_id, {'status': status})
    
    def add_role_to_user(self, user_id: str, role_id: str) -> bool:
        existing = self.db.find('user_roles', user_id=user_id, role_id=role_id)
        if existing:
            return True
        
        user_role = UserRole(
            user_id=user_id,
            role_id=role_id
        )
        self.db.save('user_roles', user_role)
        return True
    
    def remove_role_from_user(self, user_id: str, role_id: str) -> bool:
        ur_list = self.db.find('user_roles', user_id=user_id, role_id=role_id)
        for ur in ur_list:
            self.db.delete('user_roles', ur.id)
        return len(ur_list) > 0
    
    def get_user_roles(self, user_id: str) -> List[Role]:
        ur_list = self.db.find('user_roles', user_id=user_id)
        role_ids = [ur.role_id for ur in ur_list]
        roles = []
        for rid in role_ids:
            role = self.db.get('roles', rid)
            if role:
                roles.append(role)
        return sorted(roles, key=lambda x: x.level)
    
    def get_user_permissions(self, user_id: str) -> List[Permission]:
        roles = self.get_user_roles(user_id)
        permissions = set()
        
        for role in roles:
            role_perms = self.role_service.get_role_permissions(role.role_id)
            for perm in role_perms:
                permissions.add(perm.code)
        
        permission_list = []
        for code in permissions:
            perm = self.role_service.permission_service.get_permission_by_code(code) if hasattr(self.role_service, 'permission_service') else None
            if not perm:
                perm_service = PermissionService()
                perm = perm_service.get_permission_by_code(code)
            if perm:
                permission_list.append(perm)
        
        return permission_list
    
    def has_permission(self, user_id: str, permission_code: str) -> bool:
        permissions = self.get_user_permissions(user_id)
        return any(p.code == permission_code for p in permissions)
    
    def get_all_users(self) -> List[User]:
        return self.db.get_all('users')


class AuditLogService:
    def __init__(self):
        self.db = db
    
    def log_action(self, user_id: str, user_name: str, action: str, module: str,
                  target_type: str = "", target_id: str = "", details: str = "",
                  ip_address: str = "") -> AuditLog:
        log = AuditLog(
            user_id=user_id,
            user_name=user_name,
            action=action,
            module=module,
            target_type=target_type,
            target_id=target_id,
            details=details,
            ip_address=ip_address
        )
        self.db.save('audit_logs', log)
        return log
    
    def get_logs_by_user(self, user_id: str, limit: int = 100) -> List[AuditLog]:
        logs = self.db.find('audit_logs', user_id=user_id)
        return sorted(logs, key=lambda x: x.created_at, reverse=True)[:limit]
    
    def get_logs_by_module(self, module: str, limit: int = 100) -> List[AuditLog]:
        logs = self.db.find('audit_logs', module=module)
        return sorted(logs, key=lambda x: x.created_at, reverse=True)[:limit]
    
    def get_all_logs(self, limit: int = 500) -> List[AuditLog]:
        logs = self.db.get_all('audit_logs')
        return sorted(logs, key=lambda x: x.created_at, reverse=True)[:limit]


class AuthorizationService:
    def __init__(self):
        self.db = db
        self.user_service = UserService()
        self.audit_service = AuditLogService()
    
    def require_permission(self, user_id: str, permission_code: str, 
                           action_desc: str = "", ip_address: str = "") -> bool:
        user = self.user_service.get_user_by_id(user_id)
        if not user:
            return False
        
        if user.status != UserStatus.ACTIVE.value:
            return False
        
        has_perm = self.user_service.has_permission(user_id, permission_code)
        
        if action_desc:
            self.audit_service.log_action(
                user_id=user_id,
                user_name=user.name,
                action="权限检查" + ("成功" if has_perm else "失败"),
                module="权限管理",
                details=f"检查权限: {permission_code}, 操作: {action_desc}",
                ip_address=ip_address
            )
        
        return has_perm
    
    def get_current_user_permissions(self, user_id: str) -> Dict[str, Any]:
        user = self.user_service.get_user_by_id(user_id)
        if not user:
            return {"error": "用户不存在"}
        
        roles = self.user_service.get_user_roles(user_id)
        permissions = self.user_service.get_user_permissions(user_id)
        
        return {
            "user_id": user.user_id,
            "username": user.username,
            "name": user.name,
            "roles": [{"id": r.role_id, "name": r.name, "code": r.code} for r in roles],
            "permissions": [{"id": p.permission_id, "name": p.name, "code": p.code} for p in permissions],
            "permission_codes": [p.code for p in permissions]
        }
    
    def initialize_default_roles(self):
        role_service = RoleService()
        perm_service = PermissionService()
        
        default_roles = [
            ("超级管理员", "SUPER_ADMIN", "系统最高权限", 100, True),
            ("总经理", "GENERAL_MANAGER", "酒店总经理", 90, False),
            ("大堂经理", "LOBBY_MANAGER", "大堂经理", 80, False),
            ("前台主管", "RECEPTION_SUPERVISOR", "前台主管", 70, False),
            ("前台员工", "RECEPTION_STAFF", "前台员工", 60, False),
            ("客房主管", "HOUSEKEEPING_SUPERVISOR", "客房主管", 70, False),
            ("客房服务员", "HOUSEKEEPING_STAFF", "客房服务员", 50, False),
            ("财务人员", "ACCOUNTANT", "财务人员", 65, False),
        ]
        
        for role_data in default_roles:
            role_service.create_role(*role_data)
        
        default_permissions = [
            ("查看客人", "GUEST_VIEW", "查看客人信息", "客人管理"),
            ("编辑客人", "GUEST_EDIT", "编辑客人信息", "客人管理"),
            ("删除客人", "GUEST_DELETE", "删除客人信息", "客人管理"),
            
            ("查看预订", "RESERVATION_VIEW", "查看预订信息", "预订管理"),
            ("创建预订", "RESERVATION_CREATE", "创建预订", "预订管理"),
            ("编辑预订", "RESERVATION_EDIT", "编辑预订", "预订管理"),
            ("取消预订", "RESERVATION_CANCEL", "取消预订", "预订管理"),
            
            ("办理入住", "CHECK_IN", "办理入住", "入住管理"),
            ("办理离店", "CHECK_OUT", "办理离店", "离店管理"),
            
            ("查看账单", "BILL_VIEW", "查看账单", "财务管理"),
            ("添加消费", "BILL_ADD_CHARGE", "添加消费", "财务管理"),
            ("修改账单", "BILL_EDIT", "修改账单", "财务管理"),
            
            ("查看预授权", "PRE_AUTH_VIEW", "查看预授权", "财务管理"),
            ("创建预授权", "PRE_AUTH_CREATE", "创建预授权", "财务管理"),
            ("释放预授权", "PRE_AUTH_RELEASE", "释放预授权", "财务管理"),
            
            ("提交表扬信", "RECOGNITION_SUBMIT", "提交表扬信", "宾客表彰"),
            ("审核表扬信", "RECOGNITION_REVIEW", "审核表扬信", "宾客表彰"),
            
            ("查看会议室", "MEETING_VIEW", "查看会议室", "会议室管理"),
            ("预约会议室", "MEETING_RESERVE", "预约会议室", "会议室管理"),
            ("编辑会议室预约", "MEETING_EDIT", "编辑会议室预约", "会议室管理"),
            
            ("查看会员等级", "MEMBERSHIP_VIEW", "查看会员等级", "会员管理"),
            ("更新会员等级", "MEMBERSHIP_UPDATE", "更新会员等级", "会员管理"),
            
            ("查看通知", "NOTIFICATION_VIEW", "查看通知", "消息通知"),
            ("发送通知", "NOTIFICATION_SEND", "发送通知", "消息通知"),
            
            ("查看待办", "TODO_VIEW", "查看待办", "待办管理"),
            ("创建待办", "TODO_CREATE", "创建待办", "待办管理"),
            ("完成待办", "TODO_COMPLETE", "完成待办", "待办管理"),
            
            ("查看用户", "USER_VIEW", "查看用户", "系统管理"),
            ("创建用户", "USER_CREATE", "创建用户", "系统管理"),
            ("编辑用户", "USER_EDIT", "编辑用户", "系统管理"),
            ("禁用用户", "USER_DISABLE", "禁用用户", "系统管理"),
            ("重置密码", "USER_RESET_PASSWORD", "重置用户密码", "系统管理"),
            
            ("查看角色", "ROLE_VIEW", "查看角色", "系统管理"),
            ("编辑角色", "ROLE_EDIT", "编辑角色", "系统管理"),
            ("分配权限", "PERMISSION_ASSIGN", "分配权限", "系统管理"),
            
            ("查看审计日志", "AUDIT_VIEW", "查看审计日志", "系统管理"),
        ]
        
        for perm_data in default_permissions:
            perm_service.create_permission(*perm_data)
        
        super_admin = role_service.get_role_by_code("SUPER_ADMIN")
        if super_admin:
            all_perms = perm_service.get_all_permissions()
            for perm in all_perms:
                role_service.add_permission_to_role(super_admin.role_id, perm.permission_id)


class SchedulerService:
    def __init__(self):
        self.db = db
        self.notification_service = NotificationService()
        self.check_in_service = CheckInService()
        self.reservation_service = ReservationService()
        self.room_service = RoomService()
        self.guest_service = GuestService()
    
    def check_scheduled_notifications(self) -> List[Notification]:
        now = datetime.now()
        sent_notifications = []
        
        all_notifications = self.db.get_all('notifications')
        
        for notification in all_notifications:
            if notification.is_read or notification.sent_time:
                continue
            
            if notification.scheduled_time and notification.scheduled_time <= now:
                self._send_notification(notification)
                sent_notifications.append(notification)
        
        return sent_notifications
    
    def _send_notification(self, notification: Notification) -> bool:
        print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 发送通知:")
        print(f"  - 类型: {notification.notification_type}")
        print(f"  - 渠道: {notification.channel}")
        print(f"  - 标题: {notification.title}")
        print(f"  - 内容: {notification.content}")
        
        self.db.update('notifications', notification.notification_id, {
            'sent_time': datetime.now()
        })
        
        return True
    
    def check_check_out_reminders(self, hours_before: int = 2) -> List[Notification]:
        now = datetime.now()
        check_in_time_cutoff = now + timedelta(hours=hours_before)
        
        active_check_ins = self.check_in_service.get_active_check_ins()
        sent_reminders = []
        
        for check_in in active_check_ins:
            if check_in.expected_check_out_time:
                time_diff = check_in.expected_check_out_time - now
                hours_diff = time_diff.total_seconds() / 3600
                
                if 0 < hours_diff <= hours_before:
                    existing_notifications = self.db.find(
                        'notifications',
                        recipient_id=check_in.guest_id,
                        notification_type=NotificationType.CHECK_OUT_REMINDER.value
                    )
                    
                    recent_sent = [n for n in existing_notifications 
                                   if n.sent_time and (now - n.sent_time).total_seconds() < 3600]
                    
                    if not recent_sent:
                        guest = self.guest_service.get_guest_by_id(check_in.guest_id)
                        if guest:
                            notification = self.notification_service.send_check_out_reminder(
                                check_in.guest_id,
                                check_in.expected_check_out_time
                            )
                            sent_reminders.append(notification)
        
        return sent_reminders
    
    def check_pending_todos(self, hours_before: int = 4) -> List[TodoItem]:
        now = datetime.now()
        due_time_cutoff = now + timedelta(hours=hours_before)
        
        pending_todos = [t for t in self.db.get_all('todo_items') 
                        if not t.is_completed and t.due_time]
        
        urgent_todos = []
        for todo in pending_todos:
            if todo.due_time and now <= todo.due_time <= due_time_cutoff:
                urgent_todos.append(todo)
                
                if todo.assigned_to:
                    existing_notifications = self.db.find(
                        'notifications',
                        recipient_id=todo.assigned_to,
                        notification_type=NotificationType.TODO_REMINDER.value
                    )
                    
                    recent_sent = [n for n in existing_notifications 
                                   if n.sent_time and (now - n.sent_time).total_seconds() < 7200]
                    
                    if not recent_sent:
                        self.notification_service.create_notification(
                            recipient_id=todo.assigned_to,
                            recipient_type="staff",
                            notification_type=NotificationType.TODO_REMINDER.value,
                            title="待办提醒",
                            content=f"您有待办事项即将到期: {todo.title}\n截止时间: {todo.due_time.strftime('%Y-%m-%d %H:%M')}",
                            channel=NotificationChannel.IN_APP.value,
                            scheduled_time=now
                        )
        
        return urgent_todos
    
    def check_meeting_reminders(self, hours_before: int = 1) -> List[MeetingReservation]:
        now = datetime.now()
        start_time_cutoff = now + timedelta(hours=hours_before)
        
        all_reservations = self.db.get_all('meeting_reservations')
        upcoming_reservations = []
        
        for res in all_reservations:
            if res.status == "CONFIRMED" and res.start_time:
                time_diff = res.start_time - now
                hours_diff = time_diff.total_seconds() / 3600
                
                if 0 < hours_diff <= hours_before:
                    upcoming_reservations.append(res)
                    
                    existing_notifications = self.db.find(
                        'notifications',
                        recipient_type="meeting",
                        notification_type=NotificationType.MEETING_REMINDER.value
                    )
                    
                    recent_sent = [n for n in existing_notifications 
                                   if n.sent_time and n.title.find(res.reservation_id) >= 0
                                   and (now - n.sent_time).total_seconds() < 1800]
                    
                    if not recent_sent:
                        self.notification_service.create_notification(
                            recipient_id=res.reservation_id,
                            recipient_type="meeting",
                            notification_type=NotificationType.MEETING_REMINDER.value,
                            title=f"会议提醒 - {res.purpose}",
                            content=f"您预约的会议即将开始:\n"
                                    f"会议: {res.purpose}\n"
                                    f"时间: {res.start_time.strftime('%Y-%m-%d %H:%M')}\n"
                                    f"二维码: {res.qr_code}",
                            channel=NotificationChannel.IN_APP.value,
                            scheduled_time=now
                        )
        
        return upcoming_reservations
    
    def run_scheduled_tasks(self) -> Dict[str, Any]:
        results = {
            "timestamp": datetime.now().isoformat(),
            "notifications_sent": 0,
            "check_out_reminders": 0,
            "todo_reminders": 0,
            "meeting_reminders": 0
        }
        
        try:
            notifications = self.check_scheduled_notifications()
            results["notifications_sent"] = len(notifications)
            
            check_out_reminders = self.check_check_out_reminders()
            results["check_out_reminders"] = len(check_out_reminders)
            
            todo_reminders = self.check_pending_todos()
            results["todo_reminders"] = len(todo_reminders)
            
            meeting_reminders = self.check_meeting_reminders()
            results["meeting_reminders"] = len(meeting_reminders)
            
        except Exception as e:
            results["error"] = str(e)
        
        return results

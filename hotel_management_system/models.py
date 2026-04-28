from datetime import datetime, date, time
from enum import Enum
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from uuid import uuid4


def generate_id() -> str:
    return uuid4().hex[:12]


class ReservationStatus(Enum):
    PENDING = "待确认"
    CONFIRMED = "已确认"
    CHECKED_IN = "已入住"
    CHECKED_OUT = "已离店"
    CANCELLED = "已取消"
    NO_SHOW = "未到店"


class RoomStatus(Enum):
    AVAILABLE = "可租"
    OCCUPIED = "已占用"
    MAINTENANCE = "维护中"
    RESERVED = "已预订"
    DIRTY = "脏房"


class RoomType(Enum):
    STANDARD = "标准间"
    DELUXE = "豪华间"
    SUITE = "套房"
    EXECUTIVE_SUITE = "行政套房"
    PRESIDENTIAL_SUITE = "总统套房"


class MembershipTier(Enum):
    BRONZE = "青铜会员"
    SILVER = "白银会员"
    GOLD = "黄金会员"
    PLATINUM = "白金会员"
    DIAMOND = "钻石会员"


class ServiceStatus(Enum):
    PENDING = "待处理"
    IN_PROGRESS = "处理中"
    COMPLETED = "已完成"
    CANCELLED = "已取消"


class PaymentMethod(Enum):
    CASH = "现金"
    CREDIT_CARD = "信用卡"
    DEBIT_CARD = "借记卡"
    MOBILE_PAY = "移动支付"
    COMPANY_ACCOUNT = "公司账户"


class RecognitionStatus(Enum):
    SUBMITTED = "已提交"
    PENDING_REVIEW = "待审核"
    APPROVED = "已通过"
    REJECTED = "已拒绝"
    DUPLICATE = "重复"


class MeetingRoomType(Enum):
    SMALL_MEETING = "小型会议室"
    MEDIUM_MEETING = "中型会议室"
    LARGE_MEETING = "大型会议室"
    BANQUET_HALL = "宴会厅"
    MULTI_FUNCTION = "多功能厅"


class NotificationType(Enum):
    CHECK_OUT_REMINDER = "退房提醒"
    WAKE_UP_CALL = "叫醒服务"
    LOST_ITEM = "遗失物品"
    RESERVATION_CONFIRMATION = "预订确认"
    SERVICE_COMPLETION = "服务完成"
    TODO_REMINDER = "待办提醒"
    MEETING_REMINDER = "会议提醒"


class NotificationChannel(Enum):
    IN_APP = "站内信"
    EMAIL = "邮件"
    SMS = "短信"


@dataclass
class Guest:
    guest_id: str = field(default_factory=generate_id)
    name: str = ""
    id_card: str = ""
    phone: str = ""
    email: str = ""
    address: str = ""
    membership_level: Optional[str] = None
    total_stays: int = 0
    total_spent: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'guest_id': self.guest_id,
            'name': self.name,
            'id_card': self.id_card,
            'phone': self.phone,
            'email': self.email,
            'address': self.address,
            'membership_level': self.membership_level,
            'total_stays': self.total_stays,
            'total_spent': self.total_spent,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


@dataclass
class Room:
    room_id: str = field(default_factory=generate_id)
    room_number: str = ""
    floor: int = 0
    room_type: str = ""
    price_per_night: float = 0.0
    status: str = ""
    capacity: int = 0
    features: List[str] = field(default_factory=list)
    last_cleaned: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'room_id': self.room_id,
            'room_number': self.room_number,
            'floor': self.floor,
            'room_type': self.room_type,
            'price_per_night': self.price_per_night,
            'status': self.status,
            'capacity': self.capacity,
            'features': self.features,
            'last_cleaned': self.last_cleaned.isoformat() if self.last_cleaned else None,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class Reservation:
    reservation_id: str = field(default_factory=generate_id)
    guest_id: str = ""
    room_id: Optional[str] = None
    check_in_date: Optional[date] = None
    check_out_date: Optional[date] = None
    number_of_guests: int = 0
    room_type: str = ""
    special_requests: str = ""
    status: str = ""
    total_amount: float = 0.0
    deposit_paid: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'reservation_id': self.reservation_id,
            'guest_id': self.guest_id,
            'room_id': self.room_id,
            'check_in_date': self.check_in_date.isoformat() if self.check_in_date else None,
            'check_out_date': self.check_out_date.isoformat() if self.check_out_date else None,
            'number_of_guests': self.number_of_guests,
            'room_type': self.room_type,
            'special_requests': self.special_requests,
            'status': self.status,
            'total_amount': self.total_amount,
            'deposit_paid': self.deposit_paid,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


@dataclass
class CheckIn:
    check_in_id: str = field(default_factory=generate_id)
    reservation_id: str = ""
    guest_id: str = ""
    room_id: str = ""
    actual_check_in_time: datetime = field(default_factory=datetime.now)
    expected_check_out_time: Optional[datetime] = None
    check_in_notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'check_in_id': self.check_in_id,
            'reservation_id': self.reservation_id,
            'guest_id': self.guest_id,
            'room_id': self.room_id,
            'actual_check_in_time': self.actual_check_in_time.isoformat(),
            'expected_check_out_time': self.expected_check_out_time.isoformat() if self.expected_check_out_time else None,
            'check_in_notes': self.check_in_notes,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class CheckOut:
    check_out_id: str = field(default_factory=generate_id)
    check_in_id: str = ""
    guest_id: str = ""
    room_id: str = ""
    actual_check_out_time: datetime = field(default_factory=datetime.now)
    total_charges: float = 0.0
    payment_method: str = ""
    payment_amount: float = 0.0
    check_out_notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'check_out_id': self.check_out_id,
            'check_in_id': self.check_in_id,
            'guest_id': self.guest_id,
            'room_id': self.room_id,
            'actual_check_out_time': self.actual_check_out_time.isoformat(),
            'total_charges': self.total_charges,
            'payment_method': self.payment_method,
            'payment_amount': self.payment_amount,
            'check_out_notes': self.check_out_notes,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class ServiceRequest:
    service_id: str = field(default_factory=generate_id)
    guest_id: str = ""
    room_id: str = ""
    service_type: str = ""
    description: str = ""
    status: str = ""
    priority: str = "普通"
    assigned_staff: Optional[str] = None
    request_time: datetime = field(default_factory=datetime.now)
    start_time: Optional[datetime] = None
    completion_time: Optional[datetime] = None
    notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'service_id': self.service_id,
            'guest_id': self.guest_id,
            'room_id': self.room_id,
            'service_type': self.service_type,
            'description': self.description,
            'status': self.status,
            'priority': self.priority,
            'assigned_staff': self.assigned_staff,
            'request_time': self.request_time.isoformat(),
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'completion_time': self.completion_time.isoformat() if self.completion_time else None,
            'notes': self.notes,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class GuestHistory:
    history_id: str = field(default_factory=generate_id)
    guest_id: str = ""
    stay_id: str = ""
    check_in_date: Optional[date] = None
    check_out_date: Optional[date] = None
    room_number: str = ""
    total_amount: float = 0.0
    services_used: List[str] = field(default_factory=list)
    special_requests: str = ""
    feedback: str = ""
    rating: int = 0
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'history_id': self.history_id,
            'guest_id': self.guest_id,
            'stay_id': self.stay_id,
            'check_in_date': self.check_in_date.isoformat() if self.check_in_date else None,
            'check_out_date': self.check_out_date.isoformat() if self.check_out_date else None,
            'room_number': self.room_number,
            'total_amount': self.total_amount,
            'services_used': self.services_used,
            'special_requests': self.special_requests,
            'feedback': self.feedback,
            'rating': self.rating,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class MembershipLevel:
    level_id: str = field(default_factory=generate_id)
    tier_name: str = ""
    min_stays: int = 0
    min_spent: float = 0.0
    discount_percentage: float = 0.0
    pre_auth_multiplier: float = 1.0
    benefits: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'level_id': self.level_id,
            'tier_name': self.tier_name,
            'min_stays': self.min_stays,
            'min_spent': self.min_spent,
            'discount_percentage': self.discount_percentage,
            'pre_auth_multiplier': self.pre_auth_multiplier,
            'benefits': self.benefits,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class PreAuthorization:
    auth_id: str = field(default_factory=generate_id)
    guest_id: str = ""
    reservation_id: str = ""
    authorized_amount: float = 0.0
    frozen_amount: float = 0.0
    used_amount: float = 0.0
    remaining_amount: float = 0.0
    payment_method: str = ""
    card_last_four: str = ""
    auth_time: datetime = field(default_factory=datetime.now)
    release_time: Optional[datetime] = None
    status: str = "ACTIVE"
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'auth_id': self.auth_id,
            'guest_id': self.guest_id,
            'reservation_id': self.reservation_id,
            'authorized_amount': self.authorized_amount,
            'frozen_amount': self.frozen_amount,
            'used_amount': self.used_amount,
            'remaining_amount': self.remaining_amount,
            'payment_method': self.payment_method,
            'card_last_four': self.card_last_four,
            'auth_time': self.auth_time.isoformat(),
            'release_time': self.release_time.isoformat() if self.release_time else None,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class BillingRecord:
    bill_id: str = field(default_factory=generate_id)
    guest_id: str = ""
    reservation_id: Optional[str] = None
    check_in_id: Optional[str] = None
    item_type: str = ""
    description: str = ""
    amount: float = 0.0
    quantity: int = 1
    total_amount: float = 0.0
    transaction_time: datetime = field(default_factory=datetime.now)
    payment_method: Optional[str] = None
    is_paid: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'bill_id': self.bill_id,
            'guest_id': self.guest_id,
            'reservation_id': self.reservation_id,
            'check_in_id': self.check_in_id,
            'item_type': self.item_type,
            'description': self.description,
            'amount': self.amount,
            'quantity': self.quantity,
            'total_amount': self.total_amount,
            'transaction_time': self.transaction_time.isoformat(),
            'payment_method': self.payment_method,
            'is_paid': self.is_paid,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class Recognition:
    recognition_id: str = field(default_factory=generate_id)
    guest_name: str = ""
    guest_phone: str = ""
    submitted_by: str = ""
    submission_time: datetime = field(default_factory=datetime.now)
    content: str = ""
    related_staff: List[str] = field(default_factory=list)
    status: str = ""
    duplicate_check_result: Optional[str] = None
    review_notes: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'recognition_id': self.recognition_id,
            'guest_name': self.guest_name,
            'guest_phone': self.guest_phone,
            'submitted_by': self.submitted_by,
            'submission_time': self.submission_time.isoformat(),
            'content': self.content,
            'related_staff': self.related_staff,
            'status': self.status,
            'duplicate_check_result': self.duplicate_check_result,
            'review_notes': self.review_notes,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class RecognitionReview:
    review_id: str = field(default_factory=generate_id)
    recognition_id: str = ""
    reviewer_id: str = ""
    review_time: datetime = field(default_factory=datetime.now)
    decision: str = ""
    review_comments: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'review_id': self.review_id,
            'recognition_id': self.recognition_id,
            'reviewer_id': self.reviewer_id,
            'review_time': self.review_time.isoformat(),
            'decision': self.decision,
            'review_comments': self.review_comments,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class MeetingRoom:
    room_id: str = field(default_factory=generate_id)
    room_name: str = ""
    room_type: str = ""
    floor: int = 0
    capacity: int = 0
    price_per_hour: float = 0.0
    features: List[str] = field(default_factory=list)
    status: str = "AVAILABLE"
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'room_id': self.room_id,
            'room_name': self.room_name,
            'room_type': self.room_type,
            'floor': self.floor,
            'capacity': self.capacity,
            'price_per_hour': self.price_per_hour,
            'features': self.features,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class MeetingReservation:
    reservation_id: str = field(default_factory=generate_id)
    meeting_room_id: str = ""
    customer_name: str = ""
    customer_phone: str = ""
    customer_level: str = "普通"
    purpose: str = ""
    expected_attendees: int = 0
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    check_in_time: Optional[datetime] = None
    check_out_time: Optional[datetime] = None
    actual_duration_hours: float = 0.0
    setup_needed: bool = False
    setup_completed: bool = False
    total_amount: float = 0.0
    status: str = "PENDING"
    qr_code: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'reservation_id': self.reservation_id,
            'meeting_room_id': self.meeting_room_id,
            'customer_name': self.customer_name,
            'customer_phone': self.customer_phone,
            'customer_level': self.customer_level,
            'purpose': self.purpose,
            'expected_attendees': self.expected_attendees,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'check_in_time': self.check_in_time.isoformat() if self.check_in_time else None,
            'check_out_time': self.check_out_time.isoformat() if self.check_out_time else None,
            'actual_duration_hours': self.actual_duration_hours,
            'setup_needed': self.setup_needed,
            'setup_completed': self.setup_completed,
            'total_amount': self.total_amount,
            'status': self.status,
            'qr_code': self.qr_code,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class Notification:
    notification_id: str = field(default_factory=generate_id)
    recipient_id: str = ""
    recipient_type: str = "guest"
    notification_type: str = ""
    title: str = ""
    content: str = ""
    channel: str = ""
    is_read: bool = False
    read_time: Optional[datetime] = None
    scheduled_time: Optional[datetime] = None
    sent_time: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'notification_id': self.notification_id,
            'recipient_id': self.recipient_id,
            'recipient_type': self.recipient_type,
            'notification_type': self.notification_type,
            'title': self.title,
            'content': self.content,
            'channel': self.channel,
            'is_read': self.is_read,
            'read_time': self.read_time.isoformat() if self.read_time else None,
            'scheduled_time': self.scheduled_time.isoformat() if self.scheduled_time else None,
            'sent_time': self.sent_time.isoformat() if self.sent_time else None,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class TodoItem:
    todo_id: str = field(default_factory=generate_id)
    title: str = ""
    description: str = ""
    assigned_to: Optional[str] = None
    priority: str = "normal"
    due_time: Optional[datetime] = None
    is_completed: bool = False
    completed_time: Optional[datetime] = None
    related_guest_id: Optional[str] = None
    related_room_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'todo_id': self.todo_id,
            'title': self.title,
            'description': self.description,
            'assigned_to': self.assigned_to,
            'priority': self.priority,
            'due_time': self.due_time.isoformat() if self.due_time else None,
            'is_completed': self.is_completed,
            'completed_time': self.completed_time.isoformat() if self.completed_time else None,
            'related_guest_id': self.related_guest_id,
            'related_room_id': self.related_room_id,
            'created_at': self.created_at.isoformat()
        }


class UserStatus(Enum):
    ACTIVE = "正常"
    INACTIVE = "禁用"
    LOCKED = "锁定"


@dataclass
class Permission:
    permission_id: str = field(default_factory=generate_id)
    name: str = ""
    code: str = ""
    description: str = ""
    module: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'permission_id': self.permission_id,
            'name': self.name,
            'code': self.code,
            'description': self.description,
            'module': self.module,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class Role:
    role_id: str = field(default_factory=generate_id)
    name: str = ""
    code: str = ""
    description: str = ""
    level: int = 0
    is_system: bool = False
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'role_id': self.role_id,
            'name': self.name,
            'code': self.code,
            'description': self.description,
            'level': self.level,
            'is_system': self.is_system,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


@dataclass
class User:
    user_id: str = field(default_factory=generate_id)
    username: str = ""
    password_hash: str = ""
    name: str = ""
    email: str = ""
    phone: str = ""
    department: str = ""
    position: str = ""
    status: str = ""
    last_login_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'user_id': self.user_id,
            'username': self.username,
            'name': self.name,
            'email': self.email,
            'phone': self.phone,
            'department': self.department,
            'position': self.position,
            'status': self.status,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


@dataclass
class UserRole:
    id: str = field(default_factory=generate_id)
    user_id: str = ""
    role_id: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'user_id': self.user_id,
            'role_id': self.role_id,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class RolePermission:
    id: str = field(default_factory=generate_id)
    role_id: str = ""
    permission_id: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'role_id': self.role_id,
            'permission_id': self.permission_id,
            'created_at': self.created_at.isoformat()
        }


@dataclass
class AuditLog:
    log_id: str = field(default_factory=generate_id)
    user_id: str = ""
    user_name: str = ""
    action: str = ""
    module: str = ""
    target_type: str = ""
    target_id: str = ""
    details: str = ""
    ip_address: str = ""
    created_at: datetime = field(default_factory=datetime.now)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            'log_id': self.log_id,
            'user_id': self.user_id,
            'user_name': self.user_name,
            'action': self.action,
            'module': self.module,
            'target_type': self.target_type,
            'target_id': self.target_id,
            'details': self.details,
            'ip_address': self.ip_address,
            'created_at': self.created_at.isoformat()
        }

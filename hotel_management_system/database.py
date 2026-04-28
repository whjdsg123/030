import json
import os
from datetime import datetime, date
from typing import Dict, List, Any, Optional, Type, TypeVar
from pathlib import Path

from .models import (
    Guest, Room, Reservation, CheckIn, CheckOut, ServiceRequest,
    GuestHistory, MembershipLevel, PreAuthorization, BillingRecord,
    Recognition, RecognitionReview, MeetingRoom, MeetingReservation,
    Notification, TodoItem,
    Permission, Role, User, UserRole, RolePermission, AuditLog
)

T = TypeVar('T')


class DatabaseManager:
    _instance = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.db_dir = Path(os.path.dirname(os.path.abspath(__file__))) / "data"
        self.db_dir.mkdir(parents=True, exist_ok=True)
        
        self.collections: Dict[str, Dict[str, Any]] = {
            'guests': {},
            'rooms': {},
            'reservations': {},
            'check_ins': {},
            'check_outs': {},
            'service_requests': {},
            'guest_histories': {},
            'membership_levels': {},
            'pre_authorizations': {},
            'billing_records': {},
            'recognitions': {},
            'recognition_reviews': {},
            'meeting_rooms': {},
            'meeting_reservations': {},
            'notifications': {},
            'todo_items': {},
            'permissions': {},
            'roles': {},
            'users': {},
            'user_roles': {},
            'role_permissions': {},
            'audit_logs': {}
        }
        
        self.model_mapping = {
            'guests': Guest,
            'rooms': Room,
            'reservations': Reservation,
            'check_ins': CheckIn,
            'check_outs': CheckOut,
            'service_requests': ServiceRequest,
            'guest_histories': GuestHistory,
            'membership_levels': MembershipLevel,
            'pre_authorizations': PreAuthorization,
            'billing_records': BillingRecord,
            'recognitions': Recognition,
            'recognition_reviews': RecognitionReview,
            'meeting_rooms': MeetingRoom,
            'meeting_reservations': MeetingReservation,
            'notifications': Notification,
            'todo_items': TodoItem,
            'permissions': Permission,
            'roles': Role,
            'users': User,
            'user_roles': UserRole,
            'role_permissions': RolePermission,
            'audit_logs': AuditLog
        }
        
        self._load_all()
        self._initialized = True
    
    def _datetime_handler(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        if isinstance(obj, date):
            return obj.isoformat()
        raise TypeError(f"Object of type {type(obj)} is not JSON serializable")
    
    def _parse_datetime(self, value: Any) -> Any:
        if isinstance(value, str):
            try:
                return datetime.fromisoformat(value)
            except (ValueError, TypeError):
                try:
                    return date.fromisoformat(value)
                except (ValueError, TypeError):
                    return value
        return value
    
    def _save_collection(self, collection_name: str):
        file_path = self.db_dir / f"{collection_name}.json"
        data = {}
        for key, value in self.collections[collection_name].items():
            if hasattr(value, 'to_dict'):
                data[key] = value.to_dict()
            else:
                data[key] = value
        
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2, default=self._datetime_handler)
    
    def _load_collection(self, collection_name: str):
        file_path = self.db_dir / f"{collection_name}.json"
        if not file_path.exists():
            return
        
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        model_class = self.model_mapping.get(collection_name)
        if model_class:
            for key, value in data.items():
                parsed_value = self._parse_dict_dates(value)
                try:
                    instance = model_class(**parsed_value)
                    self.collections[collection_name][key] = instance
                except Exception as e:
                    print(f"Error loading {collection_name}/{key}: {e}")
                    self.collections[collection_name][key] = value
        else:
            self.collections[collection_name] = data
    
    def _parse_dict_dates(self, d: Dict) -> Dict:
        result = {}
        for key, value in d.items():
            if isinstance(value, dict):
                result[key] = self._parse_dict_dates(value)
            elif isinstance(value, list):
                result[key] = [self._parse_datetime(v) if isinstance(v, str) else v for v in value]
            else:
                result[key] = self._parse_datetime(value)
        return result
    
    def _load_all(self):
        for collection_name in self.collections.keys():
            self._load_collection(collection_name)
    
    def save(self, collection_name: str, instance: Any) -> bool:
        try:
            if hasattr(instance, f"{collection_name[:-1]}_id"):
                instance_id = getattr(instance, f"{collection_name[:-1]}_id")
            elif hasattr(instance, 'guest_id') and collection_name == 'guests':
                instance_id = instance.guest_id
            elif hasattr(instance, 'room_id') and collection_name == 'rooms':
                instance_id = instance.room_id
            else:
                raise ValueError(f"Cannot find ID field for {type(instance)}")
            
            self.collections[collection_name][instance_id] = instance
            self._save_collection(collection_name)
            return True
        except Exception as e:
            print(f"Error saving to {collection_name}: {e}")
            return False
    
    def get(self, collection_name: str, instance_id: str) -> Optional[Any]:
        return self.collections[collection_name].get(instance_id)
    
    def get_all(self, collection_name: str) -> List[Any]:
        return list(self.collections[collection_name].values())
    
    def update(self, collection_name: str, instance_id: str, updates: Dict[str, Any]) -> bool:
        if instance_id not in self.collections[collection_name]:
            return False
        
        instance = self.collections[collection_name][instance_id]
        for key, value in updates.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        
        if hasattr(instance, 'updated_at'):
            instance.updated_at = datetime.now()
        
        self._save_collection(collection_name)
        return True
    
    def delete(self, collection_name: str, instance_id: str) -> bool:
        if instance_id in self.collections[collection_name]:
            del self.collections[collection_name][instance_id]
            self._save_collection(collection_name)
            return True
        return False
    
    def find(self, collection_name: str, **filters) -> List[Any]:
        results = []
        for instance in self.collections[collection_name].values():
            match = True
            for key, value in filters.items():
                if not hasattr(instance, key) or getattr(instance, key) != value:
                    match = False
                    break
            if match:
                results.append(instance)
        return results
    
    def find_one(self, collection_name: str, **filters) -> Optional[Any]:
        results = self.find(collection_name, **filters)
        return results[0] if results else None


db = DatabaseManager()

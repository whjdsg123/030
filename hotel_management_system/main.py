import sys
import os
from datetime import datetime, date, timedelta
from typing import List, Optional

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def print_table(data: List[List], headers: List[str] = None):
    if not data:
        return
    
    all_rows = []
    if headers:
        all_rows.append(headers)
    all_rows.extend(data)
    
    col_widths = []
    for i in range(len(all_rows[0])):
        col_widths.append(max(len(str(row[i])) for row in all_rows))
    
    separator = "+" + "+".join("-" * (w + 2) for w in col_widths) + "+"
    
    print(separator)
    for row_idx, row in enumerate(all_rows):
        formatted_row = "| " + " | ".join(str(cell).ljust(col_widths[i]) for i, cell in enumerate(row)) + " |"
        print(formatted_row)
        if row_idx == 0 and headers:
            print(separator)
    print(separator)

from hotel_management_system.models import (
    ReservationStatus, RoomStatus, RoomType, MembershipTier,
    ServiceStatus, PaymentMethod, RecognitionStatus, MeetingRoomType,
    NotificationType, NotificationChannel
)
from hotel_management_system.services import (
    GuestService, RoomService, ReservationService, CheckInService,
    CheckOutService, ServiceRequestService, GuestHistoryService,
    MembershipService, PreAuthorizationService, BillingService,
    RecognitionService, MeetingRoomService, NotificationService
)
from hotel_management_system.database import db


class HotelManagementSystem:
    def __init__(self):
        self.guest_service = GuestService()
        self.room_service = RoomService()
        self.reservation_service = ReservationService()
        self.check_in_service = CheckInService()
        self.check_out_service = CheckOutService()
        self.service_request_service = ServiceRequestService()
        self.guest_history_service = GuestHistoryService()
        self.membership_service = MembershipService()
        self.pre_auth_service = PreAuthorizationService()
        self.billing_service = BillingService()
        self.recognition_service = RecognitionService()
        self.meeting_room_service = MeetingRoomService()
        self.notification_service = NotificationService()
        
        self.check_out_service.set_billing_service(self.billing_service)
        self.check_out_service.set_guest_history_service(self.guest_history_service)
        
        self._initialize_sample_data()
    
    def _initialize_sample_data(self):
        if not self.room_service.get_all_rooms():
            sample_rooms = [
                ("101", 1, RoomType.STANDARD.value, 299.0, 2, ["免费WiFi", "空调"]),
                ("102", 1, RoomType.STANDARD.value, 299.0, 2, ["免费WiFi", "空调"]),
                ("201", 2, RoomType.DELUXE.value, 499.0, 2, ["免费WiFi", "空调", "迷你吧"]),
                ("202", 2, RoomType.DELUXE.value, 499.0, 2, ["免费WiFi", "空调", "迷你吧"]),
                ("301", 3, RoomType.SUITE.value, 899.0, 4, ["免费WiFi", "空调", "迷你吧", "客厅"]),
                ("401", 4, RoomType.EXECUTIVE_SUITE.value, 1599.0, 4, ["免费WiFi", "空调", "迷你吧", "客厅", "行政酒廊权限"]),
            ]
            
            for room_data in sample_rooms:
                self.room_service.create_room(*room_data)
        
        if not self.meeting_room_service.get_all_meeting_rooms():
            sample_meeting_rooms = [
                ("紫荆厅", MeetingRoomType.SMALL_MEETING.value, 1, 10, 200.0, ["投影仪", "白板"]),
                ("牡丹厅", MeetingRoomType.MEDIUM_MEETING.value, 2, 30, 500.0, ["投影仪", "白板", "音响系统"]),
                ("百合厅", MeetingRoomType.LARGE_MEETING.value, 3, 80, 1000.0, ["投影仪", "白板", "音响系统", "同声传译"]),
                ("宴会厅", MeetingRoomType.BANQUET_HALL.value, 1, 200, 3000.0, ["舞台", "音响", "灯光"]),
            ]
            
            for room_data in sample_meeting_rooms:
                self.meeting_room_service.create_meeting_room(*room_data)
    
    def display_menu(self):
        print("\n" + "="*60)
        print("            酒店管理系统 - 主菜单")
        print("="*60)
        print("\n【1. 客人管理】")
        print("   1.1 新增客人")
        print("   1.2 查询客人")
        print("   1.3 查看所有客人")
        print("   1.4 查看客史档案")
        
        print("\n【2. 预订管理】")
        print("   2.1 创建预订")
        print("   2.2 查询预订")
        print("   2.3 取消预订")
        print("   2.4 查看即将到来的预订")
        
        print("\n【3. 入住管理】")
        print("   3.1 办理入住")
        print("   3.2 查看当前在住客人")
        print("   3.3 创建预授权")
        
        print("\n【4. 在店服务】")
        print("   4.1 提交服务请求")
        print("   4.2 查看待处理服务请求")
        print("   4.3 处理服务请求")
        
        print("\n【5. 离店结算】")
        print("   5.1 查看账单")
        print("   5.2 添加消费")
        print("   5.3 办理离店")
        
        print("\n【6. 会员管理】")
        print("   6.1 查看会员等级")
        print("   6.2 更新会员等级")
        
        print("\n【7. 宾客表彰】")
        print("   7.1 提交表扬信")
        print("   7.2 查看待审核表扬信")
        print("   7.3 审核表扬信")
        
        print("\n【8. 会议室预约】")
        print("   8.1 查看可用会议室")
        print("   8.2 预约会议室")
        print("   8.3 会议室扫码入场")
        print("   8.4 会议室离场结算")
        
        print("\n【9. 消息通知与待办】")
        print("   9.1 发送退房提醒")
        print("   9.2 发送叫醒服务")
        print("   9.3 发送遗失物品通知")
        print("   9.4 查看未读通知")
        print("   9.5 查看待办事项")
        print("   9.6 创建待办事项")
        
        print("\n【10. 房间管理】")
        print("   10.1 查看所有房间")
        print("   10.2 查看可用房间")
        
        print("\n【0. 退出系统】")
        print("="*60)
    
    def run(self):
        print("\n欢迎使用酒店管理系统！")
        
        while True:
            self.display_menu()
            choice = input("\n请输入您的选择 (例如: 1.1 或 0): ").strip()
            
            if choice == "0":
                print("\n感谢使用酒店管理系统，再见！")
                break
            
            try:
                self.execute_choice(choice)
            except Exception as e:
                print(f"\n操作出错: {str(e)}")
                import traceback
                traceback.print_exc()
            
            input("\n按 Enter 键继续...")
    
    def execute_choice(self, choice: str):
        choice_map = {
            "1.1": self.add_guest,
            "1.2": self.search_guest,
            "1.3": self.list_all_guests,
            "1.4": self.view_guest_history,
            "2.1": self.create_reservation,
            "2.2": self.search_reservation,
            "2.3": self.cancel_reservation,
            "2.4": self.view_upcoming_reservations,
            "3.1": self.process_check_in,
            "3.2": self.view_active_guests,
            "3.3": self.create_pre_auth,
            "4.1": self.submit_service_request,
            "4.2": self.view_pending_services,
            "4.3": self.process_service_request,
            "5.1": self.view_bill,
            "5.2": self.add_charge,
            "5.3": self.process_check_out,
            "6.1": self.view_membership_levels,
            "6.2": self.update_membership_level,
            "7.1": self.submit_recognition,
            "7.2": self.view_pending_recognitions,
            "7.3": self.review_recognition,
            "8.1": self.view_available_meeting_rooms,
            "8.2": self.reserve_meeting_room,
            "8.3": self.meeting_check_in,
            "8.4": self.meeting_check_out,
            "9.1": self.send_check_out_reminder,
            "9.2": self.send_wake_up_call,
            "9.3": self.send_lost_item_notification,
            "9.4": self.view_unread_notifications,
            "9.5": self.view_todos,
            "9.6": self.create_todo,
            "10.1": self.list_all_rooms,
            "10.2": self.list_available_rooms,
        }
        
        if choice in choice_map:
            choice_map[choice]()
        else:
            print("无效的选择，请重新输入。")
    
    def add_guest(self):
        print("\n--- 新增客人 ---")
        name = input("客人姓名: ").strip()
        id_card = input("身份证号: ").strip()
        phone = input("手机号: ").strip()
        email = input("邮箱 (可选): ").strip()
        address = input("地址 (可选): ").strip()
        
        guest = self.guest_service.create_guest(name, id_card, phone, email, address)
        print(f"\n客人创建成功！客人ID: {guest.guest_id}")
    
    def search_guest(self):
        print("\n--- 查询客人 ---")
        keyword = input("请输入客人姓名、手机号或身份证号: ").strip()
        
        guests = self.guest_service.search_guests(keyword)
        if not guests:
            print("未找到匹配的客人。")
            return
        
        table = [[g.guest_id, g.name, g.phone, g.membership_level or "普通", g.total_stays] for g in guests]
        print_table(table, headers=["客人ID", "姓名", "电话", "会员等级", "入住次数"])
    
    def list_all_guests(self):
        print("\n--- 所有客人 ---")
        guests = self.guest_service.get_all_guests()
        if not guests:
            print("暂无客人数据。")
            return
        
        table = [[g.guest_id, g.name, g.phone, g.membership_level or "普通", g.total_stays, f"¥{g.total_spent:.2f}"] for g in guests]
        print_table(table, headers=["客人ID", "姓名", "电话", "会员等级", "入住次数", "总消费"])
    
    def view_guest_history(self):
        print("\n--- 查看客史档案 ---")
        guest_id = input("请输入客人ID: ").strip()
        
        guest = self.guest_service.get_guest_by_id(guest_id)
        if not guest:
            print("客人不存在。")
            return
        
        summary = self.guest_history_service.get_guest_history_summary(guest_id)
        print(f"\n客人: {guest.name} (ID: {guest_id})")
        print(f"总入住次数: {summary['total_stays']}")
        print(f"总消费: ¥{summary['total_spent']:.2f}")
        print(f"平均评分: {summary['average_rating']}")
        
        histories = self.guest_history_service.get_history_by_guest(guest_id)
        if histories:
            table = [[h.room_number, h.check_in_date, h.check_out_date, f"¥{h.total_amount:.2f}", h.rating or "-"] for h in histories]
            print("\n入住记录:")
            print_table(table, headers=["房间号", "入住日期", "离店日期", "消费金额", "评分"])
    
    def create_reservation(self):
        print("\n--- 创建预订 ---")
        
        guest_id = input("客人ID (新客人请按回车): ").strip()
        if not guest_id:
            print("\n请先创建客人信息:")
            name = input("客人姓名: ").strip()
            id_card = input("身份证号: ").strip()
            phone = input("手机号: ").strip()
            guest = self.guest_service.create_guest(name, id_card, phone)
            guest_id = guest.guest_id
            print(f"客人创建成功，ID: {guest_id}")
        else:
            guest = self.guest_service.get_guest_by_id(guest_id)
            if not guest:
                print("客人不存在。")
                return
        
        print("\n可用房型:")
        room_types = [(t.value, t.name) for t in RoomType]
        for i, (name, code) in enumerate(room_types, 1):
            print(f"{i}. {name}")
        
        type_choice = input("\n请选择房型编号: ").strip()
        try:
            type_index = int(type_choice) - 1
            room_type = room_types[type_index][0]
        except (ValueError, IndexError):
            print("无效的选择。")
            return
        
        today = date.today()
        check_in_str = input(f"\n入住日期 (YYYY-MM-DD，默认今天 {today}): ").strip()
        check_in_date = today if not check_in_str else datetime.strptime(check_in_str, "%Y-%m-%d").date()
        
        check_out_str = input(f"离店日期 (YYYY-MM-DD，默认后天 {today + timedelta(days=2)}): ").strip()
        check_out_date = today + timedelta(days=2) if not check_out_str else datetime.strptime(check_out_str, "%Y-%m-%d").date()
        
        guests_str = input("入住人数 (默认1): ").strip()
        number_of_guests = int(guests_str) if guests_str else 1
        
        special_requests = input("特殊需求 (可选): ").strip()
        deposit_str = input("已付押金 (可选，默认0): ").strip()
        deposit = float(deposit_str) if deposit_str else 0.0
        
        try:
            reservation = self.reservation_service.create_reservation(
                guest, room_type, check_in_date, check_out_date,
                number_of_guests, special_requests, deposit
            )
            print(f"\n预订创建成功！")
            print(f"预订ID: {reservation.reservation_id}")
            print(f"房号: {self.room_service.get_room_by_id(reservation.room_id).room_number if reservation.room_id else '未分配'}")
            print(f"总金额: ¥{reservation.total_amount:.2f}")
        except ValueError as e:
            print(f"创建预订失败: {str(e)}")
    
    def search_reservation(self):
        print("\n--- 查询预订 ---")
        reservation_id = input("请输入预订ID: ").strip()
        
        reservation = self.reservation_service.get_reservation_by_id(reservation_id)
        if not reservation:
            print("预订不存在。")
            return
        
        room = self.room_service.get_room_by_id(reservation.room_id) if reservation.room_id else None
        guest = self.guest_service.get_guest_by_id(reservation.guest_id)
        
        print(f"\n预订详情:")
        print(f"预订ID: {reservation.reservation_id}")
        print(f"客人: {guest.name if guest else '未知'}")
        print(f"房型: {reservation.room_type}")
        print(f"房间号: {room.room_number if room else '未分配'}")
        print(f"入住日期: {reservation.check_in_date}")
        print(f"离店日期: {reservation.check_out_date}")
        print(f"状态: {reservation.status}")
        print(f"总金额: ¥{reservation.total_amount:.2f}")
        print(f"已付押金: ¥{reservation.deposit_paid:.2f}")
    
    def cancel_reservation(self):
        print("\n--- 取消预订 ---")
        reservation_id = input("请输入预订ID: ").strip()
        
        if self.reservation_service.cancel_reservation(reservation_id):
            print("预订已取消。")
        else:
            print("取消预订失败，请检查预订状态。")
    
    def view_upcoming_reservations(self):
        print("\n--- 即将到来的预订 (7天内) ---")
        reservations = self.reservation_service.get_upcoming_reservations(7)
        
        if not reservations:
            print("暂无即将到来的预订。")
            return
        
        table = []
        for r in reservations:
            guest = self.guest_service.get_guest_by_id(r.guest_id)
            room = self.room_service.get_room_by_id(r.room_id) if r.room_id else None
            table.append([
                r.reservation_id,
                guest.name if guest else "未知",
                r.room_type,
                room.room_number if room else "未分配",
                r.check_in_date,
                r.check_out_date,
                f"¥{r.total_amount:.2f}"
            ])
        
        print_table(table, headers=["预订ID", "客人", "房型", "房号", "入住日期", "离店日期", "金额"])
    
    def process_check_in(self):
        print("\n--- 办理入住 ---")
        reservation_id = input("请输入预订ID: ").strip()
        
        reservation = self.reservation_service.get_reservation_by_id(reservation_id)
        if not reservation:
            print("预订不存在。")
            return
        
        if reservation.status != ReservationStatus.CONFIRMED.value:
            print(f"预订状态为 {reservation.status}，无法办理入住。")
            return
        
        notes = input("入住备注 (可选): ").strip()
        
        try:
            check_in = self.check_in_service.check_in(reservation_id, notes)
            room = self.room_service.get_room_by_id(check_in.room_id)
            print(f"\n入住办理成功！")
            print(f"入住ID: {check_in.check_in_id}")
            print(f"房间号: {room.room_number if room else '未知'}")
            print(f"入住时间: {check_in.actual_check_in_time}")
        except ValueError as e:
            print(f"办理入住失败: {str(e)}")
    
    def view_active_guests(self):
        print("\n--- 当前在住客人 ---")
        check_ins = self.check_in_service.get_active_check_ins()
        
        if not check_ins:
            print("暂无在住客人。")
            return
        
        table = []
        for ci in check_ins:
            guest = self.guest_service.get_guest_by_id(ci.guest_id)
            room = self.room_service.get_room_by_id(ci.room_id)
            table.append([
                ci.check_in_id,
                guest.name if guest else "未知",
                room.room_number if room else "未知",
                ci.actual_check_in_time.strftime("%Y-%m-%d %H:%M"),
                ci.expected_check_out_time.strftime("%Y-%m-%d") if ci.expected_check_out_time else "未知"
            ])
        
        print_table(table, headers=["入住ID", "客人", "房号", "入住时间", "预计离店"])
    
    def create_pre_auth(self):
        print("\n--- 创建预授权 ---")
        reservation_id = input("请输入预订ID: ").strip()
        
        reservation = self.reservation_service.get_reservation_by_id(reservation_id)
        if not reservation:
            print("预订不存在。")
            return
        
        guest = self.guest_service.get_guest_by_id(reservation.guest_id)
        print(f"客人: {guest.name if guest else '未知'}")
        print(f"预计金额: ¥{reservation.total_amount:.2f}")
        
        expected_amount = reservation.total_amount
        print(f"\n支付方式:")
        payment_methods = [(m.value, m.name) for m in PaymentMethod]
        for i, (name, code) in enumerate(payment_methods, 1):
            print(f"{i}. {name}")
        
        method_choice = input("请选择支付方式编号: ").strip()
        try:
            method_index = int(method_choice) - 1
            payment_method = payment_methods[method_index][0]
        except (ValueError, IndexError):
            print("无效的选择。")
            return
        
        card_last_four = ""
        if payment_method in [PaymentMethod.CREDIT_CARD.value, PaymentMethod.DEBIT_CARD.value]:
            card_last_four = input("卡号后四位: ").strip()[-4:]
        
        try:
            pre_auth = self.pre_auth_service.create_pre_auth(
                guest.guest_id, reservation_id, expected_amount, payment_method, card_last_four
            )
            print(f"\n预授权创建成功！")
            print(f"授权ID: {pre_auth.auth_id}")
            print(f"授权金额: ¥{pre_auth.authorized_amount:.2f}")
            print(f"冻结金额: ¥{pre_auth.frozen_amount:.2f}")
        except ValueError as e:
            print(f"创建预授权失败: {str(e)}")
    
    def submit_service_request(self):
        print("\n--- 提交服务请求 ---")
        guest_id = input("客人ID: ").strip()
        room_id = input("房间ID (可选): ").strip()
        
        service_types = ["客房清洁", "送餐服务", "维修服务", "叫醒服务", "其他"]
        print("\n服务类型:")
        for i, st in enumerate(service_types, 1):
            print(f"{i}. {st}")
        
        type_choice = input("请选择服务类型编号: ").strip()
        try:
            type_index = int(type_choice) - 1
            service_type = service_types[type_index]
        except (ValueError, IndexError):
            print("无效的选择。")
            return
        
        description = input("服务描述: ").strip()
        
        priorities = ["低", "普通", "高", "紧急"]
        print("\n优先级:")
        for i, p in enumerate(priorities, 1):
            print(f"{i}. {p}")
        
        priority_choice = input("请选择优先级 (默认2-普通): ").strip() or "2"
        try:
            priority_index = int(priority_choice) - 1
            priority = priorities[priority_index]
        except (ValueError, IndexError):
            priority = "普通"
        
        request = self.service_request_service.create_service_request(
            guest_id, room_id, service_type, description, priority
        )
        print(f"\n服务请求提交成功！请求ID: {request.service_id}")
    
    def view_pending_services(self):
        print("\n--- 待处理服务请求 ---")
        requests = self.service_request_service.get_pending_requests()
        
        if not requests:
            print("暂无待处理的服务请求。")
            return
        
        table = [[r.service_id, r.service_type, r.priority, r.description, r.request_time.strftime("%Y-%m-%d %H:%M")] for r in requests]
        print_table(table, headers=["请求ID", "类型", "优先级", "描述", "提交时间"])
    
    def process_service_request(self):
        print("\n--- 处理服务请求 ---")
        request_id = input("请输入服务请求ID: ").strip()
        
        request = self.service_request_service.get_request_by_id(request_id)
        if not request:
            print("服务请求不存在。")
            return
        
        print(f"\n请求详情:")
        print(f"类型: {request.service_type}")
        print(f"描述: {request.description}")
        print(f"当前状态: {request.status}")
        
        if request.status == ServiceStatus.PENDING.value:
            staff_id = input("分配员工ID: ").strip()
            if self.service_request_service.assign_request(request_id, staff_id):
                print("服务请求已分配，状态更新为处理中。")
            else:
                print("分配失败。")
        elif request.status == ServiceStatus.IN_PROGRESS.value:
            notes = input("完成备注: ").strip()
            if self.service_request_service.complete_request(request_id, notes):
                print("服务请求已完成。")
            else:
                print("操作失败。")
        else:
            print("该请求无法处理。")
    
    def view_bill(self):
        print("\n--- 查看账单 ---")
        guest_id = input("请输入客人ID: ").strip()
        
        bills = self.billing_service.get_bill_by_guest(guest_id)
        if not bills:
            print("暂无账单记录。")
            return
        
        table = [[b.bill_id, b.item_type, b.description, b.amount, b.quantity, f"¥{b.total_amount:.2f}", "已付" if b.is_paid else "未付"] for b in bills]
        print_table(table, headers=["账单ID", "类型", "描述", "单价", "数量", "小计", "状态"])
        
        total = self.billing_service.calculate_total_bill(guest_id)
        print(f"\n未付总金额: ¥{total:.2f}")
    
    def add_charge(self):
        print("\n--- 添加消费 ---")
        guest_id = input("客人ID: ").strip()
        reservation_id = input("预订ID (可选): ").strip() or None
        
        item_types = ["房费", "餐饮", "酒水", "洗衣", "通讯", "迷你吧", "其他"]
        print("\n消费类型:")
        for i, it in enumerate(item_types, 1):
            print(f"{i}. {it}")
        
        type_choice = input("请选择消费类型编号: ").strip()
        try:
            type_index = int(type_choice) - 1
            item_type = item_types[type_index]
        except (ValueError, IndexError):
            print("无效的选择。")
            return
        
        description = input("消费描述: ").strip()
        amount_str = input("单价: ").strip()
        try:
            amount = float(amount_str)
        except ValueError:
            print("无效的金额。")
            return
        
        quantity_str = input("数量 (默认1): ").strip() or "1"
        try:
            quantity = int(quantity_str)
        except ValueError:
            quantity = 1
        
        try:
            bill = self.billing_service.add_charge(
                guest_id, item_type, description, amount, quantity, reservation_id
            )
            print(f"\n消费添加成功！账单ID: {bill.bill_id}, 金额: ¥{bill.total_amount:.2f}")
        except ValueError as e:
            print(f"添加消费失败: {str(e)}")
    
    def process_check_out(self):
        print("\n--- 办理离店 ---")
        check_in_id = input("请输入入住ID: ").strip()
        
        check_in = self.check_in_service.get_check_in_by_id(check_in_id)
        if not check_in:
            print("入住记录不存在。")
            return
        
        reservation = self.reservation_service.get_reservation_by_id(check_in.reservation_id)
        if reservation:
            print(f"客人ID: {reservation.guest_id}")
            total = self.billing_service.calculate_total_bill(reservation.guest_id, check_in_id)
            print(f"应付金额: ¥{total:.2f}")
        
        print("\n支付方式:")
        payment_methods = [(m.value, m.name) for m in PaymentMethod]
        for i, (name, code) in enumerate(payment_methods, 1):
            print(f"{i}. {name}")
        
        method_choice = input("请选择支付方式编号: ").strip()
        try:
            method_index = int(method_choice) - 1
            payment_method = payment_methods[method_index][0]
        except (ValueError, IndexError):
            print("无效的选择。")
            return
        
        notes = input("离店备注 (可选): ").strip()
        
        try:
            check_out = self.check_out_service.check_out(check_in_id, payment_method, notes)
            print(f"\n离店办理成功！")
            print(f"总消费: ¥{check_out.total_charges:.2f}")
            print(f"支付方式: {check_out.payment_method}")
        except ValueError as e:
            print(f"办理离店失败: {str(e)}")
    
    def view_membership_levels(self):
        print("\n--- 会员等级 ---")
        levels = self.membership_service.get_all_levels()
        
        table = [[l.tier_name, l.min_stays, f"¥{l.min_spent:.0f}", f"{l.discount_percentage}%", f"{l.pre_auth_multiplier}x", ", ".join(l.benefits)] for l in levels]
        print_table(table, headers=["等级", "最小入住", "最小消费", "折扣", "预授权倍数", "权益"])
    
    def update_membership_level(self):
        print("\n--- 更新会员等级 ---")
        guest_id = input("请输入客人ID: ").strip()
        
        guest = self.guest_service.get_guest_by_id(guest_id)
        if not guest:
            print("客人不存在。")
            return
        
        print(f"当前会员等级: {guest.membership_level or '普通'}")
        print(f"总入住次数: {guest.total_stays}")
        print(f"总消费: ¥{guest.total_spent:.2f}")
        
        if self.membership_service.update_guest_membership(guest_id):
            updated_guest = self.guest_service.get_guest_by_id(guest_id)
            print(f"会员等级已更新为: {updated_guest.membership_level}")
        else:
            print("会员等级无变化。")
    
    def submit_recognition(self):
        print("\n--- 提交表扬信 ---")
        guest_name = input("客人姓名: ").strip()
        guest_phone = input("客人电话: ").strip()
        submitted_by = input("提交员工: ").strip()
        content = input("表扬信内容: ").strip()
        related_staff_str = input("相关员工 (逗号分隔，可选): ").strip()
        related_staff = [s.strip() for s in related_staff_str.split(",")] if related_staff_str else []
        
        try:
            recognition = self.recognition_service.submit_recognition(
                guest_name, guest_phone, submitted_by, content, related_staff
            )
            print(f"\n表扬信提交成功！")
            print(f"表扬信ID: {recognition.recognition_id}")
            print(f"状态: {recognition.status}")
            if recognition.duplicate_check_result:
                print(f"查重结果: {recognition.duplicate_check_result}")
        except Exception as e:
            print(f"提交失败: {str(e)}")
    
    def view_pending_recognitions(self):
        print("\n--- 待审核表扬信 ---")
        recognitions = self.recognition_service.get_pending_reviews()
        
        if not recognitions:
            print("暂无待审核的表扬信。")
            return
        
        table = [[r.recognition_id, r.guest_name, r.submitted_by, r.content[:50] + "...", r.submission_time.strftime("%Y-%m-%d %H:%M")] for r in recognitions]
        print_table(table, headers=["ID", "客人", "提交人", "内容摘要", "提交时间"])
    
    def review_recognition(self):
        print("\n--- 审核表扬信 ---")
        recognition_id = input("请输入表扬信ID: ").strip()
        
        recognition = self.recognition_service.get_recognition_by_id(recognition_id)
        if not recognition:
            print("表扬信不存在。")
            return
        
        print(f"\n表扬信详情:")
        print(f"客人: {recognition.guest_name}")
        print(f"提交人: {recognition.submitted_by}")
        print(f"内容: {recognition.content}")
        print(f"当前状态: {recognition.status}")
        
        if recognition.status != RecognitionStatus.PENDING_REVIEW.value:
            print("该表扬信不在待审核状态。")
            return
        
        reviewer_id = input("审核人ID: ").strip()
        print("\n1. 通过")
        print("2. 拒绝")
        decision_choice = input("请选择: ").strip()
        
        decision = "APPROVED" if decision_choice == "1" else "REJECTED"
        comments = input("审核意见 (可选): ").strip()
        
        try:
            review = self.recognition_service.review_recognition(
                recognition_id, reviewer_id, decision, comments
            )
            print(f"\n审核完成！决定: {'通过' if decision == 'APPROVED' else '拒绝'}")
        except ValueError as e:
            print(f"审核失败: {str(e)}")
    
    def view_available_meeting_rooms(self):
        print("\n--- 查看可用会议室 ---")
        date_str = input("查询日期 (YYYY-MM-DD，默认今天): ").strip()
        query_date = date.today() if not date_str else datetime.strptime(date_str, "%Y-%m-%d").date()
        
        start_time = datetime.combine(query_date, datetime.min.time().replace(hour=8))
        end_time = datetime.combine(query_date, datetime.min.time().replace(hour=22))
        
        rooms = self.meeting_room_service.get_available_rooms(start_time, end_time)
        
        if not rooms:
            print("暂无可用的会议室。")
            return
        
        table = [[r.room_name, r.room_type, f"{r.floor}楼", r.capacity, f"¥{r.price_per_hour:.0f}/小时", ", ".join(r.features)] for r in rooms]
        print_table(table, headers=["名称", "类型", "楼层", "容量", "价格", "设施"])
    
    def reserve_meeting_room(self):
        print("\n--- 预约会议室 ---")
        
        rooms = self.meeting_room_service.get_all_meeting_rooms()
        if not rooms:
            print("暂无会议室。")
            return
        
        print("\n可用会议室:")
        for i, r in enumerate(rooms, 1):
            print(f"{i}. {r.room_name} ({r.room_type}, 容量{r.capacity}人, ¥{r.price_per_hour}/小时)")
        
        room_choice = input("\n请选择会议室编号: ").strip()
        try:
            room_index = int(room_choice) - 1
            room = rooms[room_index]
        except (ValueError, IndexError):
            print("无效的选择。")
            return
        
        customer_name = input("客户姓名: ").strip()
        customer_phone = input("客户电话: ").strip()
        
        print("\n客户级别:")
        levels = ["普通", "白银", "黄金", "白金", "钻石"]
        for i, l in enumerate(levels, 1):
            print(f"{i}. {l}")
        
        level_choice = input("请选择客户级别 (默认1-普通): ").strip() or "1"
        try:
            level_index = int(level_choice) - 1
            customer_level = levels[level_index]
        except (ValueError, IndexError):
            customer_level = "普通"
        
        purpose = input("用途: ").strip()
        attendees_str = input("预计人数: ").strip()
        try:
            attendees = int(attendees_str)
        except ValueError:
            attendees = 0
        
        today = date.today()
        date_str = input(f"日期 (YYYY-MM-DD，默认今天 {today}): ").strip()
        use_date = today if not date_str else datetime.strptime(date_str, "%Y-%m-%d").date()
        
        start_hour = input("开始时间 (小时，如 9 表示9点): ").strip()
        end_hour = input("结束时间 (小时，如 12 表示12点): ").strip()
        
        try:
            start_time = datetime.combine(use_date, time(int(start_hour), 0))
            end_time = datetime.combine(use_date, time(int(end_hour), 0))
        except (ValueError, TypeError):
            print("无效的时间。")
            return
        
        setup_needed = input("是否需要翻台准备? (y/n): ").strip().lower() == "y"
        
        try:
            reservation = self.meeting_room_service.reserve_meeting_room(
                room.room_id, customer_name, customer_phone, customer_level,
                purpose, attendees, start_time, end_time, setup_needed
            )
            print(f"\n预约成功！")
            print(f"预约ID: {reservation.reservation_id}")
            print(f"会议室: {room.room_name}")
            print(f"时间: {start_time.strftime('%Y-%m-%d %H:%M')} - {end_time.strftime('%H:%M')}")
            print(f"总金额: ¥{reservation.total_amount:.2f}")
            print(f"入场二维码: {reservation.qr_code}")
        except ValueError as e:
            print(f"预约失败: {str(e)}")
    
    def meeting_check_in(self):
        print("\n--- 会议室扫码入场 ---")
        reservation_id = input("预约ID: ").strip()
        qr_code = input("二维码: ").strip()
        
        try:
            if self.meeting_room_service.check_in_meeting(reservation_id, qr_code):
                print("入场成功！")
            else:
                print("入场失败。")
        except ValueError as e:
            print(f"入场失败: {str(e)}")
    
    def meeting_check_out(self):
        print("\n--- 会议室离场结算 ---")
        reservation_id = input("预约ID: ").strip()
        
        try:
            if self.meeting_room_service.check_out_meeting(reservation_id):
                reservation = self.meeting_room_service.get_reservation_by_id(reservation_id)
                print(f"离场成功！")
                print(f"实际使用时长: {reservation.actual_duration_hours:.2f} 小时")
            else:
                print("离场失败。")
        except ValueError as e:
            print(f"离场失败: {str(e)}")
    
    def send_check_out_reminder(self):
        print("\n--- 发送退房提醒 ---")
        guest_id = input("客人ID: ").strip()
        
        check_out_time_str = input("退房时间 (YYYY-MM-DD HH:MM): ").strip()
        try:
            check_out_time = datetime.strptime(check_out_time_str, "%Y-%m-%d %H:%M")
        except ValueError:
            print("无效的时间格式。")
            return
        
        notification = self.notification_service.send_check_out_reminder(guest_id, check_out_time)
        print(f"\n提醒已发送！通知ID: {notification.notification_id}")
    
    def send_wake_up_call(self):
        print("\n--- 发送叫醒服务 ---")
        guest_id = input("客人ID: ").strip()
        
        wake_up_time_str = input("叫醒时间 (YYYY-MM-DD HH:MM): ").strip()
        try:
            wake_up_time = datetime.strptime(wake_up_time_str, "%Y-%m-%d %H:%M")
        except ValueError:
            print("无效的时间格式。")
            return
        
        notification = self.notification_service.send_wake_up_call(guest_id, wake_up_time)
        print(f"\n叫醒服务已设置！通知ID: {notification.notification_id}")
    
    def send_lost_item_notification(self):
        print("\n--- 发送遗失物品通知 ---")
        guest_id = input("客人ID: ").strip()
        item_description = input("物品描述: ").strip()
        
        notification = self.notification_service.send_lost_item_notification(guest_id, item_description)
        print(f"\n通知已发送！通知ID: {notification.notification_id}")
    
    def view_unread_notifications(self):
        print("\n--- 未读通知 ---")
        recipient_id = input("接收人ID (留空查看所有): ").strip()
        
        if recipient_id:
            notifications = self.notification_service.get_unread_notifications(recipient_id)
        else:
            notifications = [n for n in self.notification_service.get_all_notifications() if not n.is_read]
        
        if not notifications:
            print("暂无未读通知。")
            return
        
        table = [[n.notification_id, n.notification_type, n.title, n.content[:50] + "...", n.channel, n.created_at.strftime("%Y-%m-%d %H:%M")] for n in notifications]
        print_table(table, headers=["ID", "类型", "标题", "内容摘要", "渠道", "时间"])
    
    def view_todos(self):
        print("\n--- 待办事项 ---")
        assigned_to = input("分配给 (留空查看所有): ").strip()
        
        todos = self.notification_service.get_pending_todos(assigned_to if assigned_to else None)
        
        if not todos:
            print("暂无待办事项。")
            return
        
        table = []
        for t in todos:
            table.append([
                t.todo_id,
                t.title,
                t.description[:40] + "..." if len(t.description) > 40 else t.description,
                t.assigned_to or "未分配",
                t.priority,
                t.due_time.strftime("%Y-%m-%d %H:%M") if t.due_time else "无"
            ])
        
        print_table(table, headers=["ID", "标题", "描述", "分配给", "优先级", "截止时间"])
        
        complete_choice = input("\n是否要完成某个待办? (输入ID或回车跳过): ").strip()
        if complete_choice:
            if self.notification_service.complete_todo(complete_choice):
                print("待办已完成！")
            else:
                print("操作失败。")
    
    def create_todo(self):
        print("\n--- 创建待办事项 ---")
        title = input("标题: ").strip()
        description = input("描述: ").strip()
        assigned_to = input("分配给 (可选): ").strip() or None
        
        priorities = ["低", "normal", "高", "紧急"]
        print("\n优先级:")
        for i, p in enumerate(priorities, 1):
            print(f"{i}. {p}")
        
        priority_choice = input("请选择优先级 (默认2-normal): ").strip() or "2"
        try:
            priority_index = int(priority_choice) - 1
            priority = priorities[priority_index]
        except (ValueError, IndexError):
            priority = "normal"
        
        due_time_str = input("截止时间 (YYYY-MM-DD HH:MM，可选): ").strip()
        due_time = None
        if due_time_str:
            try:
                due_time = datetime.strptime(due_time_str, "%Y-%m-%d %H:%M")
            except ValueError:
                print("无效的时间格式，将不设置截止时间。")
        
        todo = self.notification_service.create_todo(
            title, description, assigned_to, priority, due_time
        )
        print(f"\n待办创建成功！ID: {todo.todo_id}")
    
    def list_all_rooms(self):
        print("\n--- 所有房间 ---")
        rooms = self.room_service.get_all_rooms()
        
        if not rooms:
            print("暂无房间数据。")
            return
        
        table = [[r.room_number, r.room_type, f"{r.floor}楼", f"¥{r.price_per_night:.0f}/晚", r.capacity, r.status] for r in rooms]
        print_table(table, headers=["房号", "类型", "楼层", "价格", "容量", "状态"])
    
    def list_available_rooms(self):
        print("\n--- 可用房间 ---")
        
        print("\n房型 (留空查看所有):")
        room_types = [(t.value, t.name) for t in RoomType]
        for i, (name, code) in enumerate(room_types, 1):
            print(f"{i}. {name}")
        
        type_choice = input("\n请选择房型编号: ").strip()
        room_type = None
        if type_choice:
            try:
                type_index = int(type_choice) - 1
                room_type = room_types[type_index][0]
            except (ValueError, IndexError):
                print("无效的选择，将显示所有可用房间。")
        
        rooms = self.room_service.get_available_rooms(room_type)
        
        if not rooms:
            print("暂无可用房间。")
            return
        
        table = [[r.room_number, r.room_type, f"{r.floor}楼", f"¥{r.price_per_night:.0f}/晚", r.capacity, ", ".join(r.features)] for r in rooms]
        print_table(table, headers=["房号", "类型", "楼层", "价格", "容量", "设施"])


def main():
    try:
        system = HotelManagementSystem()
        system.run()
    except KeyboardInterrupt:
        print("\n\n系统已退出。")
    except Exception as e:
        print(f"\n系统错误: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

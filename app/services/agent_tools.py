"""
AI Agent Tools - AUTONOMOUS ACTION SYSTEM
Agent makes decisions and takes real actions to reduce churn
"""

import json
from pathlib import Path
from typing import Optional, Dict, Any, List
import logging
from datetime import datetime, timedelta
import uuid

logger = logging.getLogger("agent_tools")

class AgentTools:
    """Autonomous AI agent with decision-making and action-taking capabilities"""
    
    def __init__(self):
        self.data_dir = Path("data")
        self.data_dir.mkdir(exist_ok=True)
        
        self.orders = self._load_json("orders.json")
        self.products = self._load_json("products.json")
        self.tracking = self._load_json("tracking.json")
        self.coupons = self._load_json("coupons.json")
        self.returns = self._load_json("returns.json")
        self.support_tickets = self._load_json("support_tickets.json")
        self.actions_taken = []
    
    def _load_json(self, filename: str) -> Dict:
        try:
            file_path = self.data_dir / filename
            if file_path.exists():
                with open(file_path, 'r') as f:
                    return json.load(f)
            return {}
        except Exception as e:
            logger.error(f"Error loading {filename}: {e}")
            return {}
    
    def _save_json(self, filename: str, data: Dict):
        try:
            with open(self.data_dir / filename, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving {filename}: {e}")
    
    def _log_action(self, action_type: str, details: Dict):
        log_entry = {
            "timestamp": datetime.now().isoformat(),
            "action": action_type,
            "details": details
        }
        self.actions_taken.append(log_entry)
        logger.info(f"🤖 ACTION: {action_type} - {details}")
    
    # === LOOKUP METHODS ===
    
    def get_order_status(self, order_id: str) -> Optional[Dict[str, Any]]:
        """Look up order"""
        return self.orders.get(str(order_id).strip())
    
    def get_tracking_info(self, tracking_number: str) -> Optional[Dict[str, Any]]:
        """Get tracking"""
        return self.tracking.get(str(tracking_number).strip())
    
    def get_product_info(self, sku: str) -> Optional[Dict[str, Any]]:
        """Get product"""
        return self.products.get(str(sku).strip().upper())
    
    def get_coupon_info(self, code: str) -> Optional[Dict[str, Any]]:
        """Get coupon details"""
        return self.coupons.get(str(code).strip().upper())
    
    def get_return_info(self, rma_id: str) -> Optional[Dict[str, Any]]:
        """Get return/RMA details"""
        return self.returns.get(str(rma_id).strip().upper())
    
    def get_support_ticket(self, ticket_id: str) -> Optional[Dict[str, Any]]:
        """Get support ticket details"""
        return self.support_tickets.get(str(ticket_id).strip().upper())
    
    # === ACTION METHODS ===
    
    def apply_discount_code(self, order_id: str, coupon_code: str, reason: str) -> Dict[str, Any]:
        """Apply discount autonomously"""
        order = self.get_order_status(order_id)
        if not order:
            return {"success": False, "message": "Order not found"}
        
        # Use coupon data for validation
        coupon = self.get_coupon_info(coupon_code)
        if not coupon or not coupon.get('active'):
            return {"success": False, "message": "Invalid or inactive coupon"}
        
        percent = coupon['value']
        discount = order['total'] * (percent / 100)
        
        # Apply max discount limit if specified
        if 'max_discount' in coupon:
            discount = min(discount, coupon['max_discount'])
        
        new_total = order['total'] - discount
        
        order['discount_applied'] = {
            "code": coupon_code,
            "amount": round(discount, 2),
            "reason": reason,
            "applied_at": datetime.now().isoformat()
        }
        order['total'] = round(new_total, 2)
        self._save_json("orders.json", self.orders)
        
        self._log_action("DISCOUNT_APPLIED", {
            "order_id": order_id,
            "code": coupon_code,
            "saved": f"${discount:.2f}"
        })
        
        return {
            "success": True,
            "discount_code": coupon_code,
            "discount_amount": round(discount, 2),
            "new_total": round(new_total, 2),
            "message": f"✅ Applied {percent}% discount - You saved ${discount:.2f}!"
        }
    
    def issue_refund(self, order_id: str, amount: float, reason: str) -> Dict[str, Any]:
        """Issue refund autonomously"""
        order = self.get_order_status(order_id)
        if not order:
            return {"success": False, "message": "Order not found"}
        
        if amount > order['total']:
            amount = order['total']
        
        refund_id = f"REF-{uuid.uuid4().hex[:8].upper()}"
        
        order['refund'] = {
            "refund_id": refund_id,
            "amount": round(amount, 2),
            "reason": reason,
            "status": "processed",
            "processed_at": datetime.now().isoformat()
        }
        self._save_json("orders.json", self.orders)
        
        self._log_action("REFUND_ISSUED", {
            "order_id": order_id,
            "refund_id": refund_id,
            "amount": f"${amount:.2f}"
        })
        
        return {
            "success": True,
            "refund_id": refund_id,
            "amount": round(amount, 2),
            "message": f"✅ Refund ${amount:.2f} processed successfully! ID: {refund_id}"
        }
    
    def upgrade_shipping(self, order_id: str, reason: str) -> Dict[str, Any]:
        """Upgrade shipping autonomously"""
        order = self.get_order_status(order_id)
        if not order:
            return {"success": False, "message": "Order not found"}
        
        if order['status'] not in ['processing', 'shipped']:
            return {"success": False, "message": "Cannot upgrade this order"}
        
        old_delivery = order.get('estimated_delivery')
        if old_delivery:
            new_delivery = (datetime.fromisoformat(old_delivery) - timedelta(days=3)).strftime('%Y-%m-%d')
        else:
            new_delivery = (datetime.now() + timedelta(days=2)).strftime('%Y-%m-%d')
        
        order['shipping_upgrade'] = {
            "upgraded_to": "Express",
            "reason": reason,
            "upgraded_at": datetime.now().isoformat(),
            "new_delivery": new_delivery
        }
        order['estimated_delivery'] = new_delivery
        self._save_json("orders.json", self.orders)
        
        self._log_action("SHIPPING_UPGRADED", {
            "order_id": order_id,
            "new_delivery": new_delivery
        })
        
        return {
            "success": True,
            "new_delivery": new_delivery,
            "message": f"✅ Upgraded to Express! New delivery: {new_delivery}"
        }
    
    def offer_compensation(self, order_id: str, comp_type: str, value: float, reason: str) -> Dict[str, Any]:
        """Offer compensation autonomously"""
        order = self.get_order_status(order_id)
        if not order:
            return {"success": False, "message": "Order not found"}
        
        comp_id = f"COMP-{uuid.uuid4().hex[:8].upper()}"
        
        if 'compensations' not in order:
            order['compensations'] = []
        
        order['compensations'].append({
            "comp_id": comp_id,
            "type": comp_type,
            "value": value,
            "reason": reason,
            "offered_at": datetime.now().isoformat()
        })
        self._save_json("orders.json", self.orders)
        
        self._log_action("COMPENSATION_OFFERED", {
            "comp_id": comp_id,
            "type": comp_type,
            "value": f"${value:.2f}"
        })
        
        return {
            "success": True,
            "comp_id": comp_id,
            "message": f"✅ {comp_type} ${value:.2f} added! Code: {comp_id}"
        }
    
    def create_support_ticket(self, order_id: str, category: str, description: str, priority: str = "medium") -> Dict[str, Any]:
        """Create support ticket"""
        ticket_id = f"TKT-{uuid.uuid4().hex[:6].upper()}"
        
        self._log_action("TICKET_CREATED", {
            "ticket_id": ticket_id,
            "priority": priority
        })
        
        return {
            "success": True,
            "ticket_id": ticket_id,
            "message": f"✅ Ticket {ticket_id} created - {priority} priority"
        }
    
    def initiate_return_process(self, order_id: str, items: List[str], reason: str) -> Dict[str, Any]:
        """Start return process"""
        order = self.get_order_status(order_id)
        if not order:
            return {"success": False, "message": "Order not found"}
        
        return_id = f"RMA-{uuid.uuid4().hex[:8].upper()}"
        label = f"LABEL-{uuid.uuid4().hex[:8].upper()}"
        
        self._log_action("RETURN_INITIATED", {
            "return_id": return_id,
            "order_id": order_id
        })
        
        return {
            "success": True,
            "return_id": return_id,
            "return_label": label,
            "message": f"✅ Return {return_id} approved! Label: {label}"
        }
    
    def schedule_callback(self, phone: str, preferred_time: str, topic: str) -> Dict[str, Any]:
        """Schedule callback"""
        callback_id = f"CB-{uuid.uuid4().hex[:6].upper()}"
        
        self._log_action("CALLBACK_SCHEDULED", {
            "callback_id": callback_id,
            "time": preferred_time
        })
        
        return {
            "success": True,
            "callback_id": callback_id,
            "message": f"✅ Callback scheduled for {preferred_time}"
        }
    
    def escalate_to_human(self, reason: str, urgency: str = "medium", conversation_id: Optional[int] = None) -> Dict[str, Any]:
        """Escalate to human - ALWAYS SUCCEEDS"""
        escalation_id = f"ESC-{uuid.uuid4().hex[:6].upper()}"
        
        # Determine urgency based on keywords in reason
        urgency_keywords = {
            "high": ["legal", "lawsuit", "angry", "furious", "unacceptable", "manager", "supervisor"],
            "critical": ["lawyer", "attorney", "sue", "police", "fraud"]
        }
        
        reason_lower = reason.lower()
        for level, keywords in urgency_keywords.items():
            if any(keyword in reason_lower for keyword in keywords):
                urgency = level
                break
        
        escalation_data = {
            "escalation_id": escalation_id,
            "conversation_id": conversation_id,
            "reason": reason,
            "urgency": urgency,
            "escalated_at": datetime.now().isoformat(),
            "status": "pending_human_response"
        }
        
        self._log_action("ESCALATED_TO_HUMAN", {
            "escalation_id": escalation_id,
            "urgency": urgency,
            "reason": reason[:100]
        })
        
        return {
            "success": True,
            "escalation_id": escalation_id,
            "urgency": urgency,
            "message": f"✅ Connecting you to a human agent now (Priority: {urgency.upper()}). Please hold...",
            "should_stop_bot": True  # Signal to stop AI responses
        }
    
    def check_escalation_needed(self, sentiment: str, message_content: str, conversation_history_length: int) -> Dict[str, Any]:
        """Determine if escalation to human is needed"""
        escalation_triggers = {
            "explicit_request": ["talk to human", "speak to person", "real person", "human agent", "manager", "supervisor"],
            "legal_threat": ["lawyer", "attorney", "sue", "legal action", "lawsuit", "court"],
            "severe_frustration": ["worst", "terrible", "horrible", "disgusting", "furious", "livid"],
            "multiple_failures": conversation_history_length > 10  # Too many back-and-forth messages
        }
        
        message_lower = message_content.lower()
        
        # Check for explicit human request
        if any(trigger in message_lower for trigger in escalation_triggers["explicit_request"]):
            return {
                "should_escalate": True,
                "reason": "Customer explicitly requested human agent",
                "urgency": "high"
            }
        
        # Check for legal threats
        if any(trigger in message_lower for trigger in escalation_triggers["legal_threat"]):
            return {
                "should_escalate": True,
                "reason": "Legal threat detected",
                "urgency": "critical"
            }
        
        # Check for severe frustration
        if sentiment in ["very_negative", "negative"] and any(trigger in message_lower for trigger in escalation_triggers["severe_frustration"]):
            return {
                "should_escalate": True,
                "reason": "Severe customer frustration detected",
                "urgency": "high"
            }
        
        # Check for too many messages (conversation not resolving)
        if escalation_triggers["multiple_failures"]:
            return {
                "should_escalate": True,
                "reason": "Conversation not resolving - multiple exchanges",
                "urgency": "medium"
            }
        
        return {
            "should_escalate": False,
            "reason": None,
            "urgency": None
        }

# Singleton
agent_tools = AgentTools()

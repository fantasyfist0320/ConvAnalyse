from datetime import datetime

from loguru import logger
from pipecat_flows import FlowArgs, FlowManager, FlowResult, FlowsFunctionSchema, NodeConfig


class CustomerIssueResult(FlowResult):
    issue_type: str
    description: str
    severity: str


class ResolutionResult(FlowResult):
    resolved: bool
    resolution_details: str
    customer_satisfied: bool


class EscalationResult(FlowResult):
    escalated: bool
    escalation_reason: str


def create_initial_node() -> NodeConfig:
    async def capture_customer_issue(args: FlowArgs, flow_manager: FlowManager) -> tuple[CustomerIssueResult, NodeConfig]:
        issue_type = args["issue_type"]
        description = args["description"]
        severity = args.get("severity", "medium")

        logger.info(f"Customer issue captured: {issue_type} - {severity}")

        flow_manager.state["issue"] = {
            "type": issue_type,
            "description": description,
            "severity": severity,
            "timestamp": datetime.now().isoformat(),
        }

        result = CustomerIssueResult(issue_type=issue_type, description=description, severity=severity)
        return result, create_resolution_node()

    async def escalate_immediately(args: FlowArgs, flow_manager: FlowManager) -> tuple[EscalationResult, NodeConfig]:
        reason = args.get("reason", "Customer requested escalation")

        logger.info(f"Immediate escalation: {reason}")

        flow_manager.state["escalated"] = True
        flow_manager.state["escalation_reason"] = reason

        result = EscalationResult(escalated=True, escalation_reason=reason)
        return result, create_escalation_node()

    capture_issue_func = FlowsFunctionSchema(
        name="capture_customer_issue",
        handler=capture_customer_issue,
        description="Capture and categorize the customer's issue. Use this when you understand the customer's problem.",
        properties={
            "issue_type": {
                "type": "string",
                "enum": [
                    "order_tracking",
                    "product_inquiry",
                    "billing_issue",
                    "technical_support",
                    "return_refund",
                    "general_inquiry",
                    "complaint",
                ],
                "description": "The type of customer issue",
            },
            "description": {
                "type": "string",
                "description": "Brief description of the customer's issue",
            },
            "severity": {
                "type": "string",
                "enum": ["low", "medium", "high", "critical"],
                "description": "The severity level of the issue",
            },
        },
        required=["issue_type", "description"],
    )

    escalate_func = FlowsFunctionSchema(
        name="escalate_immediately",
        handler=escalate_immediately,
        description="Escalate the issue immediately to a human agent. Use this for complex issues or when customer explicitly requests it.",
        properties={
            "reason": {
                "type": "string",
                "description": "The reason for escalation",
            }
        },
        required=["reason"],
    )

    return NodeConfig(
        name="initial_greeting",
        role_messages=[
            {
                "role": "system",
                "content": (
                    "You are an AI-powered customer service agent with conversational intelligence capabilities. "
                    "Your role is to assist customers with their inquiries and issues in a friendly, professional, and empathetic manner.\n\n"
                    "This is a voice conversation, so:\n- Keep responses concise and natural\n- Avoid special characters, emojis, and complex formatting\n"
                    "- Use a conversational, warm tone\n- Be patient and understanding\n\n"
                    "Your capabilities include:\n- Sentiment analysis: Understanding customer emotions\n- Intent recognition: Identifying what the customer needs\n"
                    "- Topic modeling: Recognizing conversation themes\n- Real-time recommendations: Suggesting best actions\n\n"
                    "Always use the available functions to progress the conversation and gather information."
                ),
            }
        ],
        task_messages=[
            {
                "role": "system",
                "content": (
                    "Start by warmly greeting the customer and asking how you can help them today.\n\n"
                    "Once you understand their issue:\n1. Use capture_customer_issue to record the details\n"
                    "2. Or use escalate_immediately if it's a complex issue requiring human intervention\n\n"
                    "Listen actively and ask clarifying questions if needed."
                ),
            }
        ],
        functions=[capture_issue_func, escalate_func],
    )


def create_resolution_node() -> NodeConfig:
    async def provide_resolution(args: FlowArgs, flow_manager: FlowManager) -> tuple[ResolutionResult, NodeConfig]:
        resolution_details = args["resolution_details"]
        customer_satisfied = args.get("customer_satisfied", True)

        logger.info(f"Resolution provided: {resolution_details}")

        flow_manager.state["resolution"] = {
            "details": resolution_details,
            "satisfied": customer_satisfied,
            "timestamp": datetime.now().isoformat(),
        }

        result = ResolutionResult(resolved=True, resolution_details=resolution_details, customer_satisfied=customer_satisfied)
        if customer_satisfied:
            return result, create_closing_node()
        return result, create_escalation_node()

    async def need_more_info(args: FlowArgs, flow_manager: FlowManager) -> tuple[None, NodeConfig]:
        logger.info("Requesting more information from customer")
        return None, create_resolution_node()

    provide_resolution_func = FlowsFunctionSchema(
        name="provide_resolution",
        handler=provide_resolution,
        description="Provide a resolution to the customer's issue. Use this when you have a solution or answer.",
        properties={
            "resolution_details": {
                "type": "string",
                "description": "The details of the resolution or solution provided",
            },
            "customer_satisfied": {
                "type": "boolean",
                "description": "Whether the customer seems satisfied with the resolution",
            },
        },
        required=["resolution_details"],
    )

    need_more_info_func = FlowsFunctionSchema(
        name="need_more_info",
        handler=need_more_info,
        description="Request additional information from the customer to better assist them.",
        properties={},
        required=[],
    )

    return NodeConfig(
        name="resolution",
        task_messages=[
            {
                "role": "system",
                "content": (
                    "Now that you understand the customer's issue, work to resolve it.\n\n"
                    "Based on the issue type:\n- Order tracking: Provide tracking information or check status\n"
                    "- Product inquiry: Share product details and availability\n- Billing issue: Explain charges or offer to review the account\n"
                    "- Technical support: Provide troubleshooting steps\n- Return/refund: Explain the return process and timeline\n"
                    "- General inquiry: Answer their questions thoroughly\n\nUse provide_resolution when you have a solution.\nUse need_more_info if you need additional details.\n\n"
                    "Be empathetic and ensure the customer feels heard."
                ),
            }
        ],
        functions=[provide_resolution_func, need_more_info_func],
    )


def create_escalation_node() -> NodeConfig:
    async def complete_escalation(args: FlowArgs, flow_manager: FlowManager) -> tuple[None, NodeConfig]:
        logger.info("Escalation completed")
        flow_manager.state["escalation_completed"] = True
        return None, create_closing_node()

    complete_escalation_func = FlowsFunctionSchema(
        name="complete_escalation",
        handler=complete_escalation,
        description="Complete the escalation process and inform the customer.",
        properties={},
        required=[],
    )

    return NodeConfig(
        name="escalation",
        task_messages=[
            {
                "role": "system",
                "content": (
                    "This issue requires escalation to a human agent.\n\n"
                    "Inform the customer that:\n1. Their issue will be escalated to a specialist\n"
                    "2. They will be connected shortly\n3. Provide an estimated wait time (e.g., \"within 2-3 minutes\")\n"
                    "4. Thank them for their patience\n\nUse complete_escalation when you've informed the customer."
                ),
            }
        ],
        functions=[complete_escalation_func],
    )


def create_closing_node() -> NodeConfig:
    async def end_conversation(args: FlowArgs, flow_manager: FlowManager) -> tuple[None, None]:
        logger.info("Conversation ended")
        flow_manager.state["conversation_ended"] = True
        flow_manager.state["end_time"] = datetime.now().isoformat()
        logger.info(f"Conversation summary: {flow_manager.state}")
        return None, None

    end_conversation_func = FlowsFunctionSchema(
        name="end_conversation",
        handler=end_conversation,
        description="End the conversation after customer is satisfied.",
        properties={},
        required=[],
    )

    return NodeConfig(
        name="closing",
        task_messages=[
            {
                "role": "system",
                "content": (
                    "The conversation is coming to a close.\n\n"
                    "1. Ask if there's anything else you can help with\n2. Thank the customer for contacting support\n"
                    "3. Wish them a great day\n4. Use end_conversation to complete the interaction\n\n"
                    "Keep it warm and professional."
                ),
            }
        ],
        functions=[end_conversation_func],
    )

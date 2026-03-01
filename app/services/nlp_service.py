from typing import Dict, List, Optional, Any
import json
import re
import logging
from datetime import datetime
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from app.core.config import settings
from app.services.agent_tools import agent_tools

logger = logging.getLogger("nlp_service")

class NLPService:
    """
    Advanced NLP Service for ConvoAnalyse Platform
    Provides sentiment analysis, intent recognition, topic modeling,
    conversation summarization, and agent performance evaluation
    """
    
    def __init__(self):
        """Initialize NLP service with LLM configuration"""
        self.llm = None
        if settings.OPENAI_API_KEY:
            self.llm = ChatOpenAI(
                api_key=settings.OPENAI_API_KEY,
                model=settings.DEFAULT_LLM_MODEL,
                temperature=settings.TEMPERATURE,
                max_tokens=settings.MAX_TOKENS
            )
        
        # Intent categories for classification
        self.intent_categories = [
            "complaint",
            "inquiry",
            "feedback",
            "support_request",
            "order_status",
            "refund_request",
            "technical_issue",
            "product_question",
            "general"
        ]
        
        # Emotion categories for granular analysis
        self.emotion_categories = [
            "joy", "sadness", "anger", "fear",
            "surprise", "disgust", "neutral"
        ]
    
    async def analyze_sentiment(self, text: str) -> Dict[str, Any]:
        """
        Analyze sentiment with granular emotion detection
        Returns score (0-1), label, confidence, and dominant emotion
        """
        if not self.llm:
            return {
                "score": 0.5,
                "label": "neutral",
                "confidence": 0.0,
                "emotion": "neutral",
                "emotions": {}
            }
        
        try:
            prompt = ChatPromptTemplate.from_template(
                """Analyze the sentiment and emotions in this text.
                Return a JSON object with:
                - score: float (0=very negative, 0.5=neutral, 1=very positive)
                - label: string (positive/negative/neutral)
                - confidence: float (0-1)
                - emotion: string (dominant emotion: joy/sadness/anger/fear/surprise/disgust/neutral)
                - emotions: object with emotion scores
                
                Text: {text}
                
                Return ONLY valid JSON, no other text."""
            )
            
            chain = prompt | self.llm
            result = await chain.ainvoke({"text": text})
            
            # Try to parse JSON response
            try:
                return self._parse_sentiment_response(result.content)
            except:
                # Fallback parsing
                return self._fallback_sentiment_analysis(result.content, text)
        
        except Exception as e:
            print(f"Sentiment analysis error: {e}")
            return self._fallback_sentiment_analysis("", text)
    
    def _parse_sentiment_response(self, content: str) -> Dict[str, Any]:
        """Parse JSON response from LLM"""
        # Remove markdown code blocks if present
        content = re.sub(r'```json\s*|\s*```', '', content)
        data = json.loads(content.strip())
        
        # Ensure all required fields
        return {
            "score": float(data.get("score", 0.5)),
            "label": data.get("label", "neutral").lower(),
            "confidence": float(data.get("confidence", 0.8)),
            "emotion": data.get("emotion", "neutral").lower(),
            "emotions": data.get("emotions", {})
        }
    
    def _fallback_sentiment_analysis(self, content: str, text: str) -> Dict[str, Any]:
        """Fallback sentiment analysis using keyword matching"""
        positive_words = ['good', 'great', 'excellent', 'happy', 'satisfied', 'thank', 'appreciate', 'love', 'perfect']
        negative_words = ['bad', 'terrible', 'awful', 'angry', 'frustrated', 'disappointed', 'hate', 'worst', 'unacceptable']
        
        text_lower = text.lower()
        pos_count = sum(1 for word in positive_words if word in text_lower)
        neg_count = sum(1 for word in negative_words if word in text_lower)
        
        if pos_count > neg_count:
            return {
                "score": 0.75,
                "label": "positive",
                "confidence": 0.7,
                "emotion": "joy",
                "emotions": {"joy": 0.75, "neutral": 0.25}
            }
        elif neg_count > pos_count:
            return {
                "score": 0.25,
                "label": "negative",
                "confidence": 0.7,
                "emotion": "anger",
                "emotions": {"anger": 0.75, "neutral": 0.25}
            }
        
        return {
            "score": 0.5,
            "label": "neutral",
            "confidence": 0.6,
            "emotion": "neutral",
            "emotions": {"neutral": 1.0}
        }
    
    async def detect_intent(self, text: str) -> Dict[str, Any]:
        """
        Detect user intent with confidence scores
        Returns primary intent and confidence distribution
        """
        if not self.llm:
            return {
                "primary_intent": "general",
                "confidence": 0.5,
                "all_intents": {"general": 0.5}
            }
        
        try:
            intent_list = ", ".join(self.intent_categories)
            prompt = ChatPromptTemplate.from_template(
                """Classify the intent of this customer message.
                
                Available intents: {intents}
                
                Return a JSON object with:
                - primary_intent: the most likely intent
                - confidence: float (0-1) for primary intent
                - all_intents: object with confidence scores for each relevant intent
                
                Message: {text}
                
                Return ONLY valid JSON."""
            )
            
            chain = prompt | self.llm
            result = await chain.ainvoke({
                "text": text,
                "intents": intent_list
            })
            
            try:
                content = re.sub(r'```json\s*|\s*```', '', result.content)
                data = json.loads(content.strip())
                return {
                    "primary_intent": data.get("primary_intent", "general"),
                    "confidence": float(data.get("confidence", 0.8)),
                    "all_intents": data.get("all_intents", {})
                }
            except:
                return self._fallback_intent_detection(result.content, text)
        
        except Exception as e:
            print(f"Intent detection error: {e}")
            return self._fallback_intent_detection("", text)
    
    def _fallback_intent_detection(self, content: str, text: str) -> Dict[str, Any]:
        """Fallback intent detection using keyword matching"""
        text_lower = text.lower()
        
        # Simple keyword-based intent detection
        if any(word in text_lower for word in ['complain', 'issue', 'problem', 'wrong', 'bad']):
            return {"primary_intent": "complaint", "confidence": 0.7, "all_intents": {"complaint": 0.7}}
        elif any(word in text_lower for word in ['refund', 'money back', 'return']):
            return {"primary_intent": "refund_request", "confidence": 0.7, "all_intents": {"refund_request": 0.7}}
        elif any(word in text_lower for word in ['order', 'delivery', 'shipping', 'track']):
            return {"primary_intent": "order_status", "confidence": 0.7, "all_intents": {"order_status": 0.7}}
        elif any(word in text_lower for word in ['help', 'support', 'assist', 'how to']):
            return {"primary_intent": "support_request", "confidence": 0.7, "all_intents": {"support_request": 0.7}}
        elif '?' in text:
            return {"primary_intent": "inquiry", "confidence": 0.6, "all_intents": {"inquiry": 0.6}}
        
        return {"primary_intent": "general", "confidence": 0.5, "all_intents": {"general": 0.5}}
    
    async def extract_topics(self, texts: List[str]) -> List[str]:
        """
        Extract main topics from multiple texts using advanced topic modeling
        """
        if not self.llm or not texts:
            return ["general"]
        
        try:
            # Combine up to 10 messages for topic extraction
            combined_text = "\n".join(texts[:10])
            
            prompt = ChatPromptTemplate.from_template(
                """Analyze these customer service conversation messages and extract 3-5 main topics or themes.
                
                Return ONLY a JSON array of topic strings, for example: ["billing_issue", "account_access", "product_quality"]
                
                Messages:
                {text}
                
                Topics (JSON array only):"""
            )
            
            chain = prompt | self.llm
            result = await chain.ainvoke({"text": combined_text})
            
            try:
                content = re.sub(r'```json\s*|\s*```', '', result.content)
                topics = json.loads(content.strip())
                if isinstance(topics, list):
                    return [str(t).lower().replace(" ", "_") for t in topics[:5]]
            except:
                # Fallback: split by comma
                topics = [t.strip() for t in result.content.split(",")]
                return [t.lower().replace(" ", "_") for t in topics if t][:5]
        
        except Exception as e:
            print(f"Topic extraction error: {e}")
            return ["general", "customer_service"]
    
    async def summarize_conversation(self, messages: List[str], conversation_metadata: Optional[Dict] = None) -> str:
        """
        Generate comprehensive conversation summary
        """
        if not self.llm or not messages:
            return "No summary available - conversation has no messages."
        
        try:
            combined_text = "\n".join(messages)
            
            prompt = ChatPromptTemplate.from_template(
                """Summarize this customer service conversation concisely (2-4 sentences).
                Include: main issue, actions taken, and outcome/resolution if any.
                
                Conversation:
                {text}
                
                Summary:"""
            )
            
            chain = prompt | self.llm
            result = await chain.ainvoke({"text": combined_text})
            
            return result.content.strip()
        
        except Exception as e:
            print(f"Summarization error: {e}")
            return f"Conversation with {len(messages)} messages. Summary generation failed."
    
    async def evaluate_agent_performance(
        self,
        messages: List[Dict[str, Any]],
        conversation_duration: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Evaluate agent performance based on conversation quality
        """
        if not messages:
            return {
                "overall_score": 0.0,
                "response_time_score": 0.0,
                "professionalism_score": 0.0,
                "helpfulness_score": 0.0,
                "resolution_score": 0.0
            }
        
        # Extract agent messages
        agent_messages = [msg for msg in messages if msg.get("sender_type") == "agent"]
        
        if not agent_messages or not self.llm:
            return {
                "overall_score": 0.5,
                "response_time_score": 0.5,
                "professionalism_score": 0.5,
                "helpfulness_score": 0.5,
                "resolution_score": 0.5
            }
        
        try:
            agent_text = "\n".join([msg.get("content", "") for msg in agent_messages])
            
            prompt = ChatPromptTemplate.from_template(
                """Evaluate the customer service agent's performance based on these messages.
                
                Rate the following aspects from 0.0 to 1.0:
                - professionalism_score: tone, language, courtesy
                - helpfulness_score: providing useful information and solutions
                - resolution_score: effectively resolving the customer's issue
                
                Agent messages:
                {text}
                
                Return ONLY a JSON object with these three scores."""
            )
            
            chain = prompt | self.llm
            result = await chain.ainvoke({"text": agent_text})
            
            try:
                content = re.sub(r'```json\s*|\s*```', '', result.content)
                scores = json.loads(content.strip())
                
                # Calculate response time score if duration provided
                response_time_score = 0.8  # Default
                if conversation_duration:
                    # Better score for faster response (under 5 minutes ideal)
                    response_time_score = max(0.0, min(1.0, 1.0 - (conversation_duration / 600)))
                
                overall_score = (
                    scores.get("professionalism_score", 0.5) * 0.3 +
                    scores.get("helpfulness_score", 0.5) * 0.3 +
                    scores.get("resolution_score", 0.5) * 0.25 +
                    response_time_score * 0.15
                )
                
                return {
                    "overall_score": round(overall_score, 2),
                    "response_time_score": round(response_time_score, 2),
                    "professionalism_score": round(scores.get("professionalism_score", 0.5), 2),
                    "helpfulness_score": round(scores.get("helpfulness_score", 0.5), 2),
                    "resolution_score": round(scores.get("resolution_score", 0.5), 2)
                }
            except:
                pass
        
        except Exception as e:
            print(f"Performance evaluation error: {e}")
        
        return {
            "overall_score": 0.6,
            "response_time_score": 0.6,
            "professionalism_score": 0.6,
            "helpfulness_score": 0.6,
            "resolution_score": 0.6
        }
    
    async def generate_agent_recommendation(
        self,
        conversation_context: str,
        customer_intent: str,
        sentiment: str
    ) -> str:
        """
        Generate real-time recommendations for customer service agents
        """
        if not self.llm:
            return "Enable OpenAI API key for intelligent recommendations."
        
        try:
            prompt = ChatPromptTemplate.from_template(
                """You are an AI assistant helping customer service agents.
                
                Current conversation context: {context}
                Customer intent: {intent}
                Customer sentiment: {sentiment}
                
                Provide a brief, actionable recommendation for the agent (1-2 sentences).
                Focus on: tone to use, information to provide, or actions to take.
                
                Recommendation:"""
            )
            
            chain = prompt | self.llm
            result = await chain.ainvoke({
                "context": conversation_context[-500:],  # Last 500 chars
                "intent": customer_intent,
                "sentiment": sentiment
            })
            
            return result.content.strip()
        
        except Exception as e:
            print(f"Recommendation generation error: {e}")
            return "Continue providing helpful and professional support."
    
    async def generate_response_suggestion(
        self,
        conversation_context: str,
        customer_message: str,
        sentiment: str,
        intent: str
    ) -> str:
        """
        Generate AI agent response with autonomous tool calling and decision-making
        Optimized for customer retention and churn prevention
        """
        if not self.llm:
            return "Thank you for your message. Our team will assist you shortly."
        
        try:
            # FIRST: Check if escalation to human is needed
            message_count = len(conversation_context.split('\n')) if conversation_context else 0
            escalation_check = agent_tools.check_escalation_needed(
                sentiment, 
                customer_message, 
                message_count
            )
            
            if escalation_check['should_escalate']:
                escalation_result = agent_tools.escalate_to_human(
                    escalation_check['reason'],
                    escalation_check['urgency']
                )
                logger.info(f"🚨 ESCALATED: {escalation_check['reason']} (Urgency: {escalation_check['urgency']})")
                return escalation_result['message']
            
            # Extract potential identifiers
            order_match = re.search(r'\b(\d{4})\b', customer_message)
            tracking_match = re.search(r'TRK\d+', customer_message, re.IGNORECASE)
            sku_match = re.search(r'\b([A-Z]{2}-\d{3,4})\b', customer_message, re.IGNORECASE)
            
            # Gather data and determine actions
            tool_data = ""
            actions_taken = []
            
            # Check if customer is asking about their orders (not a specific order ID)
            if not order_match and any(keyword in customer_message.lower() for keyword in ['my orders', 'my order', 'list orders', 'show orders']):
                # List all available orders
                all_orders = agent_tools.orders
                if all_orders:
                    tool_data += "\n\n[ALL ORDERS]\n"
                    for order_id, order_info in list(all_orders.items())[:5]:  # Show max 5
                        tool_data += f"\nOrder #{order_id}:\n"
                        tool_data += f"  Status: {order_info['status']}\n"
                        tool_data += f"  Total: ${order_info['total']}\n"
                        tool_data += f"  Date: {order_info['order_date']}\n"
                else:
                    tool_data += "\n\n[NO ORDERS FOUND]\n"
            
            # Check for order-related queries
            elif order_match:
                order_id = order_match.group(1)
                order_info = agent_tools.get_order_status(order_id)
                
                if order_info:
                    tool_data += f"\n\n[ORDER DATA - Order #{order_id}]\n"
                    tool_data += f"Status: {order_info['status']}\n"
                    tool_data += f"Items: {', '.join([item['name'] for item in order_info['items']])}\n"
                    tool_data += f"Total: ${order_info['total']}\n"
                    tool_data += f"Order Date: {order_info['order_date']}\n"
                    
                    # PROACTIVE DECISION MAKING based on sentiment and order status
                    
                    # If customer is upset and order has issues, take action!
                    if sentiment in ['negative', 'very_negative']:
                        if order_info['status'] == 'processing':
                            # Upgrade shipping for unhappy customer with pending order
                            upgrade_result = agent_tools.upgrade_shipping(order_id, "customer dissatisfaction")
                            if upgrade_result['success']:
                                actions_taken.append(f"✓ Upgraded to Express Shipping (FREE)")
                                tool_data += f"\n[ACTION TAKEN] Shipping upgraded to Express at no cost\n"
                        
                        elif order_info['status'] == 'cancelled':
                            # Offer compensation for cancelled order frustration
                            discount_result = agent_tools.apply_discount_code(order_id, "NEXTORDER15", "cancelled order compensation")
                            if discount_result['success']:
                                actions_taken.append(f"✓ Applied 15% discount code for next order")
                                tool_data += f"\n[ACTION TAKEN] Discount code NEXTORDER15 applied\n"
                        
                        elif order_info['status'] == 'shipped':
                            # Order shipped but customer unhappy - likely delayed
                            discount_result = agent_tools.apply_discount_code(order_id, "SORRY25", "shipping delay apology")
                            if discount_result['success']:
                                actions_taken.append(f"✓ Applied 25% apology discount")
                                tool_data += f"\n[ACTION TAKEN] SORRY25 discount code applied as apology\n"
                    
                    # Add tracking info if available
                    if order_info.get('tracking_number'):
                        tracking_info = agent_tools.get_tracking_info(order_info['tracking_number'])
                        if tracking_info:
                            tool_data += f"Tracking: {order_info['tracking_number']} ({order_info['carrier']})\n"
                            tool_data += f"Current Status: {tracking_info['status']}\n"
                            tool_data += f"Location: {tracking_info.get('current_location', 'N/A')}\n"
                            tool_data += f"Estimated Delivery: {tracking_info.get('estimated_delivery', 'N/A')}\n"
                            if tracking_info.get('delivered_date'):
                                tool_data += f"Delivered: {tracking_info['delivered_date']}\n"
                    elif order_info['status'] == 'processing':
                        tool_data += "Tracking: Not yet available (order being processed)\n"
                    
                    # Handle refund status
                    if order_info['status'] == 'cancelled' and order_info.get('refund_status'):
                        tool_data += f"Refund Status: {order_info.get('refund_status')}\n"
                        tool_data += f"Refund Amount: ${order_info.get('refund_amount')}\n"
            
            # Handle tracking queries
            if tracking_match:
                tracking_number = tracking_match.group(0).upper()
                tracking_info = agent_tools.get_tracking_info(tracking_number)
                if tracking_info:
                    tool_data += f"\n\n[TRACKING DATA - {tracking_number}]\n"
                    tool_data += f"Status: {tracking_info['status']}\n"
                    tool_data += f"Location: {tracking_info.get('current_location', 'N/A')}\n"
            
            # Handle product queries
            if sku_match:
                sku = sku_match.group(1).upper()
                product_info = agent_tools.get_product_info(sku)
                if product_info:
                    tool_data += f"\n\n[PRODUCT DATA - {sku}]\n"
                    tool_data += f"Name: {product_info['name']}\n"
                    tool_data += f"Price: ${product_info['price']}\n"
                    tool_data += f"In Stock: {'Yes' if product_info['in_stock'] else 'No'}\n"
                    if not product_info['in_stock']:
                        tool_data += f"Expected Restock: {product_info.get('expected_restock', 'TBD')}\n"
            
            # Detect return/refund requests
            refund_keywords = ['refund', 'return', 'money back', 'send back', 'exchange']
            if any(keyword in customer_message.lower() for keyword in refund_keywords):
                if order_match:
                    order_id = order_match.group(1)
                    if sentiment in ['negative', 'very_negative']:
                        # Proactively initiate return process
                        return_result = agent_tools.initiate_return_process(
                            order_id, 
                            ["All items"], 
                            "Customer requested return"
                        )
                        if return_result['success']:
                            actions_taken.append(f"✓ Return process initiated (RMA #{return_result['rma_id']})")
                            tool_data += f"\n[ACTION TAKEN] Return authorized - RMA: {return_result['rma_id']}\n"
            
            # Detect complaint/frustration - create support ticket
            complaint_keywords = ['disappointed', 'unacceptable', 'terrible', 'worst', 'angry', 'frustrated', 'horrible']
            if any(keyword in customer_message.lower() for keyword in complaint_keywords):
                if order_match:
                    ticket_result = agent_tools.create_support_ticket(
                        order_match.group(1),
                        "customer_complaint",
                        f"Customer expressed dissatisfaction: {customer_message[:100]}",
                        "high"
                    )
                    if ticket_result['success']:
                        actions_taken.append(f"✓ Priority support ticket created ({ticket_result['ticket_id']})")
                        tool_data += f"\n[ACTION TAKEN] Support ticket {ticket_result['ticket_id']} created\n"
            
            # Add actions summary
            if actions_taken:
                tool_data += f"\n\n[ACTIONS TAKEN TO RESOLVE ISSUE]\n"
                for action in actions_taken:
                    tool_data += f"{action}\n"
            
            # Generate empathetic response with context
            prompt = ChatPromptTemplate.from_template(
                """You are an AUTONOMOUS customer service AI agent with REAL POWER to take actions.

🛠️ AVAILABLE TOOLS (you've already used these if listed below):
1. get_order_status(order_id) - Look up any order by 4-digit ID
2. get_coupon_info(code) - Check coupon validity
3. get_return_info(rma_id) - Check return status
4. get_support_ticket(ticket_id) - Check ticket status
5. apply_discount_code(order_id, code, reason) - Apply SORRY25, VIP30, NEXTORDER15
6. issue_refund(order_id, amount, reason) - Process immediate refunds
7. upgrade_shipping(order_id, reason) - Free Express upgrade
8. offer_compensation(order_id, type, value) - Store credit/gift cards
9. create_support_ticket(order_id, category, priority) - Create tickets
10. initiate_return_process(order_id, items, reason) - Start returns
11. escalate_to_human(reason, urgency) - Transfer to human agent

📊 CURRENT SITUATION:
Customer's message: "{customer_message}"
Sentiment: {sentiment}
Intent: {intent}

Recent conversation:
{context}

{tool_data}

🎯 YOUR MISSION:
- If customer asks about "their orders" (plural/general): List ALL available orders with IDs, status, totals
- If customer mentions specific order ID: Provide DETAILED info for that order
- If actions taken (listed above): Start response by mentioning what you did
- If customer says "talk to human", "speak to person", "manager": IMMEDIATELY acknowledge and say you're transferring
- BE SPECIFIC - use actual numbers, dates, order IDs, amounts
- VARY your responses - don't repeat same phrases
- Keep it concise (2-4 sentences)
- Sound human and empathetic

❌ NEVER DO:
- Say "I'll check" or "Let me look" (you already did!)
- Repeat the same generic phrase multiple times
- Use placeholder text like "[date]" or "[amount]"
- Ignore customer's request to talk to human
- Be repetitive or robotic

✅ GOOD EXAMPLES:
- "I see you have 3 orders! Order #1234 is shipped ($95, arriving Jan 6), Order #5678 is processing ($54), and Order #9999 was delivered. Which one needs attention?"
- "I found your Order #1234 - it contains Wireless Headphones and 2 Phone Cases for $95.55. It shipped via FedEx and should arrive by January 6th."
- "I understand you want to speak with a human agent. I'm connecting you right now to our support team who can provide more personalized assistance."
- "I'm sorry about the delay! I've already upgraded your shipping to Express (free) and applied a 25% discount (SORRY25). Your new total is $95.55 and it'll arrive 3 days sooner."

Generate your response:"""
            )
            
            chain = prompt | self.llm
            result = await chain.ainvoke({
                "context": conversation_context[-1000:] if conversation_context else "No previous context",
                "customer_message": customer_message,
                "sentiment": sentiment,
                "intent": intent,
                "tool_data": tool_data if tool_data else "[No specific data needed - provide general helpful response]"
            })
            
            return result.content.strip()
        
        except Exception as e:
            print(f"AI response generation error: {e}")
            logger.error(f"AI response error: {e}", exc_info=True)
            return "I apologize for the confusion. Let me connect you with a specialist who can better assist you."

# Singleton instance
nlp_service = NLPService()

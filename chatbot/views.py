import json
import os
import logging
from decimal import Decimal

import joblib
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_protect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.shortcuts import render
from transactions.models import Transaction
from accounts.models import UserProfile
import random
import re  # For math expression evaluation
from textwrap import dedent

# Remove the problematic transformers import and model loading
# from transformers import pipeline
# nlp_model = pipeline("text-generation", model="gpt2")

# Pre-defined conversational responses
small_talk_responses = {
    "hi": ["Hello! 😊", "Hey! How can I assist you today?", "Hi! 👋 What can I do for you?"],
    "how are you": ["I'm just a bot, but I'm feeling awesome! How about you?", "I'm great! What can I help with today? 😊"],
    "bye": ["Goodbye! Take care! 👋", "See you next time! 😊", "Have a great day!"],
    "thanks": ["You're welcome! 😊", "Anytime! Glad I could help!"],
    "joke": ["Why don't programmers like nature? It has too many bugs. 😄", "Why did the computer go to the doctor? It had a virus! 🦠"],
    "greetings": ["Hey! How can I help today?", "Hi! Need something? 😊", "Hello! What's up?"],
    "weather": ["The weather is looking beautiful today! ☀️", "It's a bit chilly outside, make sure to bundle up! ❄️", "Looks like it might rain later, don't forget your umbrella! ☔"],
    "time": ["It's currently [current time]. 😊"],
    "date": ["Today is [current date]. 😊"],
    "what can you do": ["I can help you with a variety of tasks, such as providing information, completing tasks, or simply having a conversation. What would you like to do today?"],
    "who are you": ["I'm a banking assistant chatbot, here to help you with your banking needs!"],
    "tell me a story": ["Once upon a time, in a land far away...", "A long time ago, in a galaxy far, far away..."]
}

# Keeping conversation context
conversation_context = {}
logger = logging.getLogger(__name__)

BANKING_FAQ_RESPONSES = {
    "loan_info": dedent("""\
        We currently offer:
        • Personal loans from 10.99% APR up to $20,000
        • Home loans from 8.49% APR up to $750,000
        • Education loans from 9.25% APR up to $50,000
        Let me know the amount and tenure you are considering and I can pre-qualify you!"""),
    "fixed_deposit": dedent("""\
        Our fixed deposit slabs:
        • 3 months – 4.75% p.a.
        • 6 months – 5.45% p.a.
        • 12 months – 6.10% p.a.
        • 36 months – 7.20% p.a.
        Interest is compounded quarterly and credited to your primary account."""),
    "card_support": "For lost or stolen cards we immediately block them and issue a replacement in 2 business days. Provide the last 4 digits and I'll start the block request.",
    "security_tips": "Always enable two-factor authentication, never share OTP/PIN, and verify our HTTPS lock before logging in.",
    "branch_hours": "Most branches operate Mon–Fri 9:00–17:00 and Sat 9:00–13:00. Digital services remain 24/7.",
    "support_contact": "You can reach priority support at 1-800-555-0148 or support@onlinebanking.example."
}

INTENT_KEYWORDS = [
    ("balance", ["balance", "funds available", "how much money"]),
    ("transactions", ["statement", "history", "recent transactions", "passbook"]),
    ("transfer", ["transfer", "send money", "pay someone"]),
    ("withdraw", ["withdraw", "cash out"]),
    ("deposit_info", ["deposit cash", "deposit info", "cash deposit", "add money"]),
    ("loan_info", ["loan", "credit line", "emi", "interest rate"]),
    ("fixed_deposit", ["fixed deposit", "fd rate", "term deposit"]),
    ("card_support", ["lost card", "stolen card", "block card", "card issue"]),
    ("security_tips", ["secure", "safety tips", "fraud", "scam"]),
    ("branch_hours", ["branch hours", "visit branch", "nearest branch"]),
    ("support_contact", ["contact support", "customer care", "help desk"]),
    ("profile", ["profile", "account details", "who am i"]),
]

def _load_chatbot_model():
    """Load a lightweight ML model for generating free-form responses."""
    model_path = getattr(
        settings,
        'CHATBOT_MODEL_PATH',
        os.path.join(settings.BASE_DIR, 'chatbot_response_model.pkl')
    )

    if not os.path.exists(model_path):
        logger.warning("Chatbot model file not found at %s", model_path)
        return None

    try:
        return joblib.load(model_path)
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.error("Failed to load chatbot model: %s", exc)
        return None

ml_response_model = _load_chatbot_model()

@login_required
def chatbot(request):
    if request.method == 'GET':
        request.session['on_chatbot_page'] = True
        return render(request, 'chatbot/chatbot.html')

    if request.method == 'POST':
        if not request.session.get('on_chatbot_page', False):
            return JsonResponse({'reply': "Chatbot is only active on the chatbot page."}, status=403)

        try:
            data = json.loads(request.body)
            message = data.get('message', '').lower()
            user_profile = UserProfile.objects.get(user=request.user)

            # Check for small talk responses
            response = handle_small_talk(message)
            if not response:
                # Handle other chat messages
                response = handle_chat_message(message, user_profile, request)

            return JsonResponse({'reply': response}, status=200)

        except json.JSONDecodeError:
            return JsonResponse({'reply': "Invalid JSON received."}, status=400)
        except UserProfile.DoesNotExist:
            return JsonResponse({'reply': "User profile not found."}, status=404)
        except Exception as e:
            return JsonResponse({'reply': f"An error occurred: {str(e)}"}, status=500)

    return JsonResponse({'reply': "Invalid request method."}, status=405)

@login_required
@csrf_protect
def leave_chatbot(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        if data.get('leave_chatbot', False):
            request.session['on_chatbot_page'] = False
            return JsonResponse({'status': 'success'}, status=200)

    return JsonResponse({'status': 'invalid request'}, status=400)

# Small talk handler
def handle_small_talk(message):
    for keyword, responses in small_talk_responses.items():
        if keyword in message:
            return random.choice(responses)
    return None

def handle_chat_message(message, user_profile, request):
    # Handle math problems
    if is_math_problem(message):
        return handle_math_problem(message)

    detected_intent = detect_intent(message)
    if detected_intent:
        response = execute_intent(detected_intent, message, user_profile, request)
        if response:
            return response

    # Generate simple response without NLP model
    response = generate_simple_response(message)
    if response:
        return response

    # Fall back to lightweight ML model if available
    response = generate_ml_response(message)
    if response:
        return response

    # Default response
    return "I'm not sure about that, but feel free to ask me anything else! 😊"

# Function to handle math problems
def is_math_problem(message):
    return re.match(r'[\d+\-*/().]+', message) is not None

def handle_math_problem(message):
    try:
        # Simple math evaluation
        result = eval(message)
        return f"The result is {result}. That was fun! 😃"
    except Exception as e:
        return f"Oops, I couldn't calculate that. Mind checking the math? 🤔"

# Generate simple response without NLP model
def generate_simple_response(message):
    # Simple keyword-based responses
    if 'hello' in message or 'hi' in message:
        return "Hello! I'm your banking assistant. How can I help you today?"
    elif 'help' in message:
        return "I can help you with: checking balance, withdrawals, transfers, and account information. What would you like to do?"
    elif 'account' in message:
        return "I can help you with your account information. What specifically would you like to know?"
    elif 'transaction' in message:
        return "I can help you view your transaction history or make new transactions. What would you like to do?"
    else:
        return None

def detect_intent(message):
    normalized = (message or "").lower()
    for intent, keywords in INTENT_KEYWORDS:
        if any(keyword in normalized for keyword in keywords):
            return intent
    return None

def execute_intent(intent, message, user_profile, request):
    if intent == "balance":
        return handle_balance_response(user_profile)
    if intent == "transactions":
        return handle_recent_transactions(user_profile)
    if intent == "transfer":
        return handle_transfer(message, user_profile)
    if intent == "withdraw":
        return handle_withdrawal(message, user_profile)
    if intent == "deposit_info":
        return handle_deposit_info(user_profile)
    if intent == "profile":
        return get_profile_info(user_profile)
    if intent in {"loan_info", "fixed_deposit", "card_support", "security_tips", "branch_hours", "support_contact"}:
        return BANKING_FAQ_RESPONSES.get(intent)
    return None

def handle_balance_response(user_profile):
    return (
        f"Your available balance is ${user_profile.balance}. "
        "You can transfer, withdraw, or open a fixed deposit right from here—just let me know what you'd like to do next."
    )

def handle_recent_transactions(user_profile, limit=5):
    transactions = Transaction.objects.filter(user_profile=user_profile).order_by('-timestamp')[:limit]
    if not transactions:
        return "I couldn't find any transactions yet. Once you start transacting, I'll summarize them here for you."

    lines = []
    for tx in transactions:
        timestamp = tx.timestamp.strftime('%d %b %H:%M') if tx.timestamp else "N/A"
        detail_snippet = (tx.details or tx.transaction_type).split('.')[0]
        lines.append(f"{timestamp} • {tx.transaction_type.title()} • ${tx.amount} • {detail_snippet}")
    return "Here are your latest transactions:\n" + "\n".join(lines)

def handle_deposit_info(user_profile):
    return (
        "To deposit funds instantly you can: \n"
        "• Use the 'Deposit' option in your dashboard for internal transfers\n"
        "• Visit any branch/ATM with cash or check\n"
        "• Share your virtual account number "
        f"{user_profile.account_number} for incoming transfers.\n"
        "Tell me the amount and source if you'd like me to pre-fill a deposit request."
    )

def generate_ml_response(message):
    """Use the local ML model (if available) to craft a natural reply."""
    if not ml_response_model:
        return None

    try:
        prediction = ml_response_model.predict([message])
        return prediction[0]
    except Exception as exc:  # pragma: no cover - defensive guard
        logger.warning("ML chatbot prediction failed: %s", exc)
        return None

def handle_withdrawal(message, user_profile):
    try:
        amount = extract_amount_from_message(message)
        if amount is None:
            return "I couldn't find the amount. Could you tell me how much you'd like to withdraw?"

        if amount <= user_profile.balance:
            user_profile.balance -= amount
            user_profile.save()

            Transaction.objects.create(
                user_profile=user_profile,
                transaction_type='debit',
                amount=amount,
                details=f"Withdrawn from account {user_profile.account_number}"
            )
            return f"Withdrawal of ${amount} was successful! Your new balance is ${user_profile.balance}. 😊"
        else:
            return "It looks like you don't have enough funds for that. 😕"

    except Exception as e:
        return f"An error occurred: {str(e)}"

def handle_transfer(message, user_profile):
    try:
        amount, recipient_account_number = extract_transfer_details(message)
        if amount is None or recipient_account_number is None:
            return "I couldn't find the recipient's account or amount. Could you clarify the details?"

        recipient_profile = UserProfile.objects.get(account_number=recipient_account_number)

        if user_profile.balance >= amount:
            perform_transfer(user_profile, recipient_profile, amount)
            return f"Transfer of ${amount} to account {recipient_account_number} was successful! Your new balance is ${user_profile.balance}. 👍"
        else:
            return "It looks like you don't have enough funds for that transfer. 😕"

    except UserProfile.DoesNotExist:
        return "I couldn't find that recipient's account number. Could you double-check it?"
    except Exception as e:
        return f"An error occurred: {str(e)}"

def perform_transfer(user_profile, recipient_profile, amount):
    user_profile.balance -= amount
    user_profile.save()

    recipient_profile.balance += amount
    recipient_profile.save()

    Transaction.objects.create(
        user_profile=user_profile,
        transaction_type='transfer',
        amount=amount,
        recipient_account_number=recipient_profile.account_number,
        details=f"Transferred to account {recipient_profile.account_number}"
    )

    Transaction.objects.create(
        user_profile=recipient_profile,
        transaction_type='received',
        amount=amount,
        recipient_account_number=user_profile.account_number,
        details=f"Received from account {user_profile.account_number}"
    )

def extract_amount_from_message(message):
    words = message.split()
    try:
        return Decimal([word for word in words if word.replace('.', '', 1).isdigit()][0])
    except (IndexError, ValueError):
        return None

def extract_transfer_details(message):
    parts = message.split()
    try:
        amount = Decimal([word for word in parts if word.replace('.', '', 1).isdigit()][0])
        recipient_account_number = [word for word in parts if word.isdigit() and word != str(int(amount))][0]
        return amount, recipient_account_number
    except (IndexError, ValueError):
        return None, None

@login_required
def transaction_history(request):
    user_profile = UserProfile.objects.get(user=request.user)
    transactions = Transaction.objects.filter(user_profile=user_profile).order_by('-timestamp')
    balance = user_profile.balance  # Get the user's current balance
    return render(request, 'transactions/transaction_history.html', {'transactions': transactions, 'balance': balance})

def get_profile_info(user_profile):
    return (f"Here are your profile details:\n"
            f"Name: {user_profile.user.username}\n"
            f"Account Number: {user_profile.account_number}\n"
            f"Balance: ${user_profile.balance}\n")

@login_required
def custom_logout(request):
    logout(request)
    return JsonResponse({'message': 'You have been logged out.'})

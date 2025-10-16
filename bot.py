import os
import logging
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Bot configuration
BOT_TOKEN = os.getenv('BOT_TOKEN')
CHANNEL_USERNAME = os.getenv('CHANNEL_USERNAME')
CHANNEL_CHAT_ID = os.getenv('CHANNEL_CHAT_ID')

if not all([BOT_TOKEN, CHANNEL_USERNAME, CHANNEL_CHAT_ID]):
    raise ValueError("❌ Please set all environment variables in .env file")

# Initialize bot
bot = telebot.TeleBot(BOT_TOKEN)
print("✅ Bot initialized successfully")

# Store user states
user_states = {}

def check_channel_membership(user_id):
    """Check if user is a member of the required channel."""
    try:
        member = bot.get_chat_member(CHANNEL_CHAT_ID, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except Exception as e:
        logging.error(f"Error checking membership: {e}")
        return False

def create_join_keyboard():
    """Create inline keyboard with join channel button."""
    keyboard = InlineKeyboardMarkup()
    keyboard.row(
        InlineKeyboardButton("📢 JOIN CHANNEL", url=f"https://t.me/{CHANNEL_USERNAME[1:]}")
    )
    keyboard.row(
        InlineKeyboardButton("🔍 VERIFY MEMBERSHIP", callback_data="verify_membership")
    )
    return keyboard

@bot.message_handler(commands=['start'])
def start_command(message):
    """Handle /start command."""
    user_id = message.from_user.id
    chat_id = message.chat.id
    user_name = message.from_user.first_name
    
    print(f"👤 User {user_id} ({user_name}) started the bot")
    
    # Initialize user state
    if user_id not in user_states:
        user_states[user_id] = {'attempts': 0, 'verified': False}
    
    if check_channel_membership(user_id):
        user_states[user_id]['verified'] = True
        send_welcome_message(chat_id, user_name)
    else:
        user_states[user_id]['verified'] = False
        ask_to_join_channel(chat_id, user_id)

def ask_to_join_channel(chat_id, user_id):
    """Ask user to join the channel."""
    user_states[user_id]['attempts'] = 1
    
    keyboard = create_join_keyboard()
    
    bot.send_message(
        chat_id,
        "🔒 **MEMBERSHIP REQUIRED**\n\n"
        "To use this bot, you must join our channel first!\n\n"
        "👇 **FOLLOW THESE STEPS:**\n"
        "1. Click **JOIN CHANNEL** below\n"
        "2. Join our channel\n" 
        "3. Return here and click **VERIFY MEMBERSHIP**\n"
        "4. Get instant access!\n\n"
        "✅ **No need to send /start again!**",
        reply_markup=keyboard,
        parse_mode='Markdown'
    )

def send_welcome_message(chat_id, first_name):
    """Send welcome message to verified users."""
    bot.send_message(
        chat_id,
        f"🎉 **WELCOME {first_name.upper()}!**\n\n"
        "✅ **MEMBERSHIP VERIFIED SUCCESSFULLY!**\n\n"
        "You now have **FULL ACCESS** to all bot features!\n\n"
        "**AVAILABLE COMMANDS:**\n"
        "• `/start` - Start the bot\n"
        "• `/check` - Check membership status\n"
        "• `/help` - Get help\n\n"
        "🌟 **Enjoy using our bot!**",
        parse_mode='Markdown'
    )

@bot.callback_query_handler(func=lambda call: True)
def handle_callback(call):
    """Handle all callback queries."""
    user_id = call.from_user.id
    chat_id = call.message.chat.id
    
    if call.data == "verify_membership":
        # Update attempt counter
        if user_id in user_states:
            user_states[user_id]['attempts'] += 1
        else:
            user_states[user_id] = {'attempts': 1, 'verified': False}
        
        attempts = user_states[user_id]['attempts']
        
        # Show checking status
        bot.answer_callback_query(call.id, "🔍 Checking membership...")
        
        if check_channel_membership(user_id):
            # User has joined - show success
            user_states[user_id]['verified'] = True
            
            # Send success message (don't edit the old one to avoid errors)
            bot.send_message(
                chat_id,
                "🎉 **MEMBERSHIP VERIFIED!**\n\n"
                f"✅ **Welcome {call.from_user.first_name}!**\n\n"
                "Your membership has been confirmed!\n"
                "You now have full access to all bot features.\n\n"
                "🌟 **Thank you for joining!**",
                parse_mode='Markdown'
            )
            
            # Send welcome message
            send_welcome_message(chat_id, call.from_user.first_name)
            
        else:
            # User hasn't joined - send new message instead of editing
            keyboard = create_join_keyboard()
            
            # Create message based on attempt count
            if attempts == 1:
                error_message = (
                    "❌ **VERIFICATION FAILED**\n\n"
                    "We couldn't verify your membership yet.\n\n"
                    "⚠️ **Please make sure:**\n"
                    "• You clicked JOIN CHANNEL\n"
                    "• You actually joined the channel\n"
                    "• You didn't leave immediately\n\n"
                    "👇 **Complete the steps below:**"
                )
            elif attempts == 2:
                error_message = (
                    "❌ **STILL NOT VERIFIED**\n\n"
                    "We still can't find you in our channel.\n\n"
                    "🔄 **Try this:**\n"
                    "1. Make sure you JOINED the channel\n"
                    "2. Wait 5 seconds\n"
                    "3. Click VERIFY MEMBERSHIP again\n\n"
                    "👇 **Use the buttons below:**"
                )
            else:
                error_message = (
                    f"❌ **VERIFICATION FAILED** (Attempt {attempts})\n\n"
                    "We're having trouble verifying your membership.\n\n"
                    "🔧 **Troubleshooting:**\n"
                    "• Join the channel first\n"
                    "• Don't leave immediately\n"
                    "• Try waiting 10 seconds\n"
                    "• Contact support if issues persist\n\n"
                    "👇 **Try again:**"
                )
            
            # Send new message instead of editing to avoid "message not modified" error
            bot.send_message(
                chat_id,
                error_message,
                reply_markup=keyboard,
                parse_mode='Markdown'
            )

@bot.message_handler(func=lambda message: True)
def handle_all_messages(message):
    """Handle all regular messages."""
    user_id = message.from_user.id
    
    # Skip commands
    if message.text and message.text.startswith('/'):
        return
    
    # Check membership for all messages
    if not check_channel_membership(user_id):
        keyboard = create_join_keyboard()
        bot.send_message(
            message.chat.id,
            "🔒 **ACCESS DENIED**\n\n"
            "You need to join our channel to use this bot!\n\n"
            "Click the buttons below to join and verify:",
            reply_markup=keyboard,
            parse_mode='Markdown'
        )
        return
    
    # User is verified - process their message
    bot.reply_to(
        message,
        "✅ **MESSAGE RECEIVED!**\n\n"
        "Thanks for being a member! 🎉\n\n"
        "You can continue sending messages or use /help for commands.",
        parse_mode='Markdown'
    )

@bot.message_handler(commands=['check'])
def check_command(message):
    """Check membership status."""
    user_id = message.from_user.id
    
    if check_channel_membership(user_id):
        bot.send_message(
            message.chat.id,
            "✅ **YOU ARE A VERIFIED MEMBER!** 🎉\n\n"
            "You have full access to all bot features!",
            parse_mode='Markdown'
        )
    else:
        keyboard = create_join_keyboard()
        bot.send_message(
            message.chat.id,
            "❌ **MEMBERSHIP REQUIRED**\n\n"
            "You are not a member of our channel yet!\n\n"
            "Join using the buttons below:",
            reply_markup=keyboard,
            parse_mode='Markdown'
        )

@bot.message_handler(commands=['help'])
def help_command(message):
    """Show help message."""
    help_text = f"""
🤖 **BOT HELP GUIDE**

**COMMANDS:**
/start - Start bot & check membership
/check - Check your membership status  
/help - Show this help message

**CHANNEL:** {CHANNEL_USERNAME}

**HOW TO JOIN:**
1. Use /start command
2. Click JOIN CHANNEL button
3. Join the channel
4. Click VERIFY MEMBERSHIP
5. Get instant access!

**NEED HELP?**
Make sure you've actually joined the channel and try again!
"""
    
    bot.send_message(message.chat.id, help_text, parse_mode='Markdown')

@bot.message_handler(commands=['status'])
def status_command(message):
    """Show bot status."""
    user_id = message.from_user.id
    is_member = check_channel_membership(user_id)
    
    status_text = f"""
📊 **BOT STATUS**

**Your Status:** {'✅ VERIFIED MEMBER' if is_member else '❌ NOT A MEMBER'}
**Channel:** {CHANNEL_USERNAME}
**Your User ID:** `{user_id}`

{'🎉 You have full access!' if is_member else '🔒 Join the channel to get access!'}
"""
    
    bot.send_message(message.chat.id, status_text, parse_mode='Markdown')

@bot.message_handler(commands=['debug'])
def debug_command(message):
    """Debug user state."""
    user_id = message.from_user.id
    
    if user_id in user_states:
        state = user_states[user_id]
        debug_info = f"""
🔍 **DEBUG INFO**

**User ID:** `{user_id}`
**Attempts:** {state['attempts']}
**Verified:** {state['verified']}
**In Channel:** {check_channel_membership(user_id)}
"""
    else:
        debug_info = f"""
🔍 **DEBUG INFO**

**User ID:** `{user_id}`
**State:** Not initialized
**In Channel:** {check_channel_membership(user_id)}
"""
    
    bot.send_message(message.chat.id, debug_info, parse_mode='Markdown')

if __name__ == '__main__':
    print("🤖 Starting Telegram Bot...")
    print(f"📢 Channel: {CHANNEL_USERNAME}")
    print(f"🔑 Channel ID: {CHANNEL_CHAT_ID}")
    print("✅ All systems ready!")
    print("🚀 Bot is now running...")
    print("💡 TIP: Use /debug to check user state")
    
    try:
        bot.infinity_polling()
    except Exception as e:
        print(f"❌ Bot error: {e}")
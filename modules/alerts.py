"""
Alerts module for the Fall Detection System.
Handles emergency notifications via Twilio SMS and Voice calls.
Implements priority-based contact alerting.
"""

from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
from twilio.twiml.voice_response import VoiceResponse
from config import Config
from modules.database import get_user_contacts, get_user_by_id


def get_twilio_client():
    """Create and return a Twilio client instance."""
    if not Config.TWILIO_ACCOUNT_SID or not Config.TWILIO_AUTH_TOKEN:
        print("[ALERTS] Twilio credentials not configured. Alerts will be skipped.")
        return None

    try:
        client = Client(Config.TWILIO_ACCOUNT_SID, Config.TWILIO_AUTH_TOKEN)
        return client
    except Exception as e:
        print(f"[ALERTS] Failed to initialize Twilio client: {e}")
        return None


def send_sms(to_number, message):
    """
    Send an SMS message via Twilio.
    
    Args:
        to_number: Recipient phone number (E.164 format, e.g., +1234567890)
        message: SMS message body
    
    Returns:
        True if sent successfully, False otherwise
    """
    client = get_twilio_client()
    if not client:
        print(f"[ALERTS] SMS skipped (no client): {to_number}")
        return False

    try:
        params = {'body': message, 'to': to_number}
        if Config.TWILIO_MESSAGING_SERVICE_SID:
            params['messaging_service_sid'] = Config.TWILIO_MESSAGING_SERVICE_SID
        elif Config.TWILIO_FROM_NUMBER:
            params['from_'] = Config.TWILIO_FROM_NUMBER
        else:
            print('[ALERTS] SMS skipped: set TWILIO_FROM_NUMBER or TWILIO_MESSAGING_SERVICE_SID')
            return False

        msg = client.messages.create(**params)
        print(f"[ALERTS] SMS sent to {to_number}: SID={msg.sid}")
        return True
    except TwilioRestException as e:
        print(
            f"[ALERTS] SMS failed to {to_number}: Twilio {e.code} {e.msg} "
            f"(HTTP {e.status})"
        )
        return False
    except Exception as e:
        print(f"[ALERTS] SMS failed to {to_number}: {e}")
        return False


def make_call(to_number, message):
    """
    Make an automated voice call via Twilio.
    Uses TwiML to speak the alert message to the recipient.
    
    Args:
        to_number: Recipient phone number (E.164 format)
        message: Message to be spoken during the call
    
    Returns:
        True if call initiated successfully, False otherwise
    """
    client = get_twilio_client()
    if not client:
        print(f"[ALERTS] Call skipped (no client): {to_number}")
        return False

    try:
        # Build TwiML response for the voice call
        response = VoiceResponse()
        response.say(message, voice='alice', language='en-US')
        response.pause(length=1)
        response.say(message, voice='alice', language='en-US')  # Repeat for clarity

        call = client.calls.create(
            twiml=str(response),
            from_=Config.TWILIO_FROM_NUMBER,
            to=to_number
        )
        print(f"[ALERTS] Call initiated to {to_number}: SID={call.sid}")
        return True
    except TwilioRestException as e:
        print(
            f"[ALERTS] Call failed to {to_number}: Twilio {e.code} {e.msg} "
            f"(HTTP {e.status})"
        )
        return False
    except Exception as e:
        print(f"[ALERTS] Call failed to {to_number}: {e}")
        return False


def trigger_alerts(user_id, timestamp):
    """
    Trigger the full alert sequence for a detected fall event.
    
    Sends SMS to all available contacts and makes voice calls in priority order.
    
    Args:
        user_id: ID of the user whose contacts should be alerted
        timestamp: Timestamp string of when the fall was detected
    
    Returns:
        True if at least one alert was sent successfully, False otherwise
    """
    user = get_user_by_id(user_id)
    if not user:
        print(f"[ALERTS] User {user_id} not found. Cannot send alerts.")
        return False

    contacts = get_user_contacts(user_id)
    if not contacts:
        print(f"[ALERTS] No contacts found for user {user_id}. Cannot send alerts.")
        return False

    user_name = user['name']

    # Plain ASCII SMS body: emoji/non-GSM characters often hurt US carrier deliverability.
    sms_message = (
        "FALL DETECTION ALERT\n\n"
        f"A fall has been detected for {user_name}.\n"
        f"Time: {timestamp}\n\n"
        "Please check on the patient immediately.\n"
        "- Fall Detection System"
    )

    call_message = (
        f"Emergency alert. A fall has been detected for {user_name} "
        f"at {timestamp}. Please check on the patient immediately. "
        f"This is an automated message from the Fall Detection System."
    )

    any_success = False

    # Send SMS to all available contacts
    for i, contact in enumerate(contacts):
        priority = ['Primary', 'Secondary', 'Tertiary'][i] if i < 3 else f'Contact {i+1}'
        print(f"[ALERTS] Sending SMS to {priority} contact: {contact}")
        if send_sms(contact, sms_message):
            any_success = True

    # Make voice calls in priority order (primary first, then secondary, then tertiary)
    for i, contact in enumerate(contacts):
        priority = ['Primary', 'Secondary', 'Tertiary'][i] if i < 3 else f'Contact {i+1}'
        print(f"[ALERTS] Calling {priority} contact: {contact}")
        if make_call(contact, call_message):
            any_success = True
            break  # Stop after first successful call connection

    print(f"[ALERTS] Alert sequence completed for user {user_id}. Success: {any_success}")
    return any_success

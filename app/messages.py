"""Everything the agent says, in English and Hindi. Fixed text, so it never improvises."""
from app.config import SLOTS, SLOTS_HI

EN = {
    "menu": "Hello {name}, this is the repair service. You have a visit tomorrow, {time}. "
            "Press 1 to confirm tomorrow's visit, 2 to cancel, 3 to reschedule.",
    "wrong_key": "Sorry, {pressed} is not an option. Press 1 to confirm, 2 to cancel, 3 to reschedule.",
    "ask_confirm": "Thank you, your visit is confirmed. What is the problem with your {appliance}, "
                   "is there a landmark near your home, and does {time} still suit you?",
    "ask_reschedule": "Sure, let us change it. Which time suits you tomorrow? Free: {free}. "
                      "Please also tell me the problem with your {appliance} and a landmark.",
    "not_home": "No problem, nobody will come at {time}. Is another time tomorrow better? Free: {free}.",
    "slot_full": "Sorry, {time} is already full. Free: {free}. Which one suits you?",
    "vague_time": "I want to book the right time. Free tomorrow: {free}. Which one suits you?",
    "ask_problem": "What is the problem with your {appliance}?",
    "ask_landmark": "Is there a landmark near your home, such as a temple, school or shop?",
    "repeat": "Sorry, I did not understand. ",
    "faq_unknown": "I do not have that information, so a team member will tell you.",
    "nothing_free": "nothing else tomorrow",
    "bye_keep": "Thank you. Your technician will come tomorrow, {time}.",
    "bye_move": "Done. Your visit is now tomorrow, {time}.",
    "bye_cancel": "Your visit is cancelled. Thank you for telling us.",
    "bye_human": "Thank you. A team member will contact you soon.",
    "bye_urgent": "Please switch the appliance off, unplug it if that is safe, and do not use it. "
                  "I am passing this to a team member now.",
    "bye_stop": "Understood. We will not call you again. Goodbye.",
}

HI = {
    "menu": "नमस्ते {name}, यह रिपेयर सर्विस है। कल {time} आपकी विज़िट है। "
            "कल की विज़िट पक्की करने के लिए 1, रद्द करने के लिए 2, समय बदलने के लिए 3 दबाएँ।",
    "wrong_key": "माफ़ कीजिए, {pressed} विकल्प नहीं है। पक्का करने के लिए 1, रद्द के लिए 2, समय बदलने के लिए 3 दबाएँ।",
    "ask_confirm": "धन्यवाद, आपकी विज़िट पक्की है। आपके {appliance} में क्या समस्या है, "
                   "घर के पास कोई पहचान की जगह है, और क्या {time} ठीक है?",
    "ask_reschedule": "ज़रूर, समय बदलते हैं। कल कौन सा समय ठीक है? खाली: {free}। "
                      "अपने {appliance} की समस्या और घर के पास की पहचान की जगह भी बताएँ।",
    "not_home": "कोई बात नहीं, {time} कोई नहीं आएगा। क्या कल कोई और समय ठीक है? खाली: {free}।",
    "slot_full": "माफ़ कीजिए, {time} भर चुका है। खाली: {free}। कौन सा ठीक है?",
    "vague_time": "मैं सही समय बुक करना चाहता हूँ। कल खाली: {free}। कौन सा ठीक है?",
    "ask_problem": "आपके {appliance} में क्या समस्या है?",
    "ask_landmark": "घर के पास कोई पहचान की जगह है, जैसे मंदिर, स्कूल या दुकान?",
    "repeat": "माफ़ कीजिए, मैं समझ नहीं पाया। ",
    "faq_unknown": "यह जानकारी मेरे पास नहीं है, हमारी टीम आपको बताएगी।",
    "nothing_free": "कल और कुछ नहीं",
    "bye_keep": "धन्यवाद। तकनीशियन कल {time} आएगा।",
    "bye_move": "हो गया। आपकी विज़िट अब कल {time} है।",
    "bye_cancel": "आपकी विज़िट रद्द हो गई है। बताने के लिए धन्यवाद।",
    "bye_human": "धन्यवाद। हमारी टीम जल्द आपसे संपर्क करेगी।",
    "bye_urgent": "कृपया उपकरण बंद करें, सुरक्षित हो तो प्लग निकाल दें, और उसे इस्तेमाल न करें। "
                  "मैं अभी आपको हमारी टीम को सौंप रहा हूँ।",
    "bye_stop": "ठीक है। हम आपको दोबारा कॉल नहीं करेंगे। नमस्ते।",
}


def say(key: str, visit: dict, slot: str | None = None, free: list[str] = (), **extra) -> str:
    """Fill one message for this customer, in this customer's language."""
    text, times = (HI, SLOTS_HI) if visit["language"] == "hi" else (EN, SLOTS)
    slot = slot or visit["slot"]
    return text[key].format(
        name=visit["name"],
        appliance=visit["appliance"],
        time=times.get(slot, ""),
        free=", ".join(times[s] for s in free) or text["nothing_free"],
        **extra,
    )

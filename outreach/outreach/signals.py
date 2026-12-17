"""What a site already has, detected in code from its HTML, network requests and buttons (no model):
chat widgets, call-back widgets, booking systems, messengers, platform, call-to-action wording, visible prices."""

import re

CHAT_WIDGETS = {
    "jivo": r"jivosite\.com|jivo\.chat|code\.jivo",
    "tawk": r"tawk\.to",
    "tidio": r"tidio\.co|tidiochat",
    "crisp": r"crisp\.chat",
    "helpcrunch": r"helpcrunch\.com",
    "intercom": r"intercom(cdn)?\.(io|com)|widget\.intercom",
    "livechat": r"livechatinc\.com|cdn\.livechat",
    "chatra": r"chatra\.io",
    "bitrix24": r"site_button/loader|crm/form/loader|bitrix24\.[a-z.]+/b\d+|imopenlines",
    "kommo_amocrm": r"amocrm\.(ru|com)|kommo\.com",
    "sendpulse": r"sendpulse\.com/.*(chat|widget)|sp-chat",
    "replain": r"replain\.cc",
    "carrotquest": r"carrotquest\.(io|app)",
    "facebook_chat": r"customerchat|xfbml\.customerchat",
    "getbutton_elfsight": r"getbutton\.io|static\.elfsight\.com|elfsightcdn",
    "smartsupp": r"smartsupp\.com",
    "zendesk": r"zdassets\.com|zopim",
    "hubspot_chat": r"js\.usemessages\.com",
    "freshchat": r"freshchat|wchat\.freshchat",
    "chaport": r"chaport\.com",
    "umnico": r"umnico\.com",
    "wazzup": r"wazzup24",
}
# call tracking / "call me back" pop-ups: a conversion tool, but not a chat
CALL_WIDGETS = {
    "binotel": r"binotel\.(com|ua)",
    "ringostat": r"ringostat\.(com|net)",
    "callback_widget": r"callbackhunter|callbackkiller|calltouch|getcall|leadback|callback\.(ua|pro)",
}
BOOKING = {
    "doc_ua": r"doc\.ua",
    "helsi": r"helsi\.me",
    "likarni": r"likarni\.com",
    "altegio_yclients": r"altegio\.(com|app)|yclients\.com|n\d+\.yclients",
    "easyweek": r"easyweek\.(io|com\.ua)",
    "booksy": r"booksy\.com",
    "fresha": r"fresha\.com",
    "dikidi": r"dikidi\.(net|ru)",
    "calendly": r"calendly\.com",
    "cal_com": r"cal\.com/",
    "simplybook": r"simplybook\.(me|it)",
    "hotel_engine": r"travelline|exely\.com|bnovo|otelms|servio|wubook|hotelcloud|roomlynx|beds24|cloudbeds",
    "booking_com": r"booking\.com/hotel",
    "restaurant_booking": r"choiceqr|resto\.ua|tableapp|restoplace|reservation\.([a-z]+)",
}
MESSENGER = {
    "telegram": r"(?:https?://)?(t\.me|telegram\.me)/",
    "viber": r"viber://",
    "whatsapp": r"wa\.me/|api\.whatsapp\.com|whatsapp://",
    "messenger": r"m\.me/",
}
PLATFORM = {
    "tilda": r"tildacdn|tilda\.ws",
    "wordpress": r"wp-content|wp-includes",
    "woocommerce": r"woocommerce",
    "wix": r"wixstatic|parastorage|wix\.com",
    "webflow": r"webflow\.(com|io)",
    "horoshop": r"horoshop",
    "prom": r"prom\.ua|my\.prom",
    "shopify": r"cdn\.shopify|myshopify",
    "opencart": r"catalog/view/theme|route=product|opencart",
    "bitrix_cms": r"/bitrix/(templates|js|cache)",
    "joomla": r"/media/jui/|joomla",
    "drupal": r"drupal\.js|/sites/default/files",
    "squarespace": r"squarespace",
}

# CTA wording (uk / ru / en), clickable text only
CTA = {
    "booking_cta": r"запис(атися|атись|уватися)?\s+(на\s+)?(прийом|консультац|огляд|візит)|онлайн[\s-]?запис|записатис|записатьс|"
    r"запис(ь|аться)\s+на\s+прием|онлайн[\s-]?запись|забронюв|бронюванн|забронир|бронирован|"
    r"book\s+(now|an?\s+appointment|online|a\s+table|a\s+room)|make\s+an?\s+appointment|^book$|reserve",
    "callback_cta": r"замовити\s+(дзвінок|зворотн)|зворотн(ій|ий)\s+дзвінок|передзвон|заказать\s+(звонок|обратн)|"
    r"обратный\s+звонок|перезвон|request\s+a\s+call|call\s*back",
    "lead_cta": r"залиш(ити|те)\s+заявк|оставить\s+заявк|оставьте\s+заявк|(отримати|получить|замовити|заказать|безкоштовн\w*|бесплатн\w*)\s+консультац|"
    r"отримати\s+(пропозиц|прайс|розрахун)|получить\s+(предложен|прайс|расчет)|розрахувати\s+вартість|"
    r"рассчитать\s+стоимость|get\s+a\s+(quote|consultation)|request\s+a\s+quote|send\s+request|надіслати\s+заявк|отправить\s+заявк",
    "buy_cta": r"(в|до)\s+кошик|додати\s+в\s+кошик|в\s+корзину|добавить\s+в\s+корзину|add\s+to\s+cart|купити\s+зараз|купить\s+сейчас|оформити\s+замовлення|оформить\s+заказ",
}

# Bot-protection and error pages served instead of the real site. Never bypassed: the prospect is recorded as blocked.
BOT_CHECK = re.compile(
    r"перевірка безпеки|проверка безопасности|security check|just a moment|checking your browser|"
    r"verify you are human|attention required|access denied|ddos-guard|bitninja|captcha",
    re.I,
)

PRICE = re.compile(r"\d[\d\s]*(грн|₴|uah)\b|від\s+\d+\s*(грн|₴)", re.I)


def _hits(patterns, text):
    return [k for k, p in patterns.items() if re.search(p, text, re.I)]


def detect(html, requests, clickables, text):
    tech = "\n".join(requests) + "\n" + html
    hrefs = "\n".join(c.get("href") or "" for c in clickables)
    labels = [c["text"] for c in clickables if c.get("text")]
    cta = {k: sorted({label[:60] for label in labels if re.search(p, label, re.I)})[:4] for k, p in CTA.items()}
    return {
        "chat_widgets": _hits(CHAT_WIDGETS, tech),
        "call_widgets": _hits(CALL_WIDGETS, tech),
        "booking_systems": _hits(BOOKING, tech + "\n" + hrefs),
        "messengers": _hits(MESSENGER, hrefs),
        "platform": _hits(PLATFORM, tech),
        "cta": {k: v for k, v in cta.items() if v},
        "prices_visible": bool(PRICE.search(text)),
        "phone_links": len(re.findall(r"tel:", hrefs)),
    }

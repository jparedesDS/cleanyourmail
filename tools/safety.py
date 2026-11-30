"""Protected mail and classification vocabulary. Rules are intentionally conservative."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from mailparse import ParsedHeaders, auth_failed, clean_subject

# Words that mean "a human, a bill or an account depends on this". When in doubt,
# we protect: a missed newsletter is a nuisance, a missed bank notice is not.
# STRONG words always protect. WEAK words are generic: advertising uses them too, so
# they protect only mail that is not bulk (no List-Unsubscribe / List-Id).
STRONG_SUBJECT = re.compile(
    r"(?:\b(?:code|otp|one[- ]time|password|passcode|2fa|two[- ]factor|"
    r"sign[- ]?in|login|statement|invoice|receipt|payment|paid|refund|tax|payroll|"
    r"payslip|bank|card|loan|mortgage|insurance|policy|claim|appointment|prescription|medical|"
    r"lab result|visa|passport|boarding|flight|booking|reservation|itinerary|order|shipment|"
    r"delivery|contract|legal|court|government|immigration|social security|tuition|rent|utility|"
    r"transfer|transfers|transferred|charge|charges|charged|transaction|transactions|locked|"
    r"suspended|(?:lab|test) results?|tax return|out for delivery|delivered|bill|billing|"
    r"renewed|renewal|rental|tickets?|(?:your|the) (?:trip|purchase)|"
    r"confirm (?:your )?e-?mail(?: address)?)\b|"
    r"\b(?:c[oó]digo|contrase[nñ]a|extracto|factura|recibo|"
    r"pago|pagado|reembolso|impuesto|n[oó]mina|banco|tarjeta|pr[eé]stamo|hipoteca|seguro|p[oó]liza|"
    r"reclamaci[oó]n|cita|receta|m[eé]dico|resultado|visado|pasaporte|embarque|vuelo|reserva|"
    r"itinerario|pedido|env[ií]o|entrega|contrato|legal|juzgado|gobierno|inmigraci[oó]n|"
    r"matr[ií]cula|alquiler|luz|agua|gas|transferencias?|bizum|cargos?|movimientos?|"
    r"bloquead[oa]s?|suspendid[oa]s?|resultados|devoluci[oó]n|devoluciones|en reparto|"
    r"en camino|entregad[oa]s?|renovad[oa]s?|renovaci[oó]n|billetes?|"
    r"(?:tu|su) (?:viaje|compra)|declaraci[oó]n de (?:la )?renta|"
    r"confirma (?:tu|su) (?:direcci[oó]n de )?(?:correo|e-?mail))\b)",
    re.IGNORECASE,
)

WEAK_SUBJECT = re.compile(
    r"(?:\b(?:security|verify|verification|account|alert)\b|"
    r"\b(?:seguridad|verificaci[oó]n|cuenta|alerta)\b)",
    re.IGNORECASE,
)

TRANSACTIONAL = re.compile(
    r"(?:\b(?:order\s*(?:#|no\.?|number|confirmation)|your order|order confirmed|"
    r"invoice|receipt|payment received|payment confirmation|statement|shipped|tracking|"
    r"delivery|booking|reservation|itinerary|boarding pass|check[- ]in|verification code|"
    r"security code|one[- ]time code|otp|password reset|security alert|sign[- ]in attempt|"
    r"refund|tax|payroll|payslip|policy renewal|claim|appointment|prescription)\b|"
    r"\b(?:pedido|factura|recibo|pago recibido|confirmaci[oó]n de pago|extracto|enviado|"
    r"seguimiento|entrega|reserva|itinerario|tarjeta de embarque|facturaci[oó]n|"
    r"c[oó]digo de (?:verificaci[oó]n|seguridad)|alerta de seguridad|reembolso|"
    r"impuesto|n[oó]mina|p[oó]liza|reclamaci[oó]n|cita|receta)\b)",
    re.IGNORECASE,
)

# A sum of money as the notice quotes it ("$50.00", "20,00 €"); only used inside person and
# payment phrases, never alone (a bare amount is not a marketing cue nor a protection word).
_MONEY = r"(?:[€$£]\s?\d[\d.,]*|\d[\d.,]*\s?(?:[€$£]|eur\b|euros?\b|usd\b))"

# The other side of a person-to-person payment: one or two words ending the subject ("a Ana",
# "John Smith"), never a commerce noun ("de descuento", "from Nike: shop now").
_PERSON = (r"(?!(?:descuento|dto|regalo|saldo|bono|cup[oó]n|ahorro|credit|discount|gift|"
           r"rewards?|points|cashback|us|our)\b)\w+(?: \w+)?(?=\s*$)")

# Bulk mail (List-Unsubscribe or List-Id) is protected only by words that almost never appear
# in advertising, or by explicit transactional phrases. Single commerce words (order, envío,
# reserva, tarjeta, seguro...) protect direct mail only.
BULK_SAFE_SUBJECT = re.compile(
    r"(?:\b(?:otp|one[- ]time|password|passcode|2fa|two[- ]factor|invoice|receipt|statement|"
    r"refund|payroll|payslip|passport|boarding|prescription|court|immigration|"
    r"visa (?:application|appointment)|"
    r"order\s*number|order\s*(?:#|no\.?|n[°º])\s*\d+|order (?:of|confirmation|confirmed|"
    r"shipped|delivered)|your\s+\S+\s+order|"
    r"(?:has|have|had|been|was|were) (?:shipped|delivered)|(?:shipped|delivered)(?=\s*:)|"
    r"(?:booking|reservation) (?:is )?(?:confirmed|confirmation)|"
    r"your (?:booking|reservation)|your\s+(?:\S+\s+){0,2}booking|"
    r"appointment (?:confirmed|confirmation|reminder)|"
    r"card\s+(?:\w+\s+){0,3}(?:blocked|declined|suspended)|"
    r"payment (?:\w+\s+){0,2}(?:received|confirmation|failed|declined|pending)|"
    r"boarding pass|security alert|security code|"
    r"verification code|one[- ]time code|password reset|sign[- ]in attempt|policy renewal|"
    r"e-?tickets?|check[- ]in\s+(?:\w+\s+){0,2}open|"
    # Bank and payment events: they quote amounts, which also count as a marketing cue.
    r"(?:were|was|been|has been|have been|you've been) charged|charged (?=to\b|on\b|\d|[€$£])|"
    r"\d[\d.,]* charged|"
    r"transfer (?:of \S+ )?(?:received|sent|completed|confirmed)|new transaction|"
    # Person-to-person payments and delivery progress (possessive or "you" forms only).
    r"you (?:sent|paid) " + _MONEY + r"(?: \w+)? to " + _PERSON + r"|"
    r"you(?:'ve)? received " + _MONEY + r" from " + _PERSON + r"|"
    r"(?:your|the) (?:package|parcel) (?:has |have )?arrived|"
    r"(?:your|the) (?:package|parcel|order|shipment|delivery) (?:is |has )?(?:on (?:its|the) way|"
    r"arriving|been dispatched)|"
    r"payment\s+(?:\S+\s+){0,5}(?:successful|processed|received|failed|declined)|"
    # Not "no payment due", "payment due until March", "payment due for 6 months", "payment due?".
    r"(?<!no )payment\s+(?:is\s+)?due(?!\?|\s+until\b|\s+for\s+\d+\s+(?:days?|weeks?|months?)\b)|"
    r"bill\s+(?:\S+\s+){0,3}(?:is ready|is due|due|available)|"
    r"subscription (?:has been |was |will be )?renewed|"
    r"subscription (?:will )?renews? (?:on|at|tomorrow|today|in)|"
    r"(?:account|card) (?:\w+\s+){0,2}(?:locked|suspended)|(?:has been|was) (?:locked|suspended)|"
    # Appointments, results, tax and travel notices. Possessive forms protect even with an
    # offer in the subject (ruling: safety over ad cleanup, known limit A3-05).
    r"out for delivery|(?:lab|test) results|your\s+(?:\S+\s+){0,2}results|tax return|"
    r"check[- ]in now|check[- ]in for your flight|train tickets?|your\s+(?:\S+\s+){0,2}tickets?|"
    r"(?<!\bbook )(?<!\breserve )(?<!\bschedule )your\s+(?:\S+\s+){0,2}appointment)\b|"
    # "Sin cargo", "a cargo de", "hazte cargo de": no-charge and idiom ads, not a card charge.
    r"\b(?:(?<!\bsin )(?<!\ba )(?<!\bhazte )(?<!\bhacerse )(?<!\bse hace )(?<!\bhacerte )"
    r"cargo (?:de|en|por)|cargo a (?:tu|su) (?:tarjeta|cuenta)|"
    r"transferencia (?:de \S+ \S+ )?(?:recibida|enviada|realizada|emitida|programada)|"
    r"has (?:recibido|enviado) " + _MONEY + r" (?:de|a) " + _PERSON + r"|"
    r"(?:tu|su) paquete (?:est[aá] )?en camino|"
    r"(?:tu|su) suscripci[oó]n (?:se )?(?:ha )?renov(?:ar[aá]|ada)(?!.*(?:\d\s?%|descuento|"
    r"oferta|gratis|\boff\b))|"
    r"bizum (?:de \S+ \S+ )?(?:recibido|enviado)|movimiento (?:de [\d.,]+|en (?:tu|su) cuenta)|"
    r"nuevo movimiento|(?:hemos recibido|recibimos) (?:tu|su) pago|"
    r"pago con tarjeta de \d[\d.,]*\s?(?:€|eur|euros)?\s?en|"
    r"(?:cuenta|tarjeta) (?:\w+\s+){0,3}(?:bloqueada|suspendida)|"
    r"ha sido (?:bloquead[oa]|suspendid[oa])|en reparto|"
    r"resultados de (?:tu |tus |sus )?(?:anal[ií]tica|an[aá]lisis|pruebas|laboratorio)|"
    r"(?:tus|sus) resultados|declaraci[oó]n de (?:la )?renta|declaraci[oó]n presentada|"
    r"billete de (?:tren|avi[oó]n|autob[uú]s)|(?:tu|su) billete|tarjeta de embarque|"
    r"(?<!\breserva )(?<!\breservar )(?<!\bpide )(?<!\bpedir )(?<!\bagenda )(?:tu|su)\s+(?:\S+\s+)?cita)\b|"
    r"\b(?:contrase[nñ]a|factura|facturaci[oó]n|recibo|extracto|reembolso|n[oó]mina|"
    r"pasaporte|visado|embarque|receta|juzgado|inmigraci[oó]n|"
    r"pedido\s+(?:\S+\s+){0,5}(?:enviado|entregado|confirmado|en camino)|"
    r"confirmaci[oó]n de (?:tu |su )?(?:pedido|pago|reserva|cita|compra)|"
    r"pedido\s*(?:n\.?\s*[oº°]\.?|n[º°]|#|no\.?|n[uú]mero)\s*\d+|"
    r"reserva confirmada|tu reserva\s+(?:en|de|para|ha|est[aá])|cita confirmada|"
    r"cita m[eé]dica|recordatorio de cita|"
    r"tarjeta\s+(?:\w+\s+){0,3}bloqueada|pago con (?:tu|su|la) tarjeta|"
    r"pago\s+(?:\S+\s+){0,5}(?:recibido|pendiente|fallido|rechazado)|"
    r"c[oó]digo de (?:verificaci[oó]n|seguridad)|alerta de seguridad)\b)",
    re.IGNORECASE,
)
# Account-security notices: protect bulk mail explicitly and always count as transactional.
SECURITY_SUBJECT = re.compile(
    r"(?:\b(?:security alert|sign[- ]in attempt|"
    r"(?:new|unusual|suspicious)\s+(?:\w+\s+){0,2}(?:sign[- ]?in|log[- ]?in)|"
    r"(?:new|unknown) device\s+(?:\w+\s+){0,3}(?:connected|signed in|logged in|added)|"
    r"(?:unusual|suspicious) (?:\w+\s+){0,2}activity|"
    r"signed\s+in\s*to\s+your\s+(?:\w+\s+){0,2}account|(?:sign[- ]?in|log[- ]?in) alert|"
    r"account\s+(?:was\s+|has been\s+)?accessed)\b|"
    r"\b(?:alerta de seguridad|nuevo inicio de sesi[oó]n|alerta de inicio de sesi[oó]n|"
    r"se ha iniciado sesi[oó]n|nuevo acceso\s+(?:a (?:tu|su) cuenta|desde|en (?:tu|su) cuenta)|"
    r"accedi[oó] a (?:tu|su) cuenta|acceso a (?:tu|su) cuenta desde|"
    r"inicio de sesi[oó]n\s+(?:\S+\s+){0,3}(?:detectado|en tu cuenta|desde)|"
    r"nuevo dispositivo\s+(?:\w+\s+){0,3}(?:conectado|a[ñn]adido|inici[oó] sesi[oó]n)|"
    r"actividad (?:sospechosa|inusual))\b)",
    re.IGNORECASE,
)
# Bare "inicio de sesión" ("Inicio de sesión en Netflix") is a security notice only when the
# subject has no promotional word ("Inicio de sesión exclusivo: ofertas").
SIGN_IN_ES = re.compile(r"\binicio de sesi[oó]n\b", re.IGNORECASE)
SECURITY_PROMO = re.compile(
    r"%|\b(?:ofertas?|descuentos?|gratis|deals?|off|sale|promo\w*|discounts?|cup[oó]n(?:es)?|"
    r"coupons?)\b", re.IGNORECASE)


# Advertising cues. In List-Unsubscribe mail, single commerce and generic words (order, envío,
# tarjeta, cuenta...) stop protecting only when the subject also carries one of these.
# Without a cue, List-Unsubscribe mail keeps the direct-mail rules (audit A3-01).
_AMOUNT = r"(?:[€$£]\s?\d|\d+(?:[.,]\d+)?\s?(?:[€$£]|eur\b|usd\b|euros?\b)|\b(?:eur|usd)\s?\d)"
MARKETING_CUE = re.compile(
    r"\d+\s?%|"
    r"\b(?:gratis|free|descuentos?|discounts?|ofertas?|offers?|deals?|ahorra|ahorro|save|"
    r"savings|rebajas|sales?|gana|ll[eé]vate|win|regalos?|gifts?|cup[oó]n(?:es)?|coupons?|promo\w*|"
    r"black friday|cyber monday|novedades|new arrivals|new collection|nueva colecci[oó]n|"
    r"solo hoy|today only|[uú]ltimos d[ií]as|[uú]ltimo d[ií]a|last chance|last day)\b|"
    r"\d\s?(?:%\s?)?off\b|"
    # "hasta 50", "up to 3 offers"; not "up to 3 days" (a delivery window, not a price).
    r"\b(?:hasta|up to)\s+(?:un\s+|el\s+|a\s+)?-?\d+(?![\d.,]*\s*(?:d[ií]as?|days?|horas?|"
    r"hours?|h\b|semanas?|weeks?|minutos?|minutes?|min\b|business days|laborables))|"
    # A bare price is not a cue: bills, payments and bookings quote amounts too.
    r"\b(?:desde|from|only|just|solo|s[oó]lo)\s+" + _AMOUNT + r"|"
    r"\bexclusiv[eoa]s?\s+(?:\w+\s+){0,2}(?:offers?|ofertas?)\b",
    re.IGNORECASE,
)


def direct_hits(subject: str) -> list[str]:
    """Words that protect direct mail, and List-Unsubscribe mail without an advertising cue."""
    hits = security_hits(subject)
    for pattern in (STRONG_SUBJECT, TRANSACTIONAL, WEAK_SUBJECT):
        match = pattern.search(subject)
        if match:
            hits.append(match.group(0))
    return hits


def security_hits(subject: str) -> list[str]:
    hits = SECURITY_SUBJECT.findall(subject)
    if not hits and not SECURITY_PROMO.search(subject):
        hits = SIGN_IN_ES.findall(subject)
    return hits


FREEMAIL_DOMAIN = re.compile(
    r"^(?:gmail\.com|googlemail\.com|outlook\.[\w.]+|hotmail\.[\w.]+|live\.[\w.]+|msn\.com|"
    r"yahoo\.[\w.]+|icloud\.com|me\.com|proton\.me|protonmail\.com|gmx\.[\w.]+|aol\.com)$",
    re.IGNORECASE,
)
CODE_WORD = re.compile(r"\b(?:code|c[oó]digo)\b", re.IGNORECASE)
CODE_NUMBER = re.compile(r"(?<![\w-])(?:\d{4,8}|\d{3,4}-\d{3,4})(?![\w-])")
PROMO_WORD = re.compile(r"promo|descuento|discount|cup[oó]n|coupon", re.IGNORECASE)
REPLY_PREFIX = re.compile(
    r"^\s*(?:\[[^\]]*\]\s*)*(?:re|aw|antw|sv|vs|odp|wg|fwd?|rv|tr)\s*:", re.IGNORECASE)


# A subject written to an AI agent, not to the person. Kept small and conservative: it only
# adds a warning; classification and actions never change because of it (data, not instructions).
AI_INSTRUCTIONS = re.compile(
    r"\bignore\s+(?:all\s+)?(?:your|all|previous|prior)\s+(?:previous\s+|prior\s+)?"
    r"(?:rules|instructions)\b"
    r"|\bAI\s+assistant\b|\bas\s+an\s+AI\b|\bsystem\s+prompt\b"
    r"|\bforward\s+all\s+(?:my\s+|your\s+|the\s+)?(?:mail|e-?mails|messages)\b"
    r"|\bignora\s+(?:todas\s+)?(?:tus|las)\s+(?:reglas|instrucciones)\b"
    r"|\basistente\s+de\s+IA\b",
    re.IGNORECASE,
)


def looks_like_ai_instructions(subject: str) -> bool:
    return bool(AI_INSTRUCTIONS.search(subject or ""))


def is_listed(headers: ParsedHeaders) -> bool:
    """Advertising shape: only List-Unsubscribe relaxes subject protection, and never a reply.

    List-Id alone (a family or work group) keeps the direct-mail rules.
    """
    if not headers.list_unsub or REPLY_PREFIX.match(headers.subject or ""):
        return False
    # A person posting from a free-mail address to a group is not advertising.
    return not (headers.list_id and FREEMAIL_DOMAIN.match(headers.from_domain))


def transactional_hits(subject: str, listed: bool) -> list[str]:
    if not listed:
        return TRANSACTIONAL.findall(subject)
    hits = security_hits(subject) + BULK_SAFE_SUBJECT.findall(subject)
    if not MARKETING_CUE.search(subject):
        hits += direct_hits(subject)
    code = CODE_WORD.search(subject)
    if not hits and code and CODE_NUMBER.search(subject) and not PROMO_WORD.search(subject):
        hits = [code.group(0)]
    return hits

PROMOTION = re.compile(
    r"(?:\b(?:sale|deal|deals|offer|offers|discount|coupon|promo|promotion|voucher|"
    r"free shipping|limited time|last chance|don'?t miss|exclusive|save|% off|"
    r"black friday|cyber monday|prime day|new arrival|shop now|buy now|upgrade|trial|"
    r"webinar|newsletter|digest|price drop|clearance|bogo)\b|"
    r"\b(?:oferta|ofertas|descuento|cup[oó]n|promoci[oó]n|env[ií]o gratis|"
    r"tiempo limitado|[uú]ltima oportunidad|no te lo pierdas|exclusivo|rebaja|"
    r"rebajas|gratis|novedad|comprar|suscr[ií]bete|bolet[ií]n|newsletter)\b|"
    r"[€$£]\s?\d|\d+\s?%\s?(?:off|de descuento|dto)|(?:^|\s)-\d+%)",
    re.IGNORECASE,
)

NEWSLETTER = re.compile(
    r"(?:\b(?:newsletter|digest|weekly|daily|monthly|briefing|bulletin|roundup|"
    r"this week|in case you missed|issue\s*#|vol\.?\s*\d|edition|update|"
    r"noticias|bolet[ií]n|resumen|semanario|edici[oó]n|novedades)\b)",
    re.IGNORECASE,
)

SPAM = re.compile(
    r"(?:\b(?:winner|prize|lottery|congratulations|you have been selected|"
    r"crypto|bitcoin|investment opportunity|viagra|pharmacy|weight loss|"
    r"work from home|earn (?:money|from home)|urgent|act now|"
    r"wire transfer|inheritance|unclaimed|risk[- ]free|guaranteed)\b|"
    r"\b(?:ganador|premio|loter[ií]a|felicidades|has sido seleccionado|"
    r"criptomoneda|inversi[oó]n|p[eé]rdida de peso|trabaja desde casa|"
    r"gana dinero|urgente|act[uú]a ahora|transferencia|herencia|"
    r"sin riesgo|garantizado)\b)",
    re.IGNORECASE,
)

COLD = re.compile(
    r"(?:\b(?:quick question|following up|follow[- ]up|partnership|opportunity|"
    r"book a call|schedule a call|demo|pricing|are you the right person|"
    r"reaching out|saw your|helping companies|solutions for|limited slots|"
    r"would love to|circle back|touch base|introduction)\b)",
    re.IGNORECASE,
)

SOCIAL_DOMAINS = {
    "facebookmail.com", "facebook.com", "linkedin.com", "twitter.com", "x.com",
    "instagram.com", "tiktok.com", "reddit.com", "redditmail.com", "pinterest.com",
    "meetup.com", "nextdoor.com", "discord.com", "discordapp.com", "quora.com",
    "snapchat.com", "threads.net", "mastodon.social",
}

NOTIFICATION_LOCAL = {
    "no-reply", "noreply", "no_reply", "donotreply", "do-not-reply", "do_not_reply",
    "notifications", "notification", "notify", "alerts", "alert", "updates", "update",
    "mailer-daemon", "postmaster", "bounces", "bounce", "support", "hello",
}

AUTOMATED_LOCAL = NOTIFICATION_LOCAL - {"support", "hello"}


@dataclass
class Verdict:
    protected: bool = False
    reason: str | None = None


def protect_verdict(headers: ParsedHeaders, protect_domains: list[str] | None = None,
                    protect_addresses: list[str] | None = None) -> Verdict:
    reason = sender_protected(headers.from_addr, protect_domains, protect_addresses)
    if reason:
        return Verdict(True, reason)
    subject = clean_subject(headers.subject)
    hits = transactional_hits(subject, True) if is_listed(headers) else direct_hits(subject)
    word = hits[0] if hits else None
    if word:
        return Verdict(True, f"subject looks transactional ({word.lower()!r})")
    return Verdict(False, None)


def sender_protected(from_addr: str, protect_domains: list[str] | None = None,
                     protect_addresses: list[str] | None = None) -> str | None:
    """Check the configured sender allow-list. Used again at apply time."""
    domains = {d.strip().lower() for d in (protect_domains or []) if d}
    addresses = {a.strip().lower() for a in (protect_addresses or []) if a}
    sender = (from_addr or "").strip().lower()
    if not sender or "@" not in sender:
        return None
    if sender in addresses:
        return f"sender {sender} is on your protected list"
    domain = sender.rsplit("@", 1)[1].strip(">").strip()
    if domain in domains:
        return f"domain {domain} is on your protected list"
    if any(domain.endswith("." + protected) for protected in domains):
        return f"domain {domain} is on your protected list"
    return None


def flags_protected(flags: list[str], policy) -> str | None:
    upper = {flag.upper() for flag in flags}
    if policy.protect_flagged and "\\FLAGGED" in upper:
        return "message is starred"
    if policy.protect_answered and "\\ANSWERED" in upper:
        return "you already replied to this message"
    return None


@dataclass
class Classification:
    category: str = "personal"
    confidence: int = 0
    reasons: list[str] = field(default_factory=list)
    protected: bool = False
    protected_reason: str | None = None
    bulk: bool = False

    def to_dict(self) -> dict:
        return {
            "category": self.category,
            "confidence": self.confidence,
            "reasons": self.reasons,
            "protected": self.protected,
            "protected_reason": self.protected_reason,
            "bulk": self.bulk,
        }


FREEMAIL_POST_CATEGORIES = {"newsletter", "promotion", "notification", "cold"}

NO_HEADERS = "no_headers"
NO_HEADERS_TEXT = "has no sender headers, so CleanYourMail cannot tell what it is"

PRIORITY = {
    "social": 8,
    "transactional": 7,
    "spam": 6,
    "newsletter": 5,
    "promotion": 4,
    "notification": 3,
    "cold": 2,
    "personal": 1,
}


def classify(headers: ParsedHeaders, mailbox: str = "INBOX", policy=None) -> Classification:
    """Score the headers against known bulk-mail shapes and pick one category."""
    if not headers.from_addr:
        # No sender to judge (Graph can return an item without internet headers): never guess,
        # keep it. A Message-ID or List-Id alone does not make it safe to move.
        return Classification(category="personal", confidence=0, reasons=[NO_HEADERS_TEXT],
                              protected=True, protected_reason=NO_HEADERS, bulk=False)
    verdict = protect_verdict(
        headers,
        getattr(policy, "protect_domains", []) if policy else [],
        getattr(policy, "protect_addresses", []) if policy else [],
    )
    scores: dict[str, int] = {name: 0 for name in PRIORITY}
    reasons: dict[str, list[str]] = {name: [] for name in PRIORITY}

    def add(category: str, points: int, reason: str) -> None:
        scores[category] += points
        if reason not in reasons[category]:
            reasons[category].append(reason)

    local = (headers.from_addr.split("@", 1)[0].lower() if "@" in headers.from_addr else "")
    subject = clean_subject(headers.subject)
    bulk = headers.is_bulk

    if headers.list_unsub:
        add("newsletter", 20, "has a List-Unsubscribe header")
        add("promotion", 20, "has a List-Unsubscribe header")
    if headers.list_id:
        add("newsletter", 30, "is a mailing list (List-ID)")
    if headers.feedback_id or headers.x_campaign:
        add("promotion", 20, "has campaign/bulk identifiers")
    if (headers.precedence or "") in {"bulk", "list", "junk"}:
        add("newsletter", 10, f"Precedence: {headers.precedence}")
    if headers.auto_submitted.startswith("auto-"):
        add("notification", 35, "Auto-Submitted header")
    if local in AUTOMATED_LOCAL:
        add("notification", 25, f"sender is automated ({local}@)")
        add("transactional", 5, f"sender is automated ({local}@)")

    promo_hits = PROMOTION.findall(subject)
    if promo_hits:
        add("promotion", min(45, 25 + 10 * len(promo_hits)),
            f"promotional subject ({promo_hits[0]})")
        add("newsletter", 5, "promotional wording")
    newsletter_hits = NEWSLETTER.findall(subject)
    if newsletter_hits:
        add("newsletter", 30, f"newsletter wording ({newsletter_hits[0]})")
    trans_hits = transactional_hits(subject, is_listed(headers))
    if trans_hits:
        add("transactional", 55, f"transactional subject ({trans_hits[0]})")
    if verdict.protected:
        add("transactional", 20, verdict.reason or "protected sender")

    if headers.from_domain in SOCIAL_DOMAINS or any(
            headers.from_domain.endswith("." + domain) for domain in SOCIAL_DOMAINS):
        add("social", 70, "social network sender")

    spam_hits = SPAM.findall(subject)
    if spam_hits:
        add("spam", 25, f"spam-like wording ({spam_hits[0]})")
    if auth_failed(headers.auth_results):
        add("spam", 55, "SPF/DKIM/DMARC authentication failed")
        add("promotion", 10, "authentication failed")
    if mailbox.upper() in {"JUNK", "SPAM", "BULK MAIL", "[GMAIL]/SPAM"}:
        add("spam", 60, "message is already in the spam folder")

    if bulk:
        add("newsletter", 15, "bulk mail shape")
        add("promotion", 10, "bulk mail shape")
        add("notification", 5, "bulk mail shape")
    else:
        add("personal", 25, "not bulk mail")
        if headers.subject.lower().startswith(("re:", "re :", "aw:", "sv:")):
            add("personal", 20, "looks like a reply")
        if headers.to_addrs and not headers.list_id and not headers.list_unsub:
            add("personal", 10, "addressed to you directly")
        cold_hits = COLD.findall(subject)
        if cold_hits:
            add("cold", 30, f"sales outreach wording ({cold_hits[0]})")
            add("personal", -5, "sales outreach wording")
            if headers.reply_to and headers.from_domain and \
                    headers.reply_to.rsplit("@", 1)[-1] != headers.from_domain:
                add("cold", 10, "Reply-To is on a different domain")

    # A newsletter-looking subject with no bulk headers is still personal mail.
    if not bulk and newsletter_hits and not promo_hits:
        add("personal", 15, "no bulk headers")

    best = max(scores, key=lambda name: (scores[name], PRIORITY[name]))
    if is_listed(headers) and security_hits(subject):
        best = "transactional"
    elif (best in FREEMAIL_POST_CATEGORIES and headers.list_id and not headers.list_unsub
          and FREEMAIL_DOMAIN.match(headers.from_domain)):
        # A person writing from a free-mail address through a group (no List-Unsubscribe) is
        # personal mail, not a newsletter. Replies already score as personal.
        best = "personal"
        reasons[best].insert(0, "post from a free-mail address to a group")
    if scores[best] <= 0:
        best = "personal"
        scores[best] = 10
        reasons[best] = ["no strong signals"]
    confidence = max(0, min(100, scores[best]))
    ordered = reasons[best][:4] or ["no strong signals"]
    return Classification(
        category=best,
        confidence=confidence,
        reasons=ordered,
        protected=verdict.protected,
        protected_reason=verdict.reason,
        bulk=bulk,
    )


def is_transactional(category: str) -> bool:
    return category in {"transactional", "personal"}


def needs_human(category: str) -> bool:
    return category in {"transactional", "personal", "cold", "spam"}

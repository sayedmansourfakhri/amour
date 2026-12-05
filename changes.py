# changes.py - compare last week's report with this week's and explain what changed.
import os
import re
import smtplib
from email.message import EmailMessage

from llm import get_llm

llm = get_llm()


def source_urls(report):
    if "Sources:" not in report:
        return set()
    return set(re.findall(r" - (https?://\S+)", report.split("Sources:", 1)[1]))


def describe_changes(goal, old_report, new_report):
    old_urls, new_urls = source_urls(old_report), source_urls(new_report)
    added, removed = new_urls - old_urls, old_urls - new_urls
    facts = f"New sources: {len(added)}. Sources no longer found: {len(removed)}."
    if not old_report:
        return "First check for this topic, nothing to compare yet. " + facts
    prompt = (
        f"Goal: {goal}\n\nLAST WEEK'S REPORT:\n{old_report.split('Sources:')[0][:2500]}\n\n"
        f"THIS WEEK'S REPORT:\n{new_report.split('Sources:')[0][:2500]}\n\n"
        "WHAT CHANGED? List up to 4 short bullet points about real differences "
        "(new suppliers, price changes, new trends, things that disappeared). "
        "If nothing important changed, say so in one line."
    )
    return llm.invoke(prompt).text.strip() + "\n\n" + facts


def send_email(subject, body):
    """Optional: only works if EMAIL_ADDRESS and EMAIL_APP_PASSWORD are in .env (Gmail)."""
    address, password = os.getenv("EMAIL_ADDRESS"), os.getenv("EMAIL_APP_PASSWORD")
    if not (address and password):
        return False
    msg = EmailMessage()
    msg["Subject"], msg["From"], msg["To"] = subject, address, address
    msg.set_content(body)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(address, password)
        server.send_message(msg)
    return True

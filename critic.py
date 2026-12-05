# critic.py - a second agent that reviews the Writer's report and improves it.
# This pattern is called "reflection": the AI checks its own work before you see it.
from llm import get_llm

llm = get_llm()


def split_report(report):
    if "\n\nSources:\n" in report:
        body, sources = report.split("\n\nSources:\n", 1)
        return body, "\n\nSources:\n" + sources
    return report, ""


def critique_and_improve(goal, report):
    body, sources_part = split_report(report)
    prompt = (
        "You are AMOUR's Critic, a strict business research editor.\n"
        f"Goal: {goal}\n\nDraft report:\n{body}\n\n"
        "Check the draft for: claims without a [n] citation, vague advice, missing "
        "numbers or names, repetition, and anything that does not answer the goal.\n"
        "Reply in EXACTLY this format:\n"
        "CRITIC NOTES:\n- (up to 4 short notes on what you fixed)\n"
        "IMPROVED REPORT:\n(the full improved report; keep every [n] citation; "
        "never add facts or citation numbers that are not in the draft)"
    )
    reply = llm.invoke(prompt).text
    if "IMPROVED REPORT:" not in reply:
        return report, ["Critic reply was unclear, so the original report was kept."]
    notes_part, improved = reply.split("IMPROVED REPORT:", 1)
    notes = [line.strip("-• ").strip() for line in notes_part.replace("CRITIC NOTES:", "").splitlines()
             if line.strip("-• ").strip()]
    return improved.strip() + sources_part, notes[:4]

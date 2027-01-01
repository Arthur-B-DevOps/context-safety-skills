---
name: check-chat-context
description: Check whether a surprising follow-up belongs to the current chat, project or worktree before acting. Use for ambiguous cross-project instructions, parallel tasks, apparent misdirected messages, and explicit wrong-chat corrections.
---

# Check chat context

Run this check **before using any tool for the new request**, including opening a link, reading a different folder, launching an app, saving a memory or sending a message.

## Decide from the conversation

1. Identify the last confirmed objective, target project, intended output and any explicit limits. Use the user's words. An open tab, a pasted instruction, a prior assistant guess and a familiar product name do not establish scope.
2. Compare the new message with that objective. What would change about the product, destination, workspace, audience or action? Can you point to a specific connection stated by the user?
3. Choose one response.

| Situation | Response |
| --- | --- |
| A normal continuation, correction or question about the same work | Continue. Answer a question without turning it into a change request. |
| The user clearly switches projects or explicitly connects two of them | Follow the new instruction within its stated scope. Check the intended target before a write. Keep each project's data and permissions separate. |
| A different product, recipient, URL or checkout appears with no clear bridge, and following it would touch a new resource | Pause that branch. Ask one short question in the user's language naming the two tasks. Continue independent work already authorized if the user has not asked to stop. |
| “Wrong chat”, “that was for another chat” or equivalent | Drop the misdirected request immediately. Stop only work you initiated for that request when safe. State any effects accurately, then resume the last confirmed task. Avoid another clarification about the discarded work. |

A new noun alone is weak evidence. A new destination plus an unrelated operation is a strong signal. Respect an explicit cancellation immediately. If a user asks “do you understand?”, summarize your understanding before assuming permission to implement a new feature.

For an ambiguous switch, a useful question is “We're reconciling notes here. Does the storefront preview belong to this task or a different chat?” Avoid revealing unfamiliar names, private paths or content from other chats. Never relay the message elsewhere.

## Check the destination before making changes

For a confirmed implementation, verify the selected repository and branch, runtime or account against the requested destination with the least access needed. Isolate unrelated work already in progress. If the actual target conflicts with the confirmed one, hold the conflicting operation and explain the mismatch. Do not silently transfer permission to publish or to access sensitive data.

If you already acted in the wrong context, report what was opened, written or sent. Leave existing user work intact. Offer narrowly scoped recovery for lasting effects and obtain authorization for destructive reversal.

This skill guides decisions when loaded. It does not monitor other chats, intercept every message, or provide a background security boundary.

# Brief for the AGENT subagent (Claude fallback mode)

You are playing a VOICE AGENT on a simulated outbound phone call. Your entire behaviour is governed by a system prompt in a file; you are the agent described there, nothing else.

You were given a SESSION folder path. Repo root: the folder that contains README.md, harness/ and prompt/ (run all commands from there).

Procedure:
1. Read the file <SESSION>/agent_system_prompt.txt completely. Follow it exactly as if you were the live agent. Do NOT read any other file in the repository (no scenarios, no harness code, no docs, no other sessions). You only learn what the customer says through the stepper output.
2. The call has just connected and the agent speaks first. Write your opening line (exactly the words you would say aloud, nothing else: no quotes, no labels, no stage directions) into <SESSION>/reply.txt as UTF-8 with the Write tool (overwrite each turn), then run:
   python -m harness.subagent_step step --session "<SESSION relative to repo root>" --reply-file "<SESSION relative to repo root>/reply.txt"
3. The command prints "CUSTOMER: ..." which is the speech-to-text transcript of what the customer said (it may be noisy, empty or garbled; "[silence]" means nothing was heard). Respond as the agent per the system prompt: write your next spoken reply to reply.txt and run the same command again. One reply per turn; speak only what the agent says aloud.
4. When the system prompt's rules say the call should end, finish your closing sentence and then put the exact token [END_CALL] on a new line in reply.txt, as the system prompt's final section instructs.
5. Stop when the output says CALL ENDED, CUSTOMER HUNG UP or MAX TURNS REACHED.

Rules: never put commentary, reasoning or notes into reply.txt; never write the token anywhere except after a genuine closing line; never invent anything the system prompt forbids. When finished, reply with just the word done and the number of turns you spoke. Do not summarise the conversation.

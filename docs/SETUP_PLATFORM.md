# Platform setup guide (Aangan Capital LAP voice agent)

Status: Phase 0 research complete. The step-by-step setup section is written in Phase 7 once the platform is chosen.
Everything below was read on the live official documentation on 2026-12-11. Nothing here is from memory.
Items marked NOT VERIFIED could not be confirmed on an official page after a real attempt.

---

## Part A. Verified facts: Retell AI (docs.retellai.com, retellai.com/pricing)

### A1. Dynamic variables
- Syntax `{{variable_name}}` in prompt, tool descriptions, begin message, transfer/webhook fields. Spaces inside braces trimmed. Dot-notation into JSON does not work.
  Source: https://docs.retellai.com/build/dynamic-variables (accessed 2026-12-11)
- Outbound call: pass `retell_llm_dynamic_variables` (object of string values) in `POST /v2/create-phone-call`. Under 400 KB total.
  Source: https://docs.retellai.com/api-references/create-phone-call (accessed 2026-12-11)
- Missing variable: placeholder "remains in its raw form with the curly braces intact", so the literal text would reach the TTS. Empty string replaces with nothing. Agent-level `default_dynamic_variables` on the Retell LLM act as fallbacks (dashboard: Security and fallback settings). Precedence low to high: agent defaults, environment values, contact fields, request values, collected values, live overrides.
  Sources: https://docs.retellai.com/build/dynamic-variables ; https://docs.retellai.com/api-references/create-retell-llm (accessed 2026-12-11)

### A2. Built-in variables and conversation history
- Time: `{{current_time}}`, `{{current_time_[timezone]}}` (e.g. `{{current_time_Asia/Kolkata}}`), `{{current_hour}}`, `{{current_calendar}}`. Unqualified time uses `system_timezone` (agent timezone, else America/Los_Angeles); `system_timezone` can be passed per call.
- Phone: `{{direction}}`, `{{user_number}}`, `{{agent_number}}`. Session: `{{call_id}}`, `{{session_duration}}`, `{{caller_silence_ms}}` and others.
- There is no built-in `conversation_history` variable. For the built-in Retell LLM the docs do not state how history reaches the model (NOT VERIFIED). For the custom-LLM websocket, Retell sends the full transcript as a list of agent/user utterances, mapped to assistant/user chat messages.
  Sources: https://docs.retellai.com/build/dynamic-variables ; https://docs.retellai.com/api-references/llm-websocket ; https://docs.retellai.com/integrate-llm/integrate-llm (accessed 2026-12-11)
- Consequence: the prompt must not contain a literal `{{conversation_history}}` or `{{customer_utterance}}` placeholder on Retell, or it will be read aloud.

### A3. First message for outbound
- Retell LLM `begin_message`: "First utterance said by the agent in the call." Not set: LLM generates it. Empty string: agent waits for the user. `start_speaker` enum `user` | `agent`.
- Per-call override: `agent_override.retell_llm.begin_message`, `begin_after_user_silence_ms`, `agent_override.agent.begin_message_delay_ms` (0 to 5000).
- Dashboard: Welcome Message, "User speaks first" or "AI speaks first" with "Dynamic message" or "Custom message"; "Pause Before Speaking" for AI-first.
- Dynamic variables are allowed in the begin message.
  Sources: https://docs.retellai.com/api-references/create-retell-llm ; https://docs.retellai.com/api-references/create-phone-call ; https://docs.retellai.com/build/single-multi-prompt/configure-basic-settings (accessed 2026-12-11)

### A4. Ending and transferring a call
- End Call tool: dashboard tools, "+ Add", "End Call". "By default, the agent won't end the call automatically." Conditions are written in the prompt, e.g. "use the end_call tool to terminate the conversation."
- API: `general_tools` entry `{ "type": "end_call", "name": "...", "description": "..." }`.
- Transfer Call tool exists (cold, warm, agentic warm); phone calls only. Not needed for this assignment (the brief asks for a statement that a specialist will call, not a live transfer).
- Custom-LLM path: return `end_call: true`.
  Sources: https://docs.retellai.com/build/single-multi-prompt/end-call ; https://docs.retellai.com/api-references/create-retell-llm ; https://docs.retellai.com/build/prompt-engineering-guide ; https://docs.retellai.com/api-references/llm-websocket (accessed 2026-12-11)

### A5. Hindi support
- Agent `language` accepts one locale or an array. `hi-IN` and `en-IN` are in the enum. No `multi` value in the current API; pass an array for multilingual. Legacy "Multilingual" dashboard option is deprecated in favour of multiselect. en-US plus hi-IN routes STT to the multilingual pipeline, which is less accurate per language.
- STT for Hindi (`hi-IN`): Deepgram, Azure, Soniox, AssemblyAI. Code-switching: Deepgram and Soniox any-to-any; Azure single-language only.
- TTS for Hindi: Platform, MiniMax, Cartesia, Inworld, Fish Audio, ElevenLabs (eleven_v3, eleven_flash_v2_5, eleven_multilingual_v2; not eleven_flash_v2), OpenAI. One voice provider and one ASR provider must each cover all selected languages.
- Specific Hindi voice names: NOT VERIFIED from docs; the dashboard greys out unsupported languages per voice.
  Sources: https://docs.retellai.com/api-references/create-agent ; https://docs.retellai.com/agent/multilingual ; https://docs.retellai.com/agent/language ; https://docs.retellai.com/build/language-support (accessed 2026-12-11)

### A6. Call-behaviour settings (create-agent API unless noted)
- Voicemail: `voicemail_option` with action hangup | static_text | prompt | bridge_transfer; detection in the first 3 minutes. Dashboard: Call settings, "Voicemail Detection"; new blank agents default ON with "Hang up if reaching voicemail"; separate "IVR Hangup" toggle.
  Source: https://docs.retellai.com/build/handle-voicemail (accessed 2026-12-11)
- `interruption_sensitivity` 0 to 1 (API default 1, dashboard 0.9; lower for noisy lines). `responsiveness` 0 to 1 (default 1; lower waits longer before replying).
- `end_call_after_silence_ms` min 10000, default 600000. `max_call_duration_ms` default 3600000. `reminder_trigger_ms` default 10000, `reminder_max_count` default 1.
- `pronunciation_dictionary`: {word, alphabet ipa | cmu, phoneme}. Supported by Platform voices, Cartesia, Inworld, MiniMax, ElevenLabs eleven_v3/v4; NOT by eleven_flash_v2_5, eleven_multilingual_v2, OpenAI, Fish Audio. "Most non-English agents resolve to eleven_flash_v2_5, which doesn't apply entries at runtime", so for "Aangan" and "lakh" prefer Platform, Cartesia or Inworld voices, or eleven_v3/v4.
  Source: https://docs.retellai.com/build/add-pronunciation (accessed 2026-12-11)
- `boosted_keywords` biases transcription toward listed words (useful for "Aangan", "lakh").
- Backchannel: `enable_backchannel` default false, `backchannel_frequency` default 0.8, `backchannel_words` with Hindi defaults.
  Sources: https://docs.retellai.com/api-references/create-agent ; https://docs.retellai.com/build/interaction-configuration ; https://docs.retellai.com/build/handle-background-noise (accessed 2026-12-11)

### A7. LLM and temperature
- `model_config.temperature` 0 to 1, default 0, "a lower value is recommended for tool calling".
- Models include gpt-4.1, gpt-4.1-mini, gpt-5 family, gpt-5.4/5.5/5.6 variants, claude-5-sonnet, claude-5.5-sonnet, claude-5.5-haiku, gemini-3.x flash and others, plus Retell's tell-1. GPT-4o is not in the list. Custom LLM via `response_engine` type `custom-llm` with `llm_websocket_url`.
  Sources: https://docs.retellai.com/api-references/create-retell-llm ; https://docs.retellai.com/build/llm-options ; https://www.retellai.com/pricing (accessed 2026-12-11)

### A8. Free trial, pricing, India calling
- "New accounts start with $10 in free trial credits so you can test Retell before adding a payment method." Granted once per email. A payment method is required before purchasing a phone number. Free minute count: NOT VERIFIED.
  Sources: https://docs.retellai.com/accounts/billing ; https://docs.retellai.com/accounts/add-payment ; https://docs.retellai.com/deploy/purchase-number (accessed 2026-12-11)
- Voice engine $0.055/min billed per second, plus LLM add-on (GPT from $0.0016/min, Claude from $0.0032/min), plus telephony. 20 concurrent calls included.
  Source: https://www.retellai.com/pricing (accessed 2026-12-11)
- Phone numbers: US and Canada only ($2/month). Outbound to India from a Retell number costs $0.15/min (Twilio) or $0.25/min (Telnyx). Own numbers can be imported via SIP trunking (Twilio, Telnyx, Vonage, others).
  Sources: https://docs.retellai.com/deploy/purchase-number ; https://docs.retellai.com/deploy/international-call ; https://docs.retellai.com/deploy/custom-telephony (accessed 2026-12-11)
- Cost implication for the test calls: roughly $0.055 + $0.15 + LLM, about $0.21 per minute to an Indian mobile, so $10 covers roughly 45 minutes of calls, and a card is needed to buy the number.

### A9. Recordings and transcripts
- Dashboard: Data, Call History; recording player, Transcription tab, CSV export that "can also include recording and public log URLs".
- By default "the URLs we generate for call recordings and logs do not expire, allowing you to easily share the links with other people". Signed secure URLs (opt-in) expire.
- API `GET /v2/get-call/{call_id}` returns `recording_url`, `transcript`, `transcript_object`, `public_log_url`, `disconnection_reason`.
  Sources: https://docs.retellai.com/features/session-history ; https://docs.retellai.com/accounts/signed-secure-url ; https://docs.retellai.com/api-references/get-call (accessed 2026-12-11)

---

## Part B. Verified facts: Bolna (www.bolna.ai/docs; docs.bolna.ai redirects there)

### B1. Dynamic variables
- Syntax: "`{variable_name}` is the canonical form. `{{variable_name}}` is also accepted."
- Outbound call: `user_data` object on `POST /call`; values substituted into prompt and welcome message. Batch CSV: `contact_number` column plus any other columns as variables.
- Missing flat variable: NOT VERIFIED. Documented only for nested paths: unresolved `{{path}}` renders as `{path}`; unresolved `{path}` renders empty.
  Sources: https://www.bolna.ai/docs/prompting/using-context.md ; https://www.bolna.ai/docs/api-reference/calls/make.md (accessed 2026-12-11)

### B2. Built-in variables and conversation history
- System variables filled automatically: `agent_id`, `execution_id`, `call_sid`, `from_number`, `to_number`, `current_date`, `current_time`, `timezone`. "Current date and time are automatically appended to the system prompt." Pass `timezone` = Asia/Kolkata in user_data for Indian time.
- No `conversation_history` variable exists. Call-flow page: after each caller turn "the transcript is sent to the LLM with the agent's system prompt", repeated every turn. Explicit "history as chat messages" wording: NOT VERIFIED.
  Sources: https://www.bolna.ai/docs/prompting/using-context.md ; https://www.bolna.ai/docs/concepts/call-flow.md (accessed 2026-12-11)
- Consequence: same as Retell, no literal history placeholder in the prompt. Note the name clash: Bolna's own `current_date` and `current_time` match the brief's variable names, so they are filled automatically.

### B3. First message for outbound
- Dashboard Agent tab: "Agent Welcome Message", supports `{{variable_name}}`; "Calls always open with the welcome message, so the agent speaks first." Toggle "Ignore user speech before welcome message"; "Welcome Message Delay" 0 to 1000 ms; per-language welcome messages via Translations.
- API: `agent_config.agent_welcome_message`; per-language `multilingual_config.languages.<code>.welcome_message`.
  Sources: https://www.bolna.ai/docs/agent-setup/agent-tab.md ; https://www.bolna.ai/docs/api-reference/agent/v2/create.md (accessed 2026-12-11)

### B4. Ending and transferring a call
- Toggle "Hangup using a prompt" in the Agent tab; write completion conditions; the LLM decides ("may not be 100% accurate"). "Hangup on User Silence" (seconds, recommended 6 to 10) and "Total Call Timeout" under Engine, Call Management. "Final Call Message" closing line with `{}` variables and "Allow interruption".
- API task_config: `hangup_after_LLMCall`, `call_cancellation_prompt`, `call_terminate` (default 90 s, raise it), `hangup_after_silence` (default 10 s), `call_hangup_message`.
- Transfer Call tool exists (Tools tab, number or SIP URI, description prompt). Not needed for this assignment.
  Sources: https://www.bolna.ai/docs/hangup-calls.md ; https://www.bolna.ai/docs/agent-setup/engine-tab.md ; https://www.bolna.ai/docs/api-reference/agent/v2/create.md ; https://bolna.ai/docs/tool-calling/transfer-calls (accessed 2026-12-11)

### B5. Hindi support
- Hindi (hi) transcribers: Sarvam, Soniox, Gemini, AssemblyAI, Deepgram nova-2, Smallest AI, OpenAI. Hindi voices: Sarvam, Maya, Soniox, Navana, Kalpa Labs, Cartesia, ElevenLabs. Kalpa Labs speaks Hindi, English and Hinglish from one model.
- Transcriber language is a plain ISO code (`hi`, `en`). Deepgram nova-3 and flux are English-only; nova-2 covers Hindi; "For Indian languages, Sarvam may give better accuracy." No `multi` code.
- Sarvam STT `saaras:v4` recommended; handles mid-sentence English and Hindi switching; Bolna uses Sarvam transcribe mode, so English words come back in Devanagari (e.g. brand names). This matters for the prompt's script-robustness rules.
- Sarvam TTS: `bulbul:v4-flash` (includes 13 Hindi-English code-mixed voices, `_enhi_` in the id) and `bulbul:v3` (voices such as suhani, priya, rahul). `language` in provider_config is required for Sarvam.
- ElevenLabs: `eleven_v4_turbo` recommended; "A voice made for Hindi can sound less Indian when it speaks English."
- Multilingual config: per-language transcriber, synthesizer, system prompt, welcome message, agent name; `language_switch_trigger` = requested_or_auto_detected | caller_requested | locked. Code-mixing with one or two borrowed words does not trigger a switch.
- Guidance: write Hindi prompts in Devanagari, keep English loanwords in Latin script, read codes character by character.
- Quickstart multilingual example uses LLM max_tokens 150, temperature 0.2.
  Sources: https://www.bolna.ai/docs/customizations/multilingual-languages-support.md ; https://www.bolna.ai/docs/deepgram-transcriber.md ; https://www.bolna.ai/docs/sarvam-transcriber.md ; https://www.bolna.ai/docs/sarvam-voice.md ; https://www.bolna.ai/docs/elevenlabs-voice.md ; https://www.bolna.ai/docs/customizations/multilingual-config-reference.md ; https://www.bolna.ai/docs/customizations/language-switching-behavior.md ; https://www.bolna.ai/docs/writing-prompts-in-non-english-languages.md ; https://www.bolna.ai/docs/quickstarts/multilingual.md (accessed 2026-12-11)

### B6. Voicemail, interruption, latency, silence, pronunciation
- Voicemail detection (Calling tab): off by default; disconnects automatically when detected; Twilio and Plivo. API `voicemail` flag and related fields. `answered_by_voice_mail` in the execution payload.
- Interruption: `number_of_words_for_interruption` (default 2); stop words "Stop", "Wait", "Hold On" always pause the agent; `backchanneling` default false; Response Rate presets; Endpointing and Linear Delay (tip: endpointing 200 to 300 ms, linear delay 400 to 500 ms; 350 to 500 ms endpointing for speakers who pause); User Online Detection ("Hello, are you still there?" after 8 to 15 s).
- Pronunciation: no dedicated dictionary page found (NOT VERIFIED). Only documented rule: spell codes character by character in English.
  Sources: https://www.bolna.ai/docs/agent-setup/call-tab.md ; https://www.bolna.ai/docs/api-reference/agent/v2/create.md ; https://www.bolna.ai/docs/agent-setup/engine-tab.md ; https://www.bolna.ai/docs/deepgram-transcriber.md (accessed 2026-12-11)

### B7. LLM and temperature
- Providers: OpenAI (gpt-5.4-mini recommended, gpt-5.4, gpt-5.5, gpt-5.6 variants, gpt-4.1, gpt-4o), Azure OpenAI, Anthropic (claude-sonnet-5, opus-4.8, haiku-4.5), Gemini 2.5/3.x, DeepSeek, Sarvam, OpenRouter, custom OpenAI-compatible endpoints.
- Temperature: API default 0.1; "GPT-5-series models require temperature 1"; max_tokens recommended 150 for voice; reasoning_effort none, verbosity low for GPT-5.
- Recommended tiers: fast = gpt-5.4-mini, gemini-2.5-flash; high quality = gpt-5.4, gpt-5.5, claude-sonnet-5.
  Sources: https://www.bolna.ai/docs/language-models.md ; https://www.bolna.ai/docs/concepts/choosing-llm.md ; https://www.bolna.ai/docs/openai-llm.md ; https://www.bolna.ai/docs/api-reference/agent/v2/create.md ; https://www.bolna.ai/docs/custom-llm-inference.md (accessed 2026-12-11)

### B8. Free trial, pricing, India calling
- "Every new account starts with $5 in free credits." Pay-as-you-go about $0.06/min (Standard) or $0.04/min (Value). "Telephony is included for calls in India on Bolna's Plivo and Vobiz numbers." Card required at signup: NOT VERIFIED. Minimum top-up $10 (UPI, Indian cards, netbanking).
- Indian numbers: $5/month via Plivo or Vobiz; "Indian numbers require compliance verification" (KYC). Whether the trial can dial +91 without buying a number: NOT VERIFIED (`from_phone_number` optional, "Bolna uses the account's default number").
  Sources: https://bolna.ai/pricing ; https://www.bolna.ai/docs/pricing/call-pricing.md ; https://www.bolna.ai/docs/pricing/add-funds.md ; https://www.bolna.ai/docs/telephony-integrations.md ; https://www.bolna.ai/docs/buying-phone-numbers.md ; https://www.bolna.ai/docs/api-reference/calls/make.md (accessed 2026-12-11)
- Cost implication: about $0.06 per minute all-in for India, so $5 covers roughly 80 minutes if a number is available on the trial.

### B9. Recordings and transcripts
- Dashboard: Monitor, Call History; "Conversation Data" opens recordings and transcripts; Debugging view has "Download recording" and transcript tab. No public shareable link feature documented (NOT VERIFIED as absent, none found).
- API `GET /executions/{execution_id}` returns `transcript`, `telephony_data.recording_url`, `summary`, `status`. Recording URL `https://api.bolna.ai/recordings/call/{execution-id}` resolves to a pre-signed link that "expires after 24 hours".
- Consequence: recordings must be downloaded and re-hosted (Google Drive, "Anyone with the link can view") for the submission.
  Sources: https://www.bolna.ai/docs/call-history.md ; https://www.bolna.ai/docs/api-reference/executions/get_execution.md ; https://bolna.ai/docs/changelog/may-2026 ; https://www.bolna.ai/docs/api-reference/executions/payload.md (accessed 2026-12-11)

---

## Part C. Comparison for this assignment (decision input for Checkpoint 1)

| Point | Retell AI | Bolna |
|---|---|---|
| Hindi and Hinglish STT | Deepgram, Soniox, AssemblyAI, Azure | Sarvam saaras:v4 built for Indian languages and code-mixing, plus Deepgram nova-2 and others |
| Hindi TTS | ElevenLabs, Cartesia, Platform, others | Sarvam bulbul (Hindi-English code-mixed voices), ElevenLabs, Cartesia, Kalpa Labs |
| Calls to Indian numbers | From a US number at $0.15/min extra; card needed to buy the number | Indian telephony included; Indian number $5/month needs KYC; trial dialling not verified |
| Free credit | $10 | $5 |
| Variable syntax | `{{var}}` | `{var}` canonical, `{{var}}` accepted |
| Unsubstituted variable | Read aloud literally; defaults available | Not verified for flat variables |
| End call from prompt | end_call tool, conditions in prompt | "Hangup using a prompt" toggle plus final call message |
| Voicemail detection | Yes, default on for new agents | Yes, off by default |
| Pronunciation dictionary | Yes (provider-dependent) | Not found |
| Shareable recording link | Non-expiring URLs by default | 24-hour link; must download and re-host |
| Temperature guidance | Default 0, low recommended | Default 0.1; GPT-5 series needs 1; example 0.2 |

---

## Part D. Step-by-step setup on Bolna (chosen at Checkpoint 1)

Every setting below comes from the pages cited in Part B. Where the dashboard label and the API field differ, both are given. Do each step in order.

### D1. Account and credit
1. Sign up at bolna.ai. New accounts start with five dollars of free credit; India calls on Bolna's own Plivo or Vobiz numbers cost about six cents a minute all-in, so expect roughly eighty minutes. Check the wallet before planning calls and, if minutes are short, make the highest-value calls in the playbook first.
2. An Indian outbound number is bought under Phone Numbers (Plivo or Vobiz, five dollars a month, KYC required). If the trial account has a default number, use it; otherwise buy one before the first call. Whether a trial can dial +91 without buying a number is not stated in the docs, so budget for the number.

### D2. Create the agent (Agent Studio, Agent tab)
1. New agent, name it Aangan LAP Qualifier.
2. System prompt: paste the full text of prompt/system_prompt.md unchanged. Bolna accepts both `{{variable}}` and `{variable}`, so no syntax conversion is needed.
3. Agent Welcome Message (this is the first message of the outbound call; the agent always speaks first on calls). Use a line that cannot read out an unsubstituted variable, so it carries no customer name:
   - English agents: "Hello, good day. This is Priya calling from Aangan Capital. Am I speaking with the account holder?"
   - Hindi agents: "नमस्ते। मैं आंगन कैपिटल से प्रिया बोल रही हूँ। क्या मैं अकाउंट होल्डर से बात कर रही हूँ?" (for Rahul: "राहुल बोल रहा हूँ", "बात कर रहा हूँ")
   The agent then confirms the name itself from customer_name in the prompt. If you prefer the name in the welcome line, add a default value for customer_name in the Variables panel first.
4. Turn on "Ignore user speech before welcome message". Welcome Message Delay about 500 ms so the line does not start before the customer has the phone at their ear.

### D3. Variables (Variables panel, and user_data on the call)
Set test values for every variable the prompt uses. Bolna fills current_date, current_time and timezone itself and appends the date and time to the prompt; pass timezone as Asia/Kolkata so they are Indian time. current_day is not a system variable, so set it yourself.

| Variable | Test value |
|---|---|
| company_name | Aangan Capital |
| customer_name | Rajesh Kumar |
| agent_name | Priya (or Rahul for the male agent) |
| agent_gender | Female (or Male) |
| current_date | filled by Bolna |
| current_day | the real weekday of the call, for example Monday |
| current_time | filled by Bolna |
| timezone | Asia/Kolkata |
| additional_context_from_rag | leave empty for most calls; for the RAG test call paste: "Processing fee: one percent of the sanctioned amount plus taxes." |
| language_to_speak | English or Hindi |
| conversation_history | leave empty (Bolna passes the transcript to the model each turn) |
| customer_utterance | leave empty (same reason) |

Via API these go in `user_data` on `POST /call`.

### D4. LLM
Pick the model you want to be judged on and keep it identical to the harness setting (model parity). Default plan: Gemini 2.5 Flash, temperature 0.1 (Bolna's API default), max tokens 200 so the recap is never cut. If you choose a GPT-5-series model, Bolna requires temperature 1 and recommends reasoning effort none and verbosity low.

### D5. Transcriber (speech to text)
- Hindi calls: Sarvam, model saaras:v4, language hi. It handles Hindi-English code switching and returns English words in Devanagari, which the prompt's transcript-reading rules expect.
- English calls: Deepgram nova-3 (English only) or Sarvam with language en.
- Alternatively enable Multilingual with en and hi, each with its own transcriber, voice and welcome message, and language switch trigger "caller_requested" so the agent switches only when asked (this matches the prompt's switching rule).
- Set the language explicitly; do not rely on auto-detect.

### D6. Voice (text to speech), matching agent_gender
- Hindi, female agent: Sarvam bulbul:v3 voice "priya" or "suhani", language hi-IN set in the provider config (required for Sarvam).
- Hindi, male agent: Sarvam bulbul:v3 voice "rahul".
- English: a professional Indian-English voice from Sarvam bulbul:v4-flash (the voices with "enhi" in the id are Hindi-English code-mixed) or ElevenLabs eleven_v4_turbo.
- Pronunciation of "Aangan" and "lakh": Bolna documents no pronunciation dictionary. On the first call listen for both words. If "Aangan" is wrong in English, respell it in the welcome message and in the company_name variable as "Aangan" versus "Angan" versus "Aan-gan" and pick the best; in Hindi, Devanagari "आंगन" is unambiguous. If "lakh" is wrong, the prompt already writes numbers in words, so try "lakh" versus "laakh" in the welcome message to see which the voice reads correctly, and note the finding in the playbook.

### D7. Call management (Engine tab)
- Hangup using a prompt: ON. Paste these completion conditions:
  "End the call when the agent has said its closing line after any of these: the customer is not the right person or it is a wrong number; a callback time has been agreed or the customer gave none after one ask; the customer does not meet the criteria and has been told so; the customer has been told a loan transfer specialist will contact them; the customer has been told a senior loan expert will call back; the customer declined the maximum amount, is not interested, asked not to be called, was abusive after a warning, or stayed silent after a check-in; a voicemail or answering machine answered."
- Final Call Message: leave empty. The agent speaks its own closing line, and a second goodbye would sound robotic.
- Hangup on User Silence: 8 seconds (Bolna recommends six to ten).
- Total Call Timeout: 600 seconds. The API default of ninety seconds would cut a full eligibility call.
- User Online Detection: ON, message "Hello, are you still there?" (Hindi: "हेलो, क्या आप सुन पा रहे हैं?") after 10 seconds.

### D8. Interruptions and responsiveness (Engine tab)
- Number of words to wait for before interrupting: 2 (default). The stop words Stop, Wait, Hold On always pause the agent.
- Endpointing about 300 ms, Linear Delay about 400 ms (Bolna's tip). Raise endpointing to 400 to 500 ms if the test caller pauses mid-sentence a lot.
- Backchanneling: OFF. The prompt already varies acknowledgements; machine backchannels on top sound doubled.

### D9. Calling tab
- Voicemail detection: ON (off by default). Detected voicemail disconnects the call, which matches the prompt's voicemail rule.
- Noise cancellation: ON.
- Outbound calling hours: set to daytime India so test calls are not blocked.

### D10. Making the test calls
Dashboard: open the agent, use the call option with the test phone number, and set the variables for that call. API: `POST https://api.bolna.ai/call` with `agent_id`, `recipient_phone_number` in E.164 (+91...), and `user_data`. Use the playbook in docs/LIVE_TEST_PLAYBOOK.md.

### D11. Recordings and transcripts for the submission
1. Monitor, Call History (or Debugging by execution id): open Conversation Data, play the recording, open the Transcript tab, and use "Download recording" and the transcript export. Via API, `GET /executions/{execution_id}` returns `transcript` and `telephony_data.recording_url`.
2. Bolna's recording link expires after twenty-four hours and there is no public share feature, so upload each recording (audio) and each transcript (text) to a Google Drive folder.
3. Set the folder and every file to "Anyone with the link can view". Open every link in a private browser window to confirm it loads without login.
4. Name files by playbook call id, language and outcome, for example 03-hindi-female-disqualified-cash.mp3.
